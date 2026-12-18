# shellcheck shell=bash
# O update do FliperOS, em tres telas e nada mais: os pendentes com Install
# now / Read what changes / Not now, uma barra so e o fim. Abre no boot
# (fliperos-setup --update-check), quando a rede chega e pelo Setup > System
# > System Update (que tambem atualiza os pacotes). "Not now" deixa para o
# desligar (fliperos-update-shutdown) ou o proximo boot.

screen_update_check() {
  local list
  list=$(patch_pending) || return 0
  [[ -n $list ]] || return 0
  screen_update_install "$list"
  return 0
}

# update_done_quiet: o update acabou de entrar por esta tela. O menu nao
# repete o What's new dele (as notas estavam a um botao, e ficam no Setup >
# System > What's new) e o Setup se reabre sem o aviso "was updated"
# (screen_reload_if_updated). A versao gravada e a do Setup novo em disco:
# um update que troca a versao (o da ISO) nao mostra o changelog dela de novo.
update_done_quiet() {
  local version
  SETUP_JUST_UPDATED=1
  declare -F whatsnew_seen > /dev/null || return 0
  version=$(sed -n 's/^FLIPEROS_SETUP_VERSION=//p' "${SETUP_DIR:-/usr/local/lib/fliperos-setup}/fliperos-setup" 2> /dev/null |
    head -n 1)
  FLIPEROS_SETUP_VERSION=${version:-$FLIPEROS_SETUP_VERSION} whatsnew_seen
}

# screen_update_install LISTA [packages]: LISTA e o patch_pending
# ("N<TAB>reboot<TAB>titulo"). Com "packages" a mesma barra atualiza depois
# os pacotes do sistema (update_all).
screen_update_install() {
  local list=$1 packages=${2:-} title="FliperOS update" n reboot name first="" last="" restart=no text choice
  local notes="" result
  local -a lines=()
  while IFS=$'\t' read -r n reboot name; do
    [[ -n $n ]] || continue
    [[ -n $first ]] || first=$n
    last=$n
    [[ $reboot == yes ]] && restart=yes
    lines+=("Update $n: $name")
  done <<< "$list"
  [[ -n $last ]] || return 0
  # Curto, para caber no tubo: os titulos e as notas ficam no "Read what
  # changes".
  if [[ $first == "$last" ]]; then
    text="FliperOS update $last is ready."
  else
    text="FliperOS updates $first to $last are ready."
  fi
  [[ -n $packages ]] && text+=" The system packages are updated too."
  [[ $restart == yes ]] && text+=" The computer restarts at the end."
  while true; do
    choice=$(ui_menu "$title" "$text" apply "apply|Install now" "notes|Read what changes" \
      "later|Not now (installs when the cabinet powers off)") || choice=later
    case $choice in
      apply) break ;;
      notes)
        # As notas so quando pedidas: buscar todas e uma espera a mais.
        if [[ -z $notes ]]; then
          notes=$(mktemp)
          ui_info "$title" "Reading what changes..."
          # Sem as notas (a rede caiu), ao menos os titulos.
          patch_notes "$notes" || printf '%s\n\n' "${lines[@]}" > "$notes"
        fi
        ui_pager "What's new in this FliperOS update" "$notes" inicio rpg
        ;;
      *)
        log_info "FliperOS update: not now"
        [[ -n $notes ]] && rm -f "$notes"
        return 0
        ;;
    esac
  done
  [[ -n $notes ]] && rm -f "$notes"
  result=$(mktemp)
  local -a job=(patch_apply "$result")
  [[ -n $packages ]] && job=(update_all "$result")
  if run_with_progress "Updating FliperOS" "" "${job[@]}"; then
    restart=$(awk -F'\t' '$1 == "applied" && $3 == "yes" { print "yes"; exit }' "$result")
    n=$(awk -F'\t' '$1 == "applied" { n = $2 } END { print n }' "$result")
    rm -f "$result"
    update_done_quiet
    declare -F status_line > /dev/null && UI_STATUS=$(status_line)
    if [[ $restart == yes ]]; then
      ui_yesno "$title" "FliperOS is up to date (update ${n:-$last}). It needs a restart to finish. Restart now?" yes &&
        screen_power_now reboot
    else
      ui_msg "$title" "FliperOS is up to date (update ${n:-$last})." \
        "What changed stays in Setup > System > What's new."
    fi
  else
    rm -f "$result"
    ui_msg "$title" "$(ui_bad "The update did not finish.")" \
      "Nothing after the failed part was applied; it is offered again at the next boot." \
      "Log: /var/log/fliperos-update.log. Copies of the replaced files: $PATCH_BACKUPS."
  fi
  return 0
}


# screen_update_version (Setup > System > FliperOS version): escolhe o update
# que o gabinete usa, do que veio na ISO ao mais novo (fliperos-update goto).
# Um mais velho desfaz os que vieram depois e fica nele: o boot nao pergunta
# nem o desligar aplica, ate sair um update novo. O mais novo volta a seguir
# os updates.
screen_update_version() {
  local title="FliperOS version" list key value level=0 latest=0 hold="" reboot=no n state flag name text
  local choice default result ask applied
  local -a entries
  screen_need_internet "$title" || return 0
  # A lista vem do servidor: sem ela (a rede caiu, ou demorou demais), Try
  # again ou Back, sem prender a tela.
  while :; do
    ui_info "$title" "Reading the update list..."
    list=$(patch_versions) && [[ -n $list ]] && break
    ui_choice2 "$title" "Try again" "Back" "$(ui_bad "Could not read the update list.")" "" \
      "The network or the update server did not answer in time." || return 0
  done
  entries=()
  while IFS=$'\t' read -r n state flag name; do
    if [[ $n == *=* ]]; then
      key=${n%%=*}
      value=${n#*=}
      case $key in
        level) level=$value ;;
        latest) latest=$value ;;
        hold) hold=$value ;;
        reboot) reboot=$value ;;
      esac
      continue
    fi
    case $state in
      current) value="Installed now." ;;
      older) value="Earlier: undoes the ones after it." ;;
      *) value="Newer: installs the ones up to it." ;;
    esac
    ((n == latest)) && value+=" The newest."
    [[ $flag == yes ]] && value+=" Needs a restart."
    entries+=("$n|Update $n: $name|$value")
  done <<< "$list"
  text="This cabinet is at update $level"
  if [[ -n $hold ]]; then
    text+=", chosen by hand: the boot only offers an update newer than $latest."
  elif ((level == latest)); then
    text+=", the newest."
  else
    text+="."
  fi
  [[ $reboot == yes ]] && text+=" Restart the computer to finish the last change."
  text+=" Choose the update to use."
  default=$level
  [[ -n $hold ]] && entries=("latest|Follow the updates|Back to the newest and to the updates offered at boot." "${entries[@]}")
  choice=$(UI_STYLE=list ui_menu_hints "$title" "$text" "$default" "${entries[@]}" \
    "return|Return|Back to System.") || return 0
  case $choice in
    return | "") return 0 ;;
    latest) n=$latest ;;
    *) n=$choice ;;
  esac
  if ((n == level)); then
    if ((n < latest)) && [[ -z $hold ]]; then
      ui_yesno "$title" "Stay on update $n? The boot stops offering the updates after it until a new one comes out." no ||
        return 0
    elif [[ $choice != latest ]]; then
      ui_msg "$title" "This cabinet is already at update $n."
      return 0
    fi
  elif ((n < level)); then
    ask="Go back to update $n? The updates after it are undone (the files they replace are copied to $PATCH_BACKUPS) and the cabinet stays on update $n until a new update comes out."
    ui_yesno "$title" "$ask" no || return 0
    screen_need_internet "$title" || return 0
  else
    ui_yesno "$title" "Install the updates up to update $n?" yes || return 0
    screen_need_internet "$title" || return 0
  fi
  result=$(mktemp)
  if run_with_progress "Changing the FliperOS version" "" patch_goto "$n" "$result"; then
    applied=$(awk -F'\t' '($1 == "applied" || $1 == "back") && $3 == "yes" { print "yes"; exit }' "$result")
    rm -f "$result"
    update_done_quiet
    UI_STATUS=$(status_line)
    if [[ $applied == yes ]]; then
      ui_yesno "$title" "FliperOS is at update $n. It needs a restart to finish. Restart now?" yes &&
        screen_power_now reboot
    else
      ui_msg "$title" "FliperOS is at update $n." "The copies of the replaced files are in $PATCH_BACKUPS."
    fi
  else
    rm -f "$result"
    ui_msg "$title" "$(ui_bad "The change did not finish.")" \
      "Log: /var/log/fliperos-update.log. Copies of the replaced files: $PATCH_BACKUPS."
  fi
  return 0
}
