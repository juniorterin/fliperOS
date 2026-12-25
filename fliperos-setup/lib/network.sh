# shellcheck shell=bash
# Rede. O gasetup usa iwctl (iwd); no Ubuntu quem gerencia e o
# NetworkManager, entao aqui e nmcli. Mesmo fluxo do worker_configure_wifi:
# escolher a placa, listar as redes, pedir a senha e conectar; com o extra
# de aceitar uma rede oculta digitando o SSID.

# net_wifi_devices lista as placas Wi-Fi.
net_wifi_devices() {
  nmcli -t -f DEVICE,TYPE device status 2> /dev/null | awk -F: '$2 == "wifi" { print $1 }'
}

# net_hardware descreve o hardware de rede que o Linux enxerga, para quando
# nenhuma placa Wi-Fi aparece: placa sem driver (aparece aqui e nao no
# nmcli) ou desligada pelo rfkill (botao ou BIOS).
net_hardware() {
  local found=0 line
  while IFS= read -r line; do
    printf 'PCI: %s\n' "$line"
    found=1
  done < <(lspci 2> /dev/null | grep -iE 'network|wireless|wi-?fi|802\.11' | cut -d' ' -f2- |
    sed -E 's/^[^:]*: //')
  while IFS= read -r line; do
    printf 'USB: %s\n' "$line"
    found=1
  done < <(lsusb 2> /dev/null | grep -iE 'wireless|wi-?fi|wlan|802\.11|ralink|realtek.*(rtl8|wlan)|mediatek|atheros|tp-link' |
    sed -E 's/^.*ID [0-9a-fA-F:]+ //')
  # Adaptador que ainda se mostra como CD-ROM de drivers: o usb-modeswitch o
  # troca sozinho ao ligar na USB; se continua assim, falta tirar e pôr de novo.
  if lsusb 2> /dev/null | grep -qiE 'cd-?rom mode'; then
    echo "This adapter shows up as a driver CD-ROM: unplug it and plug it in again."
  fi
  ((found)) || echo "No network adapter besides Ethernet was found."
  if net_wifi_blocked; then
    echo "Wi-Fi is switched off (rfkill): check the Wi-Fi key or the BIOS."
  fi
  return 0
}

# net_wifi_blocked: alguma placa Wi-Fi desligada pelo rfkill (tecla, botao ou
# BIOS)? Lido do /sys: o comando rfkill nao vem no sistema instalado.
net_wifi_blocked() {
  local dir
  for dir in "${FLIPEROS_RFKILL:-/sys/class/rfkill}"/rfkill*; do
    [[ $(cat "$dir/type" 2> /dev/null) == wlan ]] || continue
    [[ $(cat "$dir/soft" 2> /dev/null) == 1 || $(cat "$dir/hard" 2> /dev/null) == 1 ]] && return 0
  done
  return 1
}

# net_parse_scan le a saida de "nmcli -t -f SSID,SIGNAL,SECURITY" e imprime
# "SSID|sinal|seguranca", uma linha por rede (a de sinal mais forte quando
# o mesmo SSID aparece em mais de um ponto de acesso), da mais forte para a
# mais fraca. No modo -t o nmcli escapa ":" e "\" no SSID com "\".
net_parse_scan() {
  awk '
    {
      line = $0; ssid = ""; i = 1; n = length(line)
      while (i <= n) {
        c = substr(line, i, 1)
        if (c == "\\" && i < n) { ssid = ssid substr(line, i + 1, 1); i += 2; continue }
        if (c == ":") break
        ssid = ssid c; i++
      }
      rest = substr(line, i + 1)
      split(rest, f, ":")
      signal = f[1] + 0; sec = f[2]
      if (ssid == "" || ssid == "--") next
      if (!(ssid in best) || signal > best[ssid]) { best[ssid] = signal; security[ssid] = sec }
    }
    END { for (s in best) printf "%s|%d|%s\n", s, best[s], security[s] }' | sort -t'|' -k2,2nr
}

# net_scan PLACA imprime as redes visiveis (ver net_parse_scan).
net_scan() {
  nmcli -t -f SSID,SIGNAL,SECURITY device wifi list ifname "$1" --rescan yes 2> /dev/null | net_parse_scan
}

# net_connect PLACA SSID SENHA OCULTA conecta; OCULTA=1 para SSID escondido.
net_connect() {
  local dev=$1 ssid=$2 pass=$3 hidden=${4:-0} args
  log_info "rede: conectando '$ssid' em $dev (oculta=$hidden)"
  if ! ((hidden)); then
    args=(device wifi connect "$ssid" ifname "$dev")
    [[ -n $pass ]] && args+=(password "$pass")
    nmcli --wait 45 "${args[@]}" >> "$FLIPEROS_LOG" 2>&1
    return
  fi
  # Rede oculta: o "device wifi connect ... hidden yes" procura o SSID na
  # lista da busca, onde uma rede oculta nao aparece ("No network with SSID
  # found"). Um perfil com hidden=yes faz a placa chamar a rede pelo nome.
  # O perfil com o mesmo nome e trocado; o que nao conecta (senha errada)
  # sai, para nao ficar tentando a cada boot.
  nmcli connection delete id "$ssid" >> "$FLIPEROS_LOG" 2>&1
  args=(connection add type wifi con-name "$ssid" ifname "$dev" ssid "$ssid" 802-11-wireless.hidden yes)
  [[ -n $pass ]] && args+=(wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$pass")
  nmcli "${args[@]}" >> "$FLIPEROS_LOG" 2>&1 || return 1
  nmcli --wait 45 connection up id "$ssid" ifname "$dev" >> "$FLIPEROS_LOG" 2>&1 && return 0
  nmcli connection delete id "$ssid" >> "$FLIPEROS_LOG" 2>&1
  return 1
}

# net_ips imprime os IPv4 das interfaces ligadas, separados por espaco (o
# titulo do menu principal do gasetup faz o mesmo com "ip -br a").
net_ips() {
  ip -4 -o addr show scope global 2> /dev/null | awk '{ split($4, a, "/"); printf "%s%s", sep, a[1]; sep = " " } END { print "" }'
}

# net_online: ha uma conexao com saida (cabo ou Wi-Fi)? O estado geral do
# NetworkManager ("connected", ou "site only" quando a checagem de
# conectividade nao alcanca o servidor dela); sem o NetworkManager, uma rota
# padrao. "local only" nao serve: e a rede sem gateway.
net_online() {
  local state
  state=$(nmcli -t -f STATE general 2> /dev/null)
  if [[ -n $state ]]; then
    [[ $state == connected* && $state != *local* ]]
    return
  fi
  [[ -n $(ip route show default 2> /dev/null) ]]
}

# net_reaches: a internet responde de verdade, nao so a placa conectada? Um
# nome resolvido (o DNS) e uma conexao a um servidor de fora, cada um em ate
# NET_TIMEOUT s: um Wi-Fi sem saida, o DNS quebrado ou uma rede lenta demais
# dao status 1 nesse tempo, em vez de prender quem chama (o download que
# viria depois ficaria parado). FLIPEROS_NET_REACHES=1/0 decide sem a rede
# (os testes).
net_reaches() {
  local host
  case ${FLIPEROS_NET_REACHES:-} in
    1) return 0 ;;
    0) return 1 ;;
  esac
  timeout "${NET_TIMEOUT:-6}" getent ahosts "${NET_PROBE_NAME:-github.com}" > /dev/null 2>&1 || return 1
  for host in ${NET_PROBE_HOSTS:-1.1.1.1 8.8.8.8}; do
    timeout "${NET_TIMEOUT:-6}" bash -c "exec 3<> /dev/tcp/$host/443" 2> /dev/null && return 0
  done
  return 1
}

# net_connecting: alguma placa ainda esta conectando (o cabo acabou de
# entrar, o Wi-Fi salvo subindo depois do boot)?
net_connecting() {
  nmcli -t -f STATE device status 2> /dev/null | grep -q '^connecting'
}

# net_cli status|scan|connect: a rede sem tela (o painel web).
#   status                 "placa|tipo|estado|conexao|IP" de cada interface
#   scan                   "placa|SSID|sinal|seguranca" de cada rede visivel
#   connect PLACA SSID [1] conecta (1: rede oculta); a senha vem na entrada,
#                          numa linha (nunca na linha de comando)
# Status 1: nao conectou; 2: pedido errado.
net_cli() {
  local dev type state conn ip ssid pass
  case ${1:-} in
    status)
      while IFS=: read -r dev type state conn; do
        [[ $type == loopback || $dev == lo ]] && continue
        ip=$(ip -4 -o addr show dev "$dev" scope global 2> /dev/null | awk '{ split($4, a, "/"); print a[1]; exit }')
        printf '%s|%s|%s|%s|%s\n' "$dev" "$type" "$state" "${conn//|/ }" "$ip"
      done < <(nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device status 2> /dev/null)
      ;;
    scan)
      while IFS= read -r dev; do
        while IFS= read -r ssid; do
          printf '%s|%s\n' "$dev" "$ssid"
        done < <(net_scan "$dev")
      done < <(net_wifi_devices)
      ;;
    connect)
      dev=${2:-} ssid=${3:-}
      [[ -n $ssid ]] && net_wifi_devices | grep -qxF "$dev" || return 2
      IFS= read -r pass || true
      net_connect "$dev" "$ssid" "$pass" "$([[ ${4:-} == 1 ]] && echo 1 || echo 0)"
      ;;
    *) return 2 ;;
  esac
}

# net_summary imprime uma linha por interface: nome, estado, conexao e IP.
net_summary() {
  local dev type state conn ip
  while IFS=: read -r dev type state conn; do
    [[ $type == loopback || $dev == lo ]] && continue
    ip=$(ip -4 -o addr show dev "$dev" scope global 2> /dev/null | awk '{ split($4, a, "/"); print a[1]; exit }')
    printf '%s (%s): %s%s%s\n' "$dev" "$type" "$state" "${conn:+, $conn}" "${ip:+, IP $ip}"
  done < <(nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device status 2> /dev/null)
}
