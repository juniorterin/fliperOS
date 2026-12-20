#!/usr/bin/env bash
# Atualiza um FliperOS ja instalado com os arquivos deste repositorio, sem
# ISO nova: o mesmo fliperos-rootfs.sh do build, mais o que no build vem de
# fora dele (fliperos-limine-update, login automatico, repositorio local,
# pacotes novos e a linha do kernel). Roda NO gabinete, como root, de dentro
# do pacote que o tools/cabinet-push.sh monta e envia:
#
#   sudo bash /tmp/fliperos-update/tools/cabinet-update.sh
#
# Antes de mexer, guarda o que muda em /root/fliperos-backup-DATA.tgz. No
# fim reinicia o tty1, que volta pelo fluxo novo (launcher padrao e menu).
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
lib=/usr/local/lib/fliperos-setup/lib
[[ $EUID -eq 0 ]] || { echo "Run as root (sudo)." >&2; exit 1; }
[[ -f /etc/fliperos/installed ]] || { echo "This is not an installed FliperOS." >&2; exit 1; }
# Uma instalacao por vez, com o lock do config/fliperos-update (o update do
# boot, do desligar, a versao escolhida no Setup ou no painel). Um
# cabinet-push no meio de um deles rodava as duas arvores juntas: em
# 2026-11-10 a volta ao update 65 terminou com os arquivos do push e o nivel
# 66. Chamado pelo proprio fliperos-update (FLIPEROS_UPDATE=1), o lock ja e
# dele.
if [[ -z ${FLIPEROS_UPDATE:-} ]]; then
  mkdir -p /var/lib/fliperos/update
  exec 8> /var/lib/fliperos/update/.lock
  if ! flock -n 8; then
    echo "== Waiting for the FliperOS update that is running"
    flock -w 1800 8 || { echo "Another FliperOS update is still running; try again later." >&2; exit 1; }
  fi
fi

backup=/root/fliperos-backup-$(date +%Y%m%d-%H%M%S).tgz
tar czf "$backup" --ignore-failed-read \
  /usr/local/lib/fliperos-setup /opt/fliperos/bin /usr/local/sbin/fliperos-limine-update \
  /etc/default/fliperos-boot /etc/systemd/system/getty@tty1.service.d /etc/NetworkManager/conf.d \
  /etc/resolv.conf /home/fliperos/.config /home/fliperos/.zshrc /boot/efi/limine/limine.conf 2> /dev/null || true
echo "== Backup: $backup"

# As sobras dos updates nao eram apagadas: em 2026-12-14 o gabinete tinha 127
# backups em /root (3,2 GB) e a arvore de 73 updates em work/ (9,8 GB). Ficam
# os 5 mais novos de cada. A arvore que falta, o fliperos-update baixa de novo
# (uma volta de versao); as copias de backup/NNNN-* (o restore) ficam.
keep=5
mapfile -t old < <(find /root/ -maxdepth 1 -name 'fliperos-backup-*.tgz' | sort -r | tail -n +$((keep + 1)))
((${#old[@]} == 0)) || rm -f -- "${old[@]}"
work=/var/lib/fliperos/update/work
if [[ -d $work ]]; then
  mapfile -t old < <(find "$work" -mindepth 1 -maxdepth 1 -type d -regex '.*/[0-9][0-9][0-9][0-9]' -printf '%f\n' |
    sort -n | head -n -$keep)
  for d in "${old[@]}"; do
    [[ $work/$d -ef $src ]] || rm -rf -- "${work:?}/$d"
  done
fi

# Os arquivos do tema do boot antes e depois: o Plymouth do boot le o tema
# do initramfs, entao um tema mudado so aparece com o initramfs refeito.
splash_sum() {
  local theme
  theme=$(readlink -f /usr/share/plymouth/themes/default.plymouth) || return 0
  { find "$(dirname "$theme")" /usr/share/fonts/truetype/fliperos /etc/initramfs-tools/hooks/fliperos-fonts \
      -type f -exec cksum {} + 2> /dev/null || true; } | sort | cksum
}
splash_before=$(splash_sum)

# As fontes do apt repetidas com outra chave (o WineHQ posto a mao e o do
# Wine Staging) param todo apt-get e apt-mark daqui para baixo: uma fica.
python3 "$src/config/fliperos-update" apt-heal || echo "warning: the apt sources were not checked"

echo "== FliperOS files (fliperos-rootfs.sh)"
bash "$src/fliperos-rootfs.sh" /
install -Dm755 "$src/fliperos-limine-update.py" /usr/local/sbin/fliperos-limine-update
# As bibliotecas que o Switchres abre por dlopen (libX11.so, libXrandr.so,
# libdrm.so): a imagem sem os -dev vinha sem esses links, e o GroovyMAME
# fechava na interface.
echo "== Libraries opened by name (fliperos-dlopen-links)"
/opt/fliperos/bin/fliperos-dlopen-links || echo "warning: fliperos-dlopen-links failed"
if [[ $(splash_sum) != "$splash_before" ]]; then
  echo "== Boot splash changed: rebuilding the initramfs"
  update-initramfs -u > /dev/null || echo "warning: update-initramfs failed; the old splash stays until it runs"
fi

# O firmware da NVIDIA: as imagens 0.9 e 0.9.1 vinham sem ele (path-exclude
# do dpkg), e o nouveau nao acelera as placas mais novas. A exclusao sai, e
# numa maquina com placa NVIDIA o linux-firmware e reinstalado ja (um
# download grande); nas outras ele volta na proxima atualizacao do pacote.
fwcfg=/etc/dpkg/dpkg.cfg.d/fliperos-firmware
if grep -q 'firmware/nvidia/' "$fwcfg" 2> /dev/null; then
  echo "== NVIDIA firmware back (dpkg path-exclude removed)"
  sed -i -e '/firmware\/nvidia\//d' -e 's/^# NVIDIA, redes de datacenter/# Redes de datacenter/' "$fwcfg"
fi
if [[ ! -d /usr/lib/firmware/nvidia ]] && grep -qsx 0x10de /sys/bus/pci/devices/*/vendor; then
  echo "== NVIDIA card here: reinstalling linux-firmware"
  apt-get update -qq || true
  DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=120 install -y -q --reinstall linux-firmware ||
    echo "warning: linux-firmware was not reinstalled (no network?); the next update tries again"
fi

echo "== Automatic login without text"
cat > /etc/systemd/system/getty@tty1.service.d/autologin.conf << 'UNIT'
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin fliperos --skip-login --noissue %I $TERM
UNIT

echo "== CD/DVD drives for the frontend (group cdrom)"
# A midia fisica do frontend (gui/femedia.py) le o /dev/srN e o RetroArch o
# /dev/sgN, que sao do grupo cdrom; a ISO ja cria o usuario nele. Vale no
# proximo login (o proximo boot).
usermod -aG cdrom fliperos && id -nG fliperos

echo "== Language: English (the keyboard stays as it is)"
# Como a ISO (fliperos-mkiso.sh): o desktop, o Falkon e o sistema em ingles,
# como o Setup. Vale a partir do proximo login (o tty1 reiniciado abaixo).
if [[ $(sed -n 's/^LANG=//p' /etc/default/locale 2> /dev/null) != en_US.UTF-8 ]]; then
  locale -a 2> /dev/null | grep -qix 'en_US.utf8' || locale-gen en_US.UTF-8 > /dev/null
  update-locale LANG=en_US.UTF-8
fi

echo "== DNS through NetworkManager"
nmcli general reload conf > /dev/null && nmcli general reload dns-full > /dev/null || true
sleep 2
grep nameserver /etc/resolv.conf || true

# O indice do repositorio local antes e depois: mudou, o apt tem de reler.
repo_index() { cat /opt/fliperos/repo/Packages* 2> /dev/null | cksum; }
repo_before=$(repo_index)
if compgen -G "$src/repo/*.deb" > /dev/null; then
  echo "== Local repository (/opt/fliperos/repo)"
  rm -rf /opt/fliperos/repo
  mkdir -p /opt/fliperos/repo
  cp "$src"/repo/* /opt/fliperos/repo/
  chmod -R a+rX /opt/fliperos/repo
  echo "deb [trusted=yes] file:/opt/fliperos/repo ./" > /etc/apt/sources.list.d/fliperos.list
fi
repo_after=$(repo_index)

echo "== Clock"
# Sem servico de hora (imagens ate o commit 11f715a), vale o relogio da BIOS,
# que pode estar meses errado: o apt recusa os repositorios ("not valid
# yet"). Acerta pela hora do servidor do Ubuntu antes do apt.
if ! systemctl is-active --quiet systemd-timesyncd; then
  now=$(curl -sI -m 10 http://archive.ubuntu.com/ubuntu/ | sed -n 's/^[Dd]ate: //p' | tr -d '\r')
  [[ -n $now ]] && date -s "$now" > /dev/null && echo "set from the network"
fi
date

echo "== New packages"
# Os que a imagem ganhou depois da instalacao (fliperos-mkiso.sh).
packages=(usbutils systemd-timesyncd p7zip-full gnome-software gnome-software-plugin-flatpak flatpak xdg-desktop-portal-gtk
  alacritty libsdl2-ttf-2.0-0 libsdl2-gfx-1.0-0 libqt6core6t64 libqt6gui6t64 libqt6widgets6t64 cifs-utils smbclient
  falkon transmission-gtk transmission-daemon gvfs
  libnss3 libxss1 libxtst6 libcups2t64 libatk-bridge2.0-0t64 libatspi2.0-0t64 libgtk-3-0t64 libasound2t64 xdg-utils)
# A interface grafica do Setup (fliperos-setup/gui) e a area de transferencia
# do navegador do Downloader (config/fliperos-browser).
packages+=(python3-pygame xclip)
# O logotipo escrito dos sistemas no frontend (config/fliperos-syslogo).
packages+=(python3-pil)
# A porta serial do Pixelcade no ArcadeDMD (config/fliperos-arcadedmd).
packages+=(python3-serial)
# O controle como mouse (config/fliperos-deskpad) e o teclado na tela do
# desktop, o Onboard (config/fliperos-onboard.gschema.override).
packages+=(python3-xlib python3-gi gir1.2-atspi-2.0 at-spi2-core libatk-adaptor xdotool onboard)
# Os videos do frontend (ffmpeg) e a tela ao vivo nas AMD e nas Intel (VA-API:
# a tela da Intel e X-tiled, e sem o driver dela a imagem saia em listras).
packages+=(ffmpeg mesa-va-drivers i965-va-driver intel-media-va-driver)
# O DuckStation roda o AppImage inteiro, montado pelo FUSE (config/fliperos-duckstation):
# antes so vinha como dependencia do flatpak.
packages+=(fuse3)
# Para compilar o filtro de flicker do entrelacado e a calibracao de cor
# (config/fliperos-deflicker-build).
packages+=(gcc libc6-dev pkg-config libdrm-dev libgl-dev libegl-dev libx11-dev libxrandr-dev)
# E o compositor que leva o filtro ao desktop LXDE (config/fliperos-desktop-deflicker).
packages+=(picom)
# O widelinks.so do "wide links = yes" (config/smb.conf): sem ele o Samba
# recusa todo compartilhamento (vfs_init failed, 0x800704b3 no Windows).
packages+=(samba-vfs-modules)
# O backup na nuvem (config/fliperos-cloud: Setup > Cloud backup e o painel web) e o
# QR code do Entrar com o Google.
packages+=(rclone qrencode)
# O rip dos discos no frontend (gui/femedia.py): o cdrdao le o CD em bruto e
# o chdman (mame-tools) o junta num .chd.
packages+=(cdrdao mame-tools)
# O avrdude grava o firmware do leitor de cartuchos (lib/oscr.sh).
packages+=(avrdude)
# Os controles Bluetooth (Setup > Joysticks > Bluetooth, config/fliperos-bluetooth).
packages+=(bluez)
# Adaptadores Wi-Fi USB que se apresentam como CD-ROM de drivers (Realtek
# RTL8188GU 0bda:1a2b e parecidos): o usb-modeswitch os troca para Wi-Fi.
packages+=(usb-modeswitch usb-modeswitch-data)
# Formatar um disco em exFAT (Setup > Games > Folders > External storage,
# lib/storage.sh): o mkfs.exfat. O ext4 ja vinha (e2fsprogs).
packages+=(exfatprogs)
# O tunel da party online do Matchmaker (config/fliperos-online-tunnel): o wg.
# O modulo do WireGuard ja vem no kernel do FliperOS.
packages+=(wireguard-tools)
# O duplo clique num JOGO.fliperos-customgame.zip no desktop (config/fliperos-customgame.xml
# e config/applications/fliperos-customgame-install.desktop): o update-mime-database e o
# update-desktop-database que o fliperos-rootfs.sh roda.
packages+=(shared-mime-info desktop-file-utils)
# A caixa fechada dos jogos custom (config/fliperos-sandbox, o bwrap) e a
# assinatura dos pacotes conferidos pelo FliperOS (config/fliperos-verify, Ed25519).
packages+=(bubblewrap python3-cryptography)
# As telas em HTML dos temas (gui/fliperos-ui-shell, docs/wiki/Themes.md): o Qt
# WebEngine (o Chromium do Qt, o mesmo do Falkon) pelo PyQt5, no KMS.
packages+=(python3-pyqt5 python3-pyqt5.qtquick python3-pyqt5.qtwebengine qml-module-qtwebengine qml-module-qtquick2
  qml-module-qtquick-window2)
[[ -f /etc/apt/sources.list.d/fliperos.list ]] && packages+=(fliperos-attractplus)
# O SDL2 do GroovyMAME no KMS (config/fliperos-groovymame), quando o
# repositorio local o tem (o das imagens anteriores nao tem: fica no X).
grep -qx 'Package: fliperos-sdl2-kms' /opt/fliperos/repo/Packages 2> /dev/null && packages+=(fliperos-sdl2-kms)
# Os .deb do FliperOS que a ISO traz (o SDL do KMS, o Attract-Mode Plus...):
# quem foi instalado de uma ISO mais velha e so atualiza pela rede os recebe
# do release "packages" do GitHub (updates/packages-sync.sh), na versao da
# updates/packages.list.
while IFS= read -r deb; do
  packages+=("$deb")
done < <(bash "$src/updates/packages-sync.sh" "$src/updates/packages.list")
# O kernel 15 kHz do build de agora (fliperos-kernel.sh, KERNEL_BUILD), o mesmo da ISO:
# a imagem e os headers (o DKMS de um driver da NVIDIA compila para ele) da
# updates/kernel.list (tools/publish-kernel.sh). Cada build e um pacote com nome novo
# (linux-image-6.18.54-15khz.N), instalado ao lado do que roda: o postinst gera o
# initrd e o fliperos-limine-update o poe como a entrada do boot, com o anterior de
# reserva no menu do Limine. Vale no proximo boot.
while IFS= read -r deb; do
  packages+=("$deb")
done < <(bash "$src/updates/packages-sync.sh" "$src/updates/kernel.list")
# O OpenGL de 32 bits do Wine (os emuladores do Fightcade), onde ha Wine. O
# Wine em si nao vem mais na imagem (Setup > Games > Extras, config/fliperos-extras).
dpkg -s wine32:i386 > /dev/null 2>&1 && packages+=(libgl1:i386 libgl1-mesa-dri:i386 libglx-mesa0:i386)
# Com o Wine (o do Ubuntu ou o Staging), a camada do filtro de flicker e da OSD
# em 32 bits, a dos jogos do Wine (config/fliperos-x11-client): o compilador
# de 32 bits e a libdrm de 32 bits para compila-la (build_native abaixo).
wine32=0
{ dpkg -s wine32:i386 || dpkg -s wine-staging-i386:i386; } > /dev/null 2>&1 && wine32=1
((wine32)) && packages+=(gcc-multilib libdrm-dev:i386)
# E a XRandR de 32 bits: sem ela um jogo de 32 bits no Wine (o FBNeo do
# Fightcade) nao troca de modo e a tela cheia dava "Problem setting ... display
# mode" (config/fliperos-extras).
((wine32)) && packages+=(libxrandr2:i386)
# E o Vulkan de 32 bits do Mesa, onde ha Wine ou PortProton (o libvulkan1:i386
# dele): o DXVK de um jogo de 32 bits so acha a placa por ele. Sem o pacote o
# Darkula (GameMaker, 32 bits) abria e fechava sozinho numa placa com radv, e
# o fliperos-wine-renderer manda esses jogos para o OpenGL enquanto ele falta.
{ ((wine32)) || dpkg -s libvulkan1:i386; } > /dev/null 2>&1 && packages+=(mesa-vulkan-drivers:i386)
# So mexe no apt se falta algum pacote ou se o repositorio local mudou: o
# apt-get segura a trava dos pacotes, e quem estivesse instalando um
# frontend pelo Setup naquela hora recebia "Impossivel criar acesso
# exclusivo". Quando mexe, espera a trava de quem estiver com ela.
missing=()
for p in "${packages[@]}"; do
  dpkg -s "$p" > /dev/null 2>&1 || missing+=("$p")
done
if ((${#missing[@]})) || [[ $repo_before != "$repo_after" ]]; then
  apt-get update -qq || echo "warning: apt-get update had errors (no network, or another program holding the lock?)"
  DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=120 install -y -q --no-install-recommends \
    "${packages[@]}" || echo "warning: did not install ${packages[*]}"
  # Um driver VA-API novo: a tela ao vivo testa o VA-API de novo ao subir
  # (fliperos-stream config); sem isso, o "nao tem" guardado ficava ate o boot.
  [[ " ${missing[*]} " == *-va-driver* ]] && { systemctl try-restart fliperos-stream.service 2> /dev/null || true; }
  # Os frontends do repositorio local que ja estao instalados sobem para a
  # versao nova dele (um pacote refeito, como o ES-DE com patch).
  if [[ $repo_before != "$repo_after" ]]; then
    ours=()
    while read -r p; do
      dpkg -s "$p" > /dev/null 2>&1 && ours+=("$p")
    done < <(sed -n 's/^Package: //p' /opt/fliperos/repo/Packages 2> /dev/null)
    if ((${#ours[@]})); then
      echo "== Local repository packages: ${ours[*]}"
      DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=120 install -y -q --only-upgrade \
        "${ours[@]}" || echo "warning: did not upgrade ${ours[*]}"
    fi
  fi
else
  echo "all installed and the local repository did not change: apt was not used"
fi
# O pacote do GroovyMAME traz o binario do release como ele e: o quiet do
# fliperos-rootfs.sh rodou antes dele chegar (config/fliperos-groovymame-quiet).
if [[ -f /usr/local/libexec/groovymame ]]; then
  python3 "$src/config/fliperos-groovymame-quiet" /usr/local/libexec/groovymame > /dev/null ||
    echo "warning: GroovyMAME keeps the Initializing text"
fi
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo ||
  echo "warning: Flathub was not added"
# O filtro de flicker do entrelacado e a calibracao de cor: compilados aqui, como no
# build da imagem, quando o fonte mudou. Pelo sha256 do fonte (gravado ao
# lado do que saiu), nao pela data: o pacote traz a data do arquivo no PC
# de quem enviou, e uma biblioteca compilada depois, de um fonte mais velho,
# parecia em dia (o FPS do painel web nao chegava ao gabinete).
build_native() {
  local name=$1 source=$2 out=$3 arch=${4:-} sum
  sum=$(sha256sum "$source" | cut -d' ' -f1)
  [[ -f $out && $(cat "$out.source-sha256" 2> /dev/null) == "$sum" ]] && return 0
  echo "== $name"
  # shellcheck disable=SC2086 # sem arquitetura, nenhum argumento
  if bash "$src/config/fliperos-deflicker-build" "$source" "$out" $arch; then
    printf '%s\n' "$sum" > "$out.source-sha256"
  else
    echo "warning: $name did not compile"
  fi
}
build_native "Interlaced flicker filter (fliperos-deflicker)" "$src/config/fliperos-deflicker.c" \
  /usr/local/lib/fliperos/libfliperos-deflicker.so
build_native "Colour calibration (fliperos-color)" "$src/config/fliperos-color.c" /usr/local/bin/fliperos-color
build_native "Live screen DRM guard (fliperos-dropmaster)" "$src/config/fliperos-dropmaster.c" \
  /usr/local/lib/fliperos/libfliperos-dropmaster.so
build_native "GroovyMAME sound on the ALSA default (fliperos-sdl-audio)" "$src/config/fliperos-sdl-audio.c" \
  /usr/local/lib/fliperos/libfliperos-sdl-audio.so
build_native "Light gun in the GroovyMAME lightgun (fliperos-sdl-gun)" "$src/config/fliperos-sdl-gun.c" \
  /usr/local/lib/fliperos/libfliperos-sdl-gun.so
build_native "Players in order in the Neo Geo Launcher (fliperos-sdl-order)" "$src/config/fliperos-sdl-order.c" \
  /usr/local/lib/fliperos/libfliperos-sdl-order.so
build_native "FPS and flicker filter of Vulkan programs (fliperos-vkfps)" "$src/config/fliperos-vkfps.c" \
  /usr/local/lib/fliperos/libfliperos-vkfps.so
((wine32)) && build_native "Flicker filter and OSD of 32-bit Wine games (fliperos-deflicker i386)" \
  "$src/config/fliperos-deflicker.c" /usr/local/lib/fliperos/i386/libfliperos-deflicker.so i386
((wine32)) && build_native "Flicker filter and OSD of 32-bit Wine games in Vulkan (fliperos-vkfps i386)" \
  "$src/config/fliperos-vkfps.c" /usr/local/lib/fliperos/i386/libfliperos-vkfps.so i386
# O driver do GunCon 2 com os patches do FliperOS (config/guncon2-patches):
# refeito quando eles mudam, para cada kernel instalado, e recarregado.
gc2=/usr/src/guncon2-1.0
if [[ -d $gc2/.git ]]; then
  gc2_sum=$(cat "$src"/config/guncon2-patches/*.patch 2> /dev/null | sha256sum | cut -d' ' -f1)
  if [[ $(cat "$gc2/.fliperos-patches" 2> /dev/null) != "$gc2_sum" ]]; then
    echo "== GunCon 2 driver (FliperOS patches)"
    gc2_ok=1
    git -c safe.directory="$gc2" -C "$gc2" checkout -- . || gc2_ok=0
    for patch in "$src"/config/guncon2-patches/*.patch; do
      [[ -f $patch ]] || continue
      git -c safe.directory="$gc2" -C "$gc2" apply "$patch" || gc2_ok=0
    done
    for kdir in /lib/modules/*/build; do
      [[ -d $kdir ]] || continue
      kver=$(basename "$(dirname "$kdir")")
      { dkms build -m guncon2 -v 1.0 -k "$kver" --force && dkms install -m guncon2 -v 1.0 -k "$kver" --force; } \
        > /dev/null 2>&1 || gc2_ok=0
    done
    if ((gc2_ok)); then
      printf '%s\n' "$gc2_sum" > "$gc2/.fliperos-patches"
      modprobe -r guncon2 2> /dev/null && modprobe guncon2 2> /dev/null || true
    else
      echo "warning: the GunCon 2 driver did not build with the FliperOS patches"
    fi
  fi
fi
# O painel web roda o codigo que leu ao subir: o novo vale ja (so se ele
# estava no ar).
systemctl try-restart fliperos-web.service 2> /dev/null || true
# A tela ao vivo tambem (o go2rtc.yaml e refeito ao subir).
systemctl daemon-reload 2> /dev/null
systemctl try-restart fliperos-stream.service 2> /dev/null || true
# O ArcadeDMD ja, sem esperar o boot, e com o codigo novo (sem ZeDMD nem
# Pixelcade a condicao da unidade nao o deixa subir).
systemctl restart --no-block fliperos-arcadedmd.service 2> /dev/null || true
# O override da App Store (fliperos-rootfs.sh) pode ter chegado depois do
# pacote.
glib-compile-schemas /usr/share/glib-2.0/schemas 2> /dev/null || true
# O tipo dos pacotes de jogo custom e o que cada atalho abre: o fliperos-rootfs.sh ja
# refez as duas bases, mas antes de a desktop-file-utils chegar, se ela faltava. Sem
# elas o duplo clique em JOGO.fliperos-customgame.zip abria o gerenciador de zip.
update-mime-database /usr/share/mime > /dev/null 2>&1 || true
update-desktop-database /usr/local/share/applications > /dev/null 2>&1 || true
# O backup na nuvem de hora em hora e ao desligar: as unidades novas ja
# valem sem reiniciar.
systemctl start fliperos-cloud-backup.timer fliperos-cloud-shutdown.service 2> /dev/null || true

echo "== Terminals: Alacritty only"
# O metapacote lxde depende do lxterminal: os componentes dele (a mesma lista
# do fliperos-mkiso.sh) passam a "instalados a mao" antes, senao um
# autoremove levaria o desktop junto com o metapacote.
lxde_parts=(lxde-core lxsession openbox-lxde-session lxpolkit lxappearance lxappearance-obconf lxde-icon-theme
  lxhotkey-gtk lxinput lxrandr lxsession-edit galculator gpicview mousepad xarchiver)
keep=()
for p in "${lxde_parts[@]}"; do
  dpkg -s "$p" > /dev/null 2>&1 && keep+=("$p")
done
((${#keep[@]})) && apt-mark manual "${keep[@]}" > /dev/null
if command -v alacritty > /dev/null; then
  DEBIAN_FRONTEND=noninteractive apt-get purge -y -q lxterminal xterm > /dev/null 2>&1 || true
  echo "lxterminal/xterm: $(dpkg -l lxterminal xterm 2> /dev/null | grep -c '^ii') installed"
  echo "x-terminal-emulator: $(readlink -f /usr/bin/x-terminal-emulator)"
  # O que a imagem sem os -dev deixou sem pacote que dependa dele (bibliotecas
  # que os emuladores abrem por dlopen: o SVG do Qt, sndio, hidapi, OpenAL)
  # passa a instalado a mao, senao um "apt autoremove" as levaria.
  orphans=$(apt-get autoremove -s 2> /dev/null | awk '/^Remv / { print $2 }')
  # shellcheck disable=SC2086 # um pacote por palavra
  [[ -z $orphans ]] || apt-mark manual $orphans > /dev/null
  echo "autoremove would take: $(apt-get autoremove -s 2> /dev/null | grep -c '^Remv') packages"
else
  echo "warning: Alacritty did not install; the old terminals stay"
fi

echo "== Kernel line (boot straight to Plymouth)"
(
  set +eu
  for f in "$lib"/*.sh; do
    # shellcheck source=/dev/null
    . "$f"
  done
  line=$(boot_read_cmdline) || line=$BOOT_BASE_CMDLINE
  new=()
  for word in $line; do
    [[ " $BOOT_SILENT " == *" $word "* ]] && continue
    new+=("$word")
    # shellcheck disable=SC2206 # um parametro por palavra
    [[ $word == splash ]] && new+=($BOOT_SILENT)
  done
  boot_write_cmdline "${new[*]}"
  # Um CRT numa DisplayPort (por um conversor) gravado com dotclock baixo, ou
  # um preset de 25 kHz numa saida com conversor com o EDID de 16 MHz: o
  # resultado do teste refeito com a super resolucao (video_link_refresh).
  if video_link_refresh; then
    xorg_generate || echo "warning: xorg_generate failed"
    echo "converter output: $(conf_get detection) $(conf_get kernel_video)"
  fi
  # E o conversor que pode mostrar os modos nativos: o grid perguntado uma
  # vez no proximo boot (screen_converter_lowdot_ask).
  video_lowdot_ask_mark && echo "converter output: the low resolution test is asked at the next boot"
  # Uma saida analogica sem EDID tomada como detectada no teste (um PVM, que
  # tem a carga de 75 ohms) ia sem o "e": o boot com o monitor do arcade
  # ficava sem imagem. Ela passa a ir forcada (video_analog_force_refresh).
  video_analog_force_refresh && echo "analog output: forced at boot ($(conf_get kernel_video))"
  # Menos na VGA de uma ponte DisplayPort (APUs Kaveri, Trinity, Richland):
  # ali o "e" deixava o boot sem imagem, e ela passa a ser ligada depois da
  # deteccao (video_bridge_force_undo, config/fliperos-video-force).
  video_bridge_force_undo && echo "analog output on a DisplayPort bridge: forced after detection ($(conf_get kernel_video))"
  boot_apply || { echo "boot_apply failed (see /var/log/fliperos-setup.log)"; exit 1; }
  # O fliperos-rootfs.sh reinstalou o retroarch.cfg da imagem: o que o setup
  # decide por maquina volta (largura do CRT SwitchRes, modo de latencia).
  video_retroarch_super
  video_mame_aspect
  video_mame_monitor
  latency_emulators "$(latency_mode)"
  # Os scripts dos jogos personalizados com o nome proprio do filtro de
  # flicker (o --app do fliperos-x11-run): os de antes abriam como "bash".
  customgames_refresh
  # Os pacotes vivem numa pasta so (~/roms/custom-packages): os soltos em
  # ~/roms/custom e nas pastas dos grupos vao para ela.
  customgames_packages_migrate
  customgames_packages_dir
  # E a imagem, o video, o texto e o logotipo de exemplo dos que ainda nao
  # tem (os postos antes delas; so os tipos que faltam).
  customgames_media_all
  grep -E '^(aspect|monitor) ' "$MAME_INI"
  grep -E '^crt_switch_resolution_super' "$RETROARCH_CFG"
)

echo "== Quiet console (kernel.printk from fliperos-rootfs.sh) already on this boot"
sysctl -q -p /etc/sysctl.d/99-fliperos-console.conf && cat /proc/sys/kernel/printk

echo "== HDA sound always on (power_save from fliperos-rootfs.sh) already on this boot"
if [[ -d /sys/module/snd_hda_intel/parameters ]]; then
  echo 0 > /sys/module/snd_hda_intel/parameters/power_save
  echo N > /sys/module/snd_hda_intel/parameters/power_save_controller
  echo "power_save=$(cat /sys/module/snd_hda_intel/parameters/power_save)"
fi

echo "== Sound without the Volume leveler"
# Ele saiu do Setup (lib/audio.sh): numa maquina que o tinha ligado, o
# asound.conf e regravado sem o compressor (com o som da tela ao vivo, ele
# derrubava todo programa que abre o som, inclusive o menu grafico).
(
  set +eu
  for f in "$lib"/*.sh; do
    # shellcheck source=/dev/null
    . "$f"
  done
  if grep -q fliperos_leveler "$ASOUND_CONF" 2> /dev/null; then
    audio_leveler_drop && echo "removed from $ASOUND_CONF"
  else
    audio_leveler_drop
    echo "was not on"
  fi
)

echo "== Setup > Joysticks > Button mapping buttons in every emulator"
if [[ -f /etc/fliperos/buttons.map ]]; then
  /opt/fliperos/bin/fliperos-buttons save /etc/fliperos/buttons.map | sed 's/^/saved: /'
else
  echo "no map (Setup > Joysticks > Button mapping)"
fi

# Model 2 e Model 3 sao o Keisho, do pacote fliperos-keisho (acima, pela
# updates/packages.list). O Supermodel sai, mas so depois que o Keisho
# chegou: sem ele o gabinete ficaria sem Model 3. As NVRAMs (~/nvram/model3)
# e a configuracao ficam: o Keisho le o mesmo <jogo>.nv. O Keisho que o Model
# 2 compilava no gabinete (~/.local/src/keisho) fica onde esta, sem uso.
echo "== Model 2 and 3 in Keisho (Supermodel removed)"
runuser -u fliperos -- env HOME=/home/fliperos /usr/local/bin/fliperos-sm2emu --migrate || true
# O Interlaced hacks e o filtro de cada programa (mode480_, deflicker_,
# deflicker_level_ no fliperos.conf) vao do supermodel ao fliperos-model3,
# quando o nome novo ainda nao tem o seu.
for key in mode480 deflicker deflicker_level; do
  if grep -q "^${key}_supermodel=" /etc/fliperos/fliperos.conf 2> /dev/null &&
    ! grep -q "^${key}_fliperos-model3=" /etc/fliperos/fliperos.conf; then
    sed -i "s/^${key}_supermodel=/${key}_fliperos-model3=/" /etc/fliperos/fliperos.conf
  fi
done
if dpkg -s fliperos-keisho > /dev/null 2>&1; then
  if dpkg -s fliperos-supermodel > /dev/null 2>&1; then
    DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=120 purge -y -q fliperos-supermodel ||
      echo "warning: could not remove Supermodel"
  fi
  echo "Keisho $(dpkg-query -W -f='${Version}' fliperos-keisho)"
else
  echo "warning: Keisho did not arrive (no network?); Supermodel stays until the next update"
fi
echo "== MAME 2010 XML (ROM cleaner)"
/opt/fliperos/bin/fliperos-romclean fetch-mame2010 /usr/local/share/fliperos/mame2010.xml.xz || echo "failed (no network?)"

echo "== Setup > Joysticks > Buttons layout: the buttons table of each MAME"
if [[ -s /etc/fliperos/buttons.layout ]]; then
  (
    set +eu
    for f in "$lib"/*.sh; do
      # shellcheck source=/dev/null
      . "$f"
    done
    buttons_layout_apply
    wc -l "$GAME_BUTTONS" "$GAME_BUTTONS_MAME2010" 2> /dev/null | sed '$d'
  )
else
  echo "no layout (Setup > Joysticks > Buttons layout)"
fi

echo "== FBNeo sets (the system of each one, for the RetroArch core)"
/opt/fliperos/bin/fliperos-fbneo fetch /usr/local/share/fliperos/fbneo-sets.tsv.xz || echo "failed (no network?)"


echo "== Folders in ~ (roms, bios, media, config)"
# A home e da pessoa: a ISO 0.18/0.19 trouxe ~/.local, ~/nvram e ~/save de
# root (fliperos-mkiso.sh), e sem gravar em ~/.local/share/xorg o X do
# desktop e dos emuladores nao abria. -xdev e sem seguir links: as pastas
# escolhidas pela pessoa em outro disco ficam como estao.
find /home/fliperos -xdev -user 0 -exec chown -h fliperos:fliperos {} + 2> /dev/null || true
runuser -u fliperos -- /opt/fliperos/bin/fliperos-roms
ls -ld /opt/fliperos/roms /opt/fliperos/bios
echo "core folders: $(find /home/fliperos/roms/retroarch -mindepth 1 -maxdepth 1 -type d | wc -l)"
echo "config: $(find /home/fliperos/config -mindepth 1 -maxdepth 1 -type l -printf '%f ')"

echo "== Scraper artwork in ~/media"
(
  set +eu
  for f in "$lib"/*.sh; do
    # shellcheck source=/dev/null
    . "$f"
  done
  # As pastas da rede guardadas: o automount que nao desiste num boot sem rede.
  netshare_units_upgrade
  # A de antes (~/.mame/scraped, ~/.attract/scraped, <pasta>/media) vai para
  # ~/media, e o frontend padrao passa a ler de la.
  scraper_media_migrate
  # As contas dos sites guardadas antes tambem para o scrape (o do frontend e
  # o do Setup, que rodam como o usuario).
  scraper_account_sync
  # O tema padrao do Attract-Mode Plus, baixado do GitHub dele se faltar
  # (config/fliperos-arcadeflow); as telas que estao no Basic passam para ele.
  if launcher_installed attractplus && [[ $(scraper_attract_layout) != Arcadeflow ]]; then
    /opt/fliperos/bin/fliperos-arcadeflow fetch || echo "Arcadeflow: not downloaded (no network?); the displays stay on Basic"
  fi
  # O Pillow da arte das telas do Arcadeflow, onde o tema ja esta instalado.
  [[ $(scraper_attract_layout) != Arcadeflow ]] || /opt/fliperos/bin/fliperos-arcadeflow pillow
  # A tela "Supermodel" dos frontends virou "Model 3" (o Keisho).
  frontends_supermodel_gone
  frontends_configure "$(launcher_current)"
  # A configuracao de 240p do ES-DE e do Pegasus instalados (lib/frontends.sh).
  frontends_240p
  frontends_attract_defaults
  frontends_arcadeflow_screen
  frontends_arcadeflow_systems
  for t in $MEDIA_TYPES; do
    echo "$t: $(find "$MEDIA_DIR/$t" -mindepth 2 -type f | wc -l) file(s)"
  done
)
# So se estiver no ar: em "After boot" (Setup > System > Services) ele sobe
# depois da primeira tela.
systemctl try-restart smbd 2> /dev/null || true
udevadm control --reload 2> /dev/null || true
# O dono dos hidraw que ja estao ligados (o 8BitDo pelo Bluetooth: grupo input,
# para a vibracao do frontend) sem esperar o controle reconectar. "change" nao
# roda as regras de ACTION=="add".
udevadm trigger --action=change --subsystem-match=hidraw 2> /dev/null || true
sed -n 's/^FLIPEROS_CMDLINE=//p' /etc/default/fliperos-boot

echo "== Services"
systemctl daemon-reload
systemctl enable --now systemd-timesyncd.service > /dev/null 2>&1 || true
# O update ao desligar e o ExecStop dele: so roda se ele subiu neste boot.
systemctl start fliperos-update-shutdown.service 2> /dev/null || true
# Mapeamentos de controle do SDL dos controles ligados agora (o servico tambem
# roda no boot e a cada controle ligado).
systemctl start fliperos-controllers.service 2> /dev/null || true
echo "SDL mappings: $(grep -vc '^#' /var/lib/fliperos/gamecontrollerdb.txt 2> /dev/null || echo 0)"
systemctl enable fliperos-padkeys.service > /dev/null 2>&1 || true
systemctl restart fliperos-padkeys.service
systemctl enable fliperos-gunkeys.service > /dev/null 2>&1 || true
systemctl restart fliperos-gunkeys.service
systemctl enable fliperos-osd.service > /dev/null 2>&1 || true
systemctl restart fliperos-osd.service
# O vigia de ~/themes (config/fliperos-themes.path): um tema largado na pasta
# se instala sozinho ja agora, sem esperar o proximo boot.
systemctl enable --now fliperos-themes.path > /dev/null 2>&1 || true
# O vigia da troca de tela pelo cabo (fliperos-setup/lib/screens.sh): com a
# troca desligada ele so confere a cada 5 s se ela foi ligada.
systemctl enable fliperos-screen-watch.service > /dev/null 2>&1 || true
systemctl restart fliperos-screen-watch.service
# O botao de desligar (config/fliperos-powerkey): o triggerhappy rele as
# teclas dele, e o logind a configuracao (pelo HUP, sem reiniciar: o X e as
# sessoes abertas dependem dele). O triggerhappy.socket do Ubuntu sai
# (mascarado pelo fliperos-rootfs.sh): o thd volta com o socket dele, que
# o udev alcanca.
systemctl stop triggerhappy.service triggerhappy.socket 2> /dev/null || true
systemctl daemon-reload
systemctl start triggerhappy.service 2> /dev/null || true
systemctl kill -s HUP systemd-logind.service 2> /dev/null || true
echo "fliperos-padkeys: $(systemctl is-active fliperos-padkeys.service)"
echo "fliperos-gunkeys: $(systemctl is-active fliperos-gunkeys.service)"
echo "fliperos-osd: $(systemctl is-active fliperos-osd.service)"
# Pixelcade: so sobe com o pixelweb baixado (Setup > Games > Extras).
systemctl restart fliperos-pixelcade.service 2> /dev/null || true
echo "fliperos-marquee: $(systemctl is-active fliperos-pixelcade.service 2> /dev/null)"
# ZeDMD: so sobe com o dmdserver baixado (Setup > Games > Extras).
systemctl restart fliperos-zedmd.service 2> /dev/null || true
echo "fliperos-zedmd: $(systemctl is-active fliperos-zedmd.service 2> /dev/null)"
# DOFLinx: so sobe com ele baixado (Setup > Games > Extras).
systemctl restart fliperos-doflinx.service 2> /dev/null || true
echo "fliperos-doflinx: $(systemctl is-active fliperos-doflinx.service 2> /dev/null)"
# Os discos que ja estavam ligados (os que aparecerem depois, pela udev).
lsblk -rnpo NAME,FSTYPE | awk '$2 != "" { print $1 }' | while read -r dev; do
  /opt/fliperos/bin/fliperos-automount "$dev" 2> /dev/null || true
done
echo "Disks: $(findmnt -rno TARGET | grep -c '^/media/fliperos/')"
# O transmission-daemon do pacote nao: o do Setup > Games > Downloader e o
# fliperos-transmission, que o Setup sobe quando um download e pedido (e o
# fliperos-downloader-boot.service, no boot, com um download pela metade).
systemctl disable --now transmission-daemon.service > /dev/null 2>&1 || true
systemctl mask transmission-daemon.service > /dev/null 2>&1 || true
systemctl try-restart fliperos-transmission.service
systemctl enable fliperos-downloader-boot.service > /dev/null 2>&1 || true
echo "fliperos-transmission: $(systemctl is-active fliperos-transmission.service 2> /dev/null)"

# Pelo fliperos-update (FLIPEROS_UPDATE=1) ele mesmo grava o manifesto e o
# nivel, e o tty1 e quem pediu o update: nao reinicia.
if [[ -n ${FLIPEROS_UPDATE:-} ]]; then
  echo "== Done (fliperos-update)"
  exit 0
fi
echo "== Update manifest and level (fliperos-update)"
python3 "$src/config/fliperos-update" record "$src" || echo "warning: the update manifest was not written"

# So reinicia o tty1 se nele estiver o menu (login, shell, sudo): um jogo,
# frontend ou o desktop aberto agora seria fechado no meio.
# Sem nada alem do menu, o grep -v nao acha nada e sai com 1: com pipefail
# isso parava o script aqui.
busy=$(pgrep -l -t tty1 | awk '{ print $2 }' | { grep -vxE 'login|zsh|bash|sudo|fliperos-tty1' || true; } |
  sort -u | tr '\n' ' ')
if [[ -z $busy ]]; then
  echo "== Restarting tty1 with the new flow"
  # O menu aberto (o Setup roda no pty do sudo, fora do tty1) e a interface
  # grafica dele: sem isto o Setup antigo ficava orfao e a interface podia
  # segurar o video, e o menu novo abria em texto.
  pkill -TERM -f '^bash /usr/local/(bin|lib/fliperos-setup)/fliperos-setup --menu' 2> /dev/null || true
  pkill -TERM -f 'fliperos-setup/gui/fliperos-gui --serve' 2> /dev/null || true
  # A interface ainda com o video na mao: o X do jogo do boot (modo jogo)
  # nao pegava a placa ("drmSetMaster failed") e o jogo nao abria.
  for ((i = 0; i < 50; i++)); do
    pgrep -f 'fliperos-setup/gui/fliperos-gui --serve' > /dev/null || break
    sleep 0.1
  done
  pkill -KILL -f 'fliperos-setup/gui/fliperos-gui --serve' 2> /dev/null || true
  systemctl restart getty@tty1.service
  echo "Done. To see the boot without text, reboot the cabinet."
else
  echo "== tty1 in use ($busy): not restarted. The new menu appears when it comes back."
fi
