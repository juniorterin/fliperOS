#!/bin/sh
# As telas de verdade do fliperos-setup para o catalogo das telas
# (docs/screens, tools/screens/render.sh): cada funcao screen_* de
# fliperos-setup e cada demo_* do tools/ui-demo.sh (as que montam um estado:
# discos externos, Batocera, pastas de rede...) roda no sistema falso do
# ui-demo.sh com a interface grafica sem tela (lib/ui.sh + gui/serve.py), e
# cada tela que ela mostra vira um PNG na tela logica (1x):
#
#   sh tools/screens/setup-screens.sh OUT_DIR     (dentro do fliperos-guitest)
#
# OUT_DIR/NOME.png e a primeira tela da funcao, NOME-2.png a segunda...;
# OUT_DIR/screens.txt lista as funcoes e quantas telas cada uma mostrou (0:
# precisa de argumento ou nao abre tela sozinha). O tamanho vem do
# FLIPEROS_GUI_SCREEN e a orientacao do FLIPEROS_GUI_ORIENTATION, como no
# programa. Nenhum comando de sistema roda: o ui-demo.sh troca todos por
# funcoes vazias, e tudo roda numa copia do repositorio em /tmp.
set -eu
out=$(realpath -m "$1")

if [ "${2:-}" = --one ]; then
  # Uma funcao (cada tarefa do xargs chama o script de novo: sh nao exporta
  # funcao). $copy vem do ambiente.
  fn=$3
  shots=$(mktemp -d) gui=$(mktemp -d)
  FLIPEROS_UI=gui FLIPEROS_GUI_HEADLESS=1 FLIPEROS_GUI_BG=stars FLIPEROS_SHOT_LOGICAL=1 \
    DEMO_CMDLINE=${DEMO_CMDLINE:-quiet splash} FLIPEROS_GUI_KEYS="" FLIPEROS_GUI_SHOTS="$shots" \
    UI_GUI_DIR="$gui" UI_GUI_BIN="$copy/fliperos-setup/gui/fliperos-gui" \
    timeout "${SETUP_SCREENS_TIMEOUT:-8}" bash "$copy/tools/ui-demo.sh" "$fn" < /dev/null > "$shots/log.txt" 2>&1 || true
  n=0
  for f in $(ls "$shots" | grep '\.png$' | sort); do
    n=$((n + 1))
    if [ $n = 1 ]; then cp "$shots/$f" "$out/$fn.png"; else cp "$shots/$f" "$out/$fn-$n.png"; fi
  done
  echo "$fn $n"
  rm -rf "$shots" "$gui"
  exit 0
fi

src=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$out"
rm -f "$out"/*.png "$out/screens.txt"
copy=$(mktemp -d)
cp -a "$src/fliperos-setup" "$src/tools" "$src/config" "$copy/"
export copy

# O que nao e tela: rotulos e nomes que outra tela imprime, desligar, o
# terminal, o que so despacha para outra tela (o painel web, o driver de
# video) e os estados que as demo_* montam; e as telas que uma demo_* abre com
# o estado (a funcao sozinha nao abre nada).
cat > "$copy/skip" << 'SKIP'
screen_atom15_blocked
screen_audio_mixer
screen_batocera_choice_label
screen_batocera_core_name
screen_bios_summary
screen_bluetooth_name
screen_cheevos_resume
screen_controller_map_missing
screen_controller_slot
screen_downloader_browser
screen_downloader_resume
screen_folders_label
screen_from_panel
screen_marquee_label
screen_marquee_theme_label
screen_power_hard
screen_power_now
screen_power_warm
screen_rom_cleaner_close
screen_terminal
screen_video_driver
screen_wine_hint
screen_wine_value_label
demo_external
demo_installed
demo_mediapacks
demo_mm
demo_netshare_fake
demo_shader
demo_first_boot_flow
demo_wizard_at
demo_wizard_fake
demo_wait
screen_amd_driver_check
screen_amd_driver_confirm
screen_amigavision
screen_atom15_confirm
screen_buttons_arcade
screen_buttons_interface
screen_buttons_pad
screen_buttons_pad_known
screen_colour_calibrate
screen_controller_capture_one
screen_converter_lowdot_ask
screen_custom_group
screen_custom_install_all
screen_downloader_changes
screen_first_boot
screen_first_boot_again
screen_first_boot_summary
screen_first_boot_update
screen_first_boot_welcome
screen_timezone
screen_folders_refresh
screen_frontend_custom_pick
screen_frontend_theme_copy
screen_hw_change_check
screen_low_dotclock_retest
screen_low_dotclock_test
screen_marquee_look
screen_mediapacks_pack
screen_mediapacks_start
screen_menu_sound_event
screen_mm_changed
screen_mm_identify
screen_mm_order
screen_netshare_next
screen_netshare_one
screen_nvidia_driver
screen_reload_if_updated
screen_rom_cleaner_pick
screen_update_check
screen_update_install
screen_whatsnew_check
SKIP

# As funcoes: screen_* do Setup e demo_* do ui-demo.sh, uma vez cada.
{
  grep -rhoE '^screen_[a-z0-9_]+ *\(\)' "$copy/fliperos-setup" | tr -d ' ()'
  grep -hoE '^demo_[a-z0-9_]+ *\(\)' "$copy/tools/ui-demo.sh" | tr -d ' ()'
} | sort -u | grep -vxF -f "$copy/skip" > "$copy/list"
xargs -P "${SETUP_SCREENS_JOBS:-8}" -I{} sh "$0" "$out" --one {} < "$copy/list" | sort > "$out/screens.txt"
rm -rf "$copy"
echo "$(grep -vc ' 0$' "$out/screens.txt") de $(wc -l < "$out/screens.txt") funcoes mostraram telas"
