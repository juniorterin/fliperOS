#!/usr/bin/env bash
# Abre uma tela do fliperos-setup num sistema falso (GPU Radeon com VGA-1,
# dois discos, rede), para conferir o layout sem hardware nem ISO:
#
#   tools/ui-demo.sh TELA [LARGURA ALTURA]
#
# Roda dentro de um tmux do tamanho pedido (80x30 = 640x480 com a fonte
# 8x16; 64x24 = 512x384) no container do tools/ui-snapshot.sh. Nenhum
# comando de sistema de verdade e executado: particionar, montar, nmcli e
# afins sao funcoes vazias aqui.
#
# As telas leem variaveis globais (resultado do teste, disco escolhido) que
# as funcoes demo_* preenchem.
# shellcheck disable=SC2034
set -o pipefail
shopt -s extglob

SRC=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
FAKE=$(mktemp -d /tmp/fliperos-demo.XXXXXX)

export DRM_SYSFS=$FAKE/drm FLIPEROS_ETC=$FAKE/etc FLIPEROS_CONF=$FAKE/etc/fliperos.conf
export FLIPEROS_LOG=$FAKE/setup.log PROC_CMDLINE=$FAKE/cmdline SWITCHRES_INI=$FAKE/etc/switchres.ini
export MAME_INI=$FAKE/etc/mame.ini XORG_CONF=$FAKE/etc/xorg.conf BOOT_DEFAULTS=$FAKE/etc/fliperos-boot
export SESSIONS_TABLE=$SRC/config/fliperos-sessions.conf SESSION_FILE=$FAKE/etc/session
export VIDEO_CHECK=$FAKE/bin/fliperos-video-check FLIPEROS_NO_SPEECH=1 PATH=$FAKE/bin:$PATH
export DISK_INVENTORY_JSON=$FAKE/lsblk.json LIVE_MEDIUM=$FAKE/nomedium SYS_BLOCK=$FAKE/sysblock
# Os jogos custom: o fliperos-customgame deste repositorio (as configuracoes do Windows leem as opcoes dele).
export CUSTOM_GAMES_TOOL=$SRC/config/fliperos-customgame

mkdir -p "$DRM_SYSFS/card0-VGA-1" "$DRM_SYSFS/card0-DVI-D-1" "$FAKE/pci/0000:01:00.0/graphics/fb0" \
  "$FAKE/drivers/radeon" "$FLIPEROS_ETC" "$FAKE/bin"
ln -s "$FAKE/drivers/radeon" "$FAKE/pci/0000:01:00.0/driver"
mkdir -p "$DRM_SYSFS/card0" && ln -s "$FAKE/pci/0000:01:00.0" "$DRM_SYSFS/card0/device"
printf 'disconnected\n' > "$DRM_SYSFS/card0-VGA-1/status"
printf '640x480i\n640x480\n' > "$DRM_SYSFS/card0-VGA-1/modes"
: > "$DRM_SYSFS/card0-VGA-1/edid"
printf 'disconnected\n' > "$DRM_SYSFS/card0-DVI-D-1/status"
: > "$DRM_SYSFS/card0-DVI-D-1/edid"
printf '%s\n' "${DEMO_CMDLINE:-boot=live fliperos.boot=15khz video=640x480iS quiet splash}" > "$PROC_CMDLINE"
cat > "$FAKE/bin/lspci" << 'EOF'
#!/bin/bash
echo '01:00.0 "VGA compatible controller" "Advanced Micro Devices, Inc. [AMD/ATI]" "Oland PRO [Radeon R7 240/340 / Radeon 520]" -r87 "Advanced Micro Devices, Inc. [AMD/ATI]" "Device 0b0c"'
EOF
cat > "$FAKE/bin/fliperos-video-check" << 'EOF'
#!/bin/bash
echo '{"outputs":[{"card":"/dev/dri/card0","connector":"VGA-1","active":true,"width":640,"height":480,"horizontal_khz":15.690,"vertical_hz":59.98,"interlaced":true}]}'
EOF
cat > "$FAKE/bin/hostname" << 'EOF'
#!/bin/bash
echo fliperos
EOF
cat > "$FAKE/bin/ip" << 'EOF'
#!/bin/bash
echo '2: eth0    inet 192.168.0.20/24 brd 192.168.0.255 scope global eth0'
EOF
chmod +x "$FAKE"/bin/*
cat > "$DISK_INVENTORY_JSON" << 'EOF'
{"blockdevices":[
 {"path":"/dev/sda","type":"disk","size":500107862016,"model":"Samsung SSD 870 EVO","vendor":"ATA","serial":"S1","tran":"sata","rm":false,"hotplug":false,"ro":false,"mountpoints":[null]},
 {"path":"/dev/nvme0n1","type":"disk","size":1000204886016,"model":"KINGSTON SNV2S1000G","vendor":null,"serial":"S2","tran":"nvme","rm":false,"hotplug":false,"ro":false,"mountpoints":[null]},
 {"path":"/dev/sdb","type":"disk","size":32010928128,"model":"Ultra","vendor":"SanDisk","serial":"S3","tran":"usb","rm":true,"hotplug":true,"ro":false,"mountpoints":[null],
  "children":[{"path":"/dev/sdb1","type":"part","size":32010928128,"mountpoints":["/run/live/medium"]}]}
]}
EOF
printf '\tmonitor                   arcade_15\n' > "$SWITCHRES_INI"


for f in "$SRC"/fliperos-setup/lib/*.sh "$SRC"/fliperos-setup/screens/*.sh; do
  # shellcheck source=/dev/null
  source "$f"
done
drm_set_status() { :; }
sleep() { :; }
recovery_find() { :; }
speak() { :; }

# A orientacao pedida pelo catalogo (tools/screens/render.sh): o ui_gui_start le a do fliperos.conf.
[[ ${FLIPEROS_GUI_ORIENTATION:-horizontal} == horizontal ]] || conf_set orientation "$FLIPEROS_GUI_ORIENTATION"
UI_STATUS="fliperos (192.168.0.20)"
ui_init

demo_progress() {
  {
    printf '@step 3 Creating the partition table\n'
    printf '@msg Partitions created on /dev/sda\n'
    printf '@step 8 Copying system files\n'
    printf '@pct 52\n'
    read -r _ < /dev/tty
  } | screen_progress "Installing FliperOS" "Samsung SSD 870 EVO (/dev/sda, 500 GB)"
}

demo_failed() {
  PROGRESS_FAIL_STEP="Installing the bootloader"
  PROGRESS_FAIL_MSG="limine: failed to open /dev/sda: Device or resource busy"
  screen_progress_failed "Installation failed"
}

demo_results() {
  OT_CONN=card0-VGA-1
  OT_FLAGS=se
  VT_STATUS=disconnected
  VT_FORCED=1
  screen_testing_results
}

demo_testing() {
  ui_timed_confirm "Testing output VGA-1" 600 "I can see this screen" \
    "$(ui_fields "Output|VGA-1" "GPU|AMD Radeon HD 8570 / R7 240/340" "Test|round 1 of 3")" "" \
    "If you can see this screen clearly, press ENTER." \
    "If nothing happens, the next output is tested in 10 seconds."
}

demo_confirm() {
  DISK_CHOSEN=/dev/sda
  screen_disk_confirm
}

demo_main() {
  UI_STATUS="fliperos (192.168.0.20) - 23% used on /"
  screen_main_menu
}

# Setup > System > Services sem systemd: a tabela de um gabinete.
demo_services() {
  services_rows() {
    printf '%s\n' "ssh|SSH|boot|$(services_field ssh 4)" "samba|Network share|after|$(services_field samba 4)" \
      "avahi|fliperos.local|boot|$(services_field avahi 4)" "wifi|Wi-Fi|off|$(services_field wifi 4)" \
      "downloader|Downloader|after|$(services_field downloader 4)"
  }
  services_save() { :; }
  screen_services
}

# Video Setup > Interlaced hacks num gabinete de 15 kHz, com tudo instalado e
# alguns programas ja entrelacados.
demo_mode480() {
  export RA_HOME=$FAKE/retroarch
  mode480_installed() { return 0; }
  conf_set frequency 15k
  mode480_set flycast filter medium
  mode480_set pcsx2 filter strong
  mode480_set psx pure
  screen_mode480
}

# Video Setup > Colour calibration com uma placa como a do gabinete (tabela
# de gama, sem CTM, output_csc).
demo_colour() {
  COLOR_BIN=$FAKE/bin/fliperos-color
  printf '#!/bin/sh\n[ "$1" = caps ] && printf "lut 256\\nctm no\\nrange output_csc\\n"\nexit 0\n' > "$COLOR_BIN"
  chmod +x "$COLOR_BIN"
  conf_set color_brightness 3
  conf_set color_temperature 9300
  screen_colour
}

# Setup > Games > Folders > External storage: um HD externo com um Batocera
# filesystem (batocera/roms/<console>, bios, saves) e outro, comum, de 500 GB;
# em ~ uma pasta de ROMs com um atalho para o primeiro.
demo_external() {
  local media=$FAKE/media home=$FAKE/home name n
  FOLDERS_HOME=$home FOLDERS_MOUNTS=$media STORAGE_MOUNTS=$media STORAGE_STATE=$FAKE/state FOLDERS_SCRIPT=$FAKE/none
  BATOCERA_TABLE=$SRC/config/batocera-systems.list BATOCERA_LIST=$home/.config/fliperos/batocera.list
  RA_INFO_DIR=$FAKE/info RA_CORES_DIR=$FAKE/cores ROMS_DIR=$home/roms CUSTOM_GAMES_PACKAGES=$home/roms/custom-packages
  mkdir -p "$home/roms/mame" "$home/bios" "$home/media" "$FAKE/info" "$FAKE/cores" "$media/TOSHIBA" "$home/.config/fliperos"
  for name in snes megadrive psx atomiswave naomi gba n64 mame dreamcast neogeo atari2600 pcengine; do
    mkdir -p "$media/BATOCERA/batocera/roms/$name"
    for n in 1 2 3; do : > "$media/BATOCERA/batocera/roms/$name/game$n.zip"; done
  done
  mkdir -p "$media/BATOCERA/batocera/roms/zzz-unknown" "$media/BATOCERA/batocera/bios" "$media/BATOCERA/batocera/saves"
  printf 'display_name = "%s"\ncorename = "%s"\nsystemid = "%s"\nsupported_extensions = "%s"\n' \
    Snes9x Snes9x super_nes "smc|sfc" > "$FAKE/info/snes9x_libretro.info"
  printf 'display_name = "%s"\ncorename = "%s"\nsystemid = "%s"\nsupported_extensions = "%s"\n' \
    bsnes bsnes super_nes "smc|sfc" > "$FAKE/info/bsnes_libretro.info"
  printf 'display_name = "%s"\ncorename = "%s"\nsystemid = "%s"\nsupported_extensions = "%s"\n' \
    "Genesis Plus GX" "Genesis Plus GX" mega_drive "md|bin" > "$FAKE/info/genesis_plus_gx_libretro.info"
  # Os cores que a tabela prefere para os consoles da demonstracao.
  while IFS='|' read -r name corename sysid exts; do
    printf 'display_name = "%s"\ncorename = "%s"\nsystemid = "%s"\nsupported_extensions = "%s"\n' \
      "$corename" "$corename" "$sysid" "$exts" > "$FAKE/info/${name}_libretro.info"
  done << 'EOF'
stella|Stella|atari_2600|a26|bin
mgba|mGBA|game_boy_advance|gba|gb
pcsx_rearmed|PCSX-ReARMed|playstation|cue|bin|chd
mupen64plus_next|Mupen64Plus-Next|nintendo_64|n64|z64
mednafen_pce_fast|Beetle PCE Fast|pc_engine|pce|chd
fbneo|FinalBurn Neo|neogeo|zip
EOF
  : > "$FAKE/cores/snes9x_libretro.so"
  : > "$FAKE/cores/genesis_plus_gx_libretro.so"
  cat > "$FAKE/bin/mountpoint" << 'EOF'
#!/bin/bash
for last; do :; done
case "$last" in /tmp/fliperos-demo.*/media/*) exit 0 ;; esac
exit 1
EOF
  cat > "$FAKE/bin/df" << 'EOF'
#!/bin/bash
for last; do :; done
size=500107862016
case "$last" in */BATOCERA) size=1000204886016 ;; esac
case "$*" in *size*) echo Size; echo "$size" ;; *avail*) echo Avail; echo "$((size * 6 / 10))" ;; esac
EOF
  cat > "$FAKE/bin/findmnt" << 'EOF'
#!/bin/bash
for last; do :; done
case "$*" in
  *UUID*) echo "UUID-${last##*/}" ;;
  *FSTYPE*) case "$last" in */BATOCERA) echo ntfs ;; *) echo exfat ;; esac ;;
esac
EOF
  chmod +x "$FAKE/bin/mountpoint" "$FAKE/bin/df" "$FAKE/bin/findmnt"
  folders_cli_refresh() { :; }
  frontends_configure() { :; }
}

demo_folders() { demo_external; screen_folders; }
demo_external_hub() { demo_external; screen_external_storage; }
# O mesmo menu, com o azulejo do Batocera filesystem ja escolhido (o harness nao fotografa uma troca de selecao).
demo_external_hub_batocera() {
  demo_external
  eval "$(declare -f ui_menu_hints | sed '1s/ui_menu_hints/ui_menu_hints_real/')"
  ui_menu_hints() { ui_menu_hints_real "$1" "$2" batocera "${@:4}"; }
  screen_external_storage
}
# Formatar: a confirmacao, a escolha do formato e a ultima chance, sem formatar nada.
demo_format() {
  demo_external
  storage_cli() {
    case $1 in
      format-info) echo "WD Elements 25A2|1000204886016|TOSHIBA|exfat|612345678901|/dev/sdb1|0" ;;
      *) echo "demo: nothing is formatted" ;;
    esac
  }
  screen_storage_format "$FAKE/media/TOSHIBA"
}
# External storage com o azulejo da Network folder ja escolhido.
demo_external_hub_netshare() {
  demo_external
  eval "$(declare -f ui_menu_hints | sed '1s/ui_menu_hints/ui_menu_hints_real/')"
  ui_menu_hints() { ui_menu_hints_real "$1" "$2" netshare "${@:4}"; }
  screen_external_storage
}
# Network folder: duas pastas guardadas (uma em uso, outra com o computador
# desligado), sem montar nada.
demo_netshare_fake() {
  demo_external
  netshare_available() { return 0; }
  netshare_list() {
    printf '%s\n' "retronas|192.168.1.20|retronas|retronas|$FAKE/media/retronas|mounted" \
      "ps2|192.168.1.20|ps2|retronas|$FAKE/media/ps2|waiting"
  }
  netshare_offline() { [[ $1 == */ps2 ]]; }
  netshare_in_use() { [[ $1 == */retronas ]]; }
}
demo_netshares() { demo_netshare_fake; screen_netshares; }
demo_netshare_one() { demo_netshare_fake; screen_netshare_one retronas; }
demo_storage() { demo_external; screen_storage; }
demo_batocera() { demo_external; screen_batocera; }
# O Batocera filesystem ja ligado: os consoles com o core de cada um.
demo_batocera_used() {
  demo_external
  batocera_use "$FAKE/media/BATOCERA" > /dev/null
  screen_batocera_disk "$FAKE/media/BATOCERA"
}
demo_cores() {
  demo_external
  batocera_use "$FAKE/media/BATOCERA" > /dev/null
  screen_batocera_consoles "$FAKE/media/BATOCERA"
}
demo_shortcuts() {
  demo_external
  folders_link roms/mame "$FAKE/media/TOSHIBA" > /dev/null 2>&1
  screen_folders_shortcuts
}

# As telas que so abrem com um estado (um aviso de boot, um driver em teste,
# uma captura de botao...): cada demo_* monta o estado com funcoes falsas e
# abre a tela, para o catalogo das telas (tools/screens/setup-screens.sh).
demo_installed() {
  is_installed() { return 0; }
  is_live() { return 1; }
}
# Uma espera sem fim (o sleep daqui e vazio): a tela fica aberta.
demo_wait() { command sleep 30; return 1; }
demo_amd_driver_check() {
  demo_installed
  amd_driver_mismatch() { echo "card0|radeon|amdgpu"; }
  drm_card_name() { echo "AMD Radeon R9 380"; }
  screen_amd_driver_check
}
demo_amd_driver_confirm() {
  amd_driver_trial() { echo amdgpu; }
  amd_driver_trial_running() { return 0; }
  AMD_TRIAL_SECONDS=30
  screen_amd_driver_confirm
}
demo_amigavision() {
  AMIGAVISION_CMD=$FAKE/bin/amigavision
  printf '#!/bin/sh\n[ "$1" = status ] && printf "state=done\\n"\nexit 0\n' > "$AMIGAVISION_CMD"
  chmod +x "$AMIGAVISION_CMD"
  screen_amigavision amiberry Amiga
}
demo_atom15_confirm() {
  atom15_trial_active() { return 0; }
  atom15_flashed() { return 0; }
  ATOM15_SECONDS=60
  screen_atom15_confirm
}
demo_buttons_arcade() {
  ui_capture_wait() { demo_wait; }
  screen_buttons_arcade "Controllers" 1 6 "$FAKE/map" 3 "Arcade stick"
}
demo_buttons_interface() {
  ui_capture_wait() { demo_wait; }
  screen_buttons_interface "Controllers" 1 "$FAKE/map" 3 "Arcade stick" arcade
}
demo_buttons_pad() {
  ui_capture_wait() { demo_wait; }
  buttons_identify() { return 1; }
  screen_buttons_pad "Controllers" 1 "$FAKE/map" 3 "8BitDo SN30 Pro"
}
demo_buttons_pad_known() {
  buttons_identify() { printf 'type=xbox\nknown=1\n'; }
  screen_buttons_pad_known "Controllers" 1 3 "Xbox Wireless Controller" "$FAKE/map"
}
demo_colour_calibrate() {
  SETUP_REMOTE=1
  screen_colour_calibrate
}
demo_controller_capture_one() {
  ui_capture_wait() { demo_wait; }
  screen_controller_capture_one "Player 1" 1 3 "Arcade stick" arcade 6 b1
}
demo_controller_capture_pad() {
  ui_capture_wait() { demo_wait; }
  screen_controller_capture_one "Player 2" 2 4 "8BitDo SN30 Pro" pad 12 b1
}
demo_converter_lowdot_ask() {
  conf_set lowdot_ask 1
  screen_converter_lowdot_ask
}
demo_custom_group() {
  CUSTOM_GAMES_DIR=$FAKE/custom
  mkdir -p "$CUSTOM_GAMES_DIR/Windows"
  customgames_list() { printf '%s\n' "Windows|Ed Hunter" "Windows|MK Trilogy" "Windows|Metal Slug X"; }
  customgames_kind_label() { echo Windows; }
  customgames_snap() { return 1; }
  customgames_group_logo() { return 1; }
  screen_custom_group Windows
}
demo_custom_install_all() {
  customgames_pending_ok() { printf '%s\n' "edhunter.zip|Windows|||new|" "mkt.zip|Windows|||new|"; }
  screen_custom_group_pick() { demo_wait; }
  ui_info "Install all" "Install the 2 new packages in which group?"
  screen_custom_install_all
}
demo_downloader_changes() {
  DOWNLOADER_STATE=$FAKE/downloader
  mkdir -p "$DOWNLOADER_STATE" && : > "$DOWNLOADER_STATE/roms.plan"
  downloader() { printf 'roms\tadd\t120\t5368709120\nchds\tdelete\t3\t2147483648\n'; }
  screen_downloader_changes
}
# O assistente do primeiro boot (screens/first-boot.sh) num gabinete inventado:
# demo_wizard_fake poe a maquina, demo_wizard_at PASSO abre o cartao dele com os
# anteriores respondidos.
demo_wizard_fake() {
  mkdir -p "$(dirname "$WIZARD_FILE")"
  net_online() { return 0; }
  net_reaches() { return 0; }
  net_connecting() { return 1; }
  net_wifi_devices() { echo wlan0; }
  net_ips() { echo 192.168.0.20; }
  wizard_controls_ready() { return "${DEMO_NO_PAD:-0}"; }
  buttons_players_line() { echo "Players now: 2 of 2 mapped (controllers connected: 2)"; }
  region_timezone() { echo America/Sao_Paulo; }
  region_keyboard() { echo br:abnt2; }
  date() { echo 21:30; }
  video_monitor_label() { echo "Generic 15.7 kHz"; }
  audio_current() { echo 0,0; }
  audio_devices() { echo "0,0|HDA Intel PCH: ALC887-VD Analog"; }
  audio_volume() { echo 80; }
  password_is_default() { return 0; }
  storage_list() { echo "/media/fliperos/GAMES|GAMES|ext4|2000398934016|1200000000000|1|none"; }
  launcher_current() { echo fliperos; }
  launcher_label() { echo "FliperOS Frontend"; }
  launcher_set() { :; }
  ui_engine_current() { echo web; }
  themes_active_name() { echo "FliperOS"; }
  cheevos_logged_in() { return 1; }
  cheevos_label() { echo "not signed in"; }
  hw_low_latency_ok() { return 0; }
  services_rows() { printf '%s\n' "ssh|SSH|boot|" "samba|Network share|after|" "wifi|Wi-Fi|off|"; }
  cloud_status() { :; }
  extras_installed() { return 1; }
  extras_list() {
    printf '%s\n' "wine|0|Wine (Windows programs)" "portproton|0|PortProton (Windows games)" "steam|0|Steam" \
      "zedmd|0|ZeDMD (LED marquee)" "stream|0|Live screen (web panel)"
  }
  emulators_list() {
    printf '%s\n' "ppsspp|0|fetch|PPSSPP (PSP)" "xemu|0|fetch|xemu (Xbox, Chihiro)" "amiberry|0|fetch|Amiberry (Amiga)" \
      "duckstation|0|fetch|DuckStation (PlayStation)" "fightcade|0|fetch|Fightcade 2 (online)"
  }
  gpu_needs() { return 1; }
  patch_pending() { :; }
  screen_reboot_now() { :; }
  region_country() { echo BR; }
  cabinet_name_py() { echo CHERRY; }
  region_zones() { printf 'America/%s\n' Sao_Paulo Manaus Recife Fortaleza Belem Cuiaba Porto_Velho; }
  region_timezone_set() { :; }
}
demo_wizard_at() {
  local id
  demo_wizard_fake
  printf 'started=1\nqueue=%s\n' "${DEMO_QUEUE:-emulator:ppsspp emulator:xemu extra:zedmd}" > "$WIZARD_FILE"
  wizard_set step.network "done"
  for id in $(wizard_steps); do
    [[ $id == "$1" ]] && break
    case $id in password | cheevos | disk) wizard_set "step.$id" skipped ;; *) wizard_set "step.$id" "done" ;; esac
  done
  if [[ $1 == ready ]]; then
    wizard_set ready 1
    screen_first_boot_summary
  else
    screen_first_boot
  fi
}
demo_first_boot() { demo_wizard_fake; : > "$WIZARD_FILE"; screen_first_boot; }
# O fluxo inteiro, com as teclas (o video da previa).
demo_first_boot_flow() {
  demo_wizard_fake
  DEMO_NO_PAD=1
  screen_controllers_map() { DEMO_NO_PAD=0; }
  wizard_queue_install() { printf '@step 20 Downloading\n@pct 60\n@pct 100\n'; }
  : > "$WIZARD_FILE"
  screen_first_boot
}
demo_first_boot_network() {
  demo_wizard_fake
  net_online() { return 1; }
  printf 'started=1\n' > "$WIZARD_FILE"
  screen_first_boot
}
demo_first_boot_controls_needed() { DEMO_NO_PAD=1 demo_wizard_at controls; }
demo_first_boot_controls() { demo_wizard_at controls; }
demo_first_boot_region() { demo_wizard_at region; }
demo_first_boot_picture() { demo_wizard_at picture; }
demo_first_boot_sound() { demo_wizard_at sound; }
demo_first_boot_name() { demo_wizard_at name; }
demo_first_boot_password() { demo_wizard_at password; }
demo_first_boot_disk() { demo_wizard_at disk; }
demo_first_boot_emulators() { demo_wizard_at emulators; }
demo_first_boot_extras() { demo_wizard_at extras; }
demo_first_boot_frontend() { demo_wizard_at frontend; }
demo_first_boot_cheevos() { demo_wizard_at cheevos; }
demo_first_boot_marquee() { demo_wizard_at marquee; }
demo_first_boot_latency() { demo_wizard_at latency; }
demo_first_boot_services() { demo_wizard_at services; }
demo_first_boot_cloud() { demo_wizard_at cloud; }
demo_first_boot_downloads() {
  demo_wizard_at_downloads() { printf '@step 34 Downloading PPSSPP\n'; demo_wait; }
  demo_wizard_fake
  wizard_queue_install() { demo_wizard_at_downloads; }
  printf 'started=1\nready=1\nqueue=emulator:ppsspp emulator:xemu extra:zedmd extra:stream\n' > "$WIZARD_FILE"
  screen_first_boot
}
demo_first_boot_ready() { demo_wizard_at ready; }
demo_first_boot_ready_failed() {
  demo_wizard_fake
  printf 'started=1\nready=1\nreboot=1\nfailed=emulator:xemu\nstep.controls=done\nstep.region=done\nstep.sound=skipped\n' > "$WIZARD_FILE"
  screen_first_boot_summary
}
demo_timezone() {
  demo_wizard_fake
  screen_timezone
}
demo_keyboard_layout() { demo_wizard_fake; screen_keyboard_layout; }
demo_first_boot_update() {
  net_online() { return 0; }
  patch_pending() { printf '180\tno\tScreen filter for LED and LCD TVs\n'; }
  patch_apply() { demo_wait; }
  screen_first_boot_update
}
demo_folders_refresh() {
  frontends_configure() { demo_wait; }
  screen_folders_refresh roms
}
demo_frontend_custom_pick() {
  launcher_custom_list() { echo "custom-pegasus|Pegasus"; }
  screen_frontend_custom_pick
}
demo_frontend_theme_copy() {
  themes_list() {
    printf 'esqueleto\tEsqueleto\t1.0\tbundled\t\t\t\nfliperos\tFliperOS\t1.1\tbundled\t\tactive\t\n'
  }
  screen_frontend_theme_copy
}
demo_hw_change_check() {
  demo_installed
  screen_converter_lowdot_ask() { :; }
  video_hw_changed() { echo "AMD Radeon R7 240|AMD Radeon R9 380"; }
  screen_hw_change_check
}
demo_low_dotclock_retest() {
  video_conf_card() { echo card0; }
  conf_set connector DP-1
  conf_set monitor generic_15
  SETUP_REMOTE=0
  unset DISPLAY
  drm_output_low_dotclock_testable() { return 0; }
  drm_output_low_dotclock() { return 1; }
  monitor_frequency() { echo 15k; }
  have() { return 0; }
  screen_low_dotclock_retest
}
demo_marquee_look() {
  screen_marquee_look fit "Marquee art" "How the art fills the marquee." \
    "fill|Fill|The art covers the whole marquee; the edges may be cut." \
    "fit|Fit|The whole art, with bars where it is narrower." \
    "stretch|Stretch|The whole art, stretched to the marquee."
}
demo_mediapacks() {
  mediapacks_get() { printf 'p1\tsnap\tsnes,megadrive\tmagnet:?xt=urn:btih:0123456789abcdef\tNo-Intro snaps\tfliperos\n'; }
  mediapacks_keys() { printf '%s\n' "snes|x|x|120" "megadrive|x|x|80"; }
  mediapacks_status() { :; }
  mediapacks_type_label() { echo screenshots; }
}
demo_mediapacks_pack() {
  demo_mediapacks
  screen_mediapacks_pack p1
}
demo_mediapacks_start() {
  demo_mediapacks
  downloader_service_on() { :; }
  mediapacks_finish() { :; }
  screen_mediapacks_watch() { demo_wait; }
  mediapacks_start() { printf 'files=180\ngames=180\nkept=20\nbytes=1288490188\n' > "$2"; }
  run_with_progress() { shift 2; "$@"; }
  screen_mediapacks_start p1
}
demo_menu_sound_event() {
  menu_sound_rows() { printf '%s\n' "select|Select|select.wav|80"; }
  screen_menu_sound_event select
}
demo_mm() {
  mm_screens() { printf '%s\n' VGA-1 DVI-I-1; }
  mm_count() { echo 2; }
}
demo_mm_changed() {
  demo_mm
  mm_mame_prepare() { demo_wait; }
  screen_mm_changed
}
demo_mm_identify() {
  demo_mm
  mm_blink() { demo_wait; }
  screen_mm_identify
}
demo_mm_order() {
  demo_mm
  mm_orders() { printf '%s\n' "VGA-1,DVI-I-1|VGA-1, then DVI-I-1" "DVI-I-1,VGA-1|DVI-I-1, then VGA-1"; }
  screen_mm_order
}
demo_netshare_next() {
  demo_netshare_fake
  netshare_layout() { echo batocera; }
  screen_netshare_next "$FAKE/media/retronas" ready
}
demo_nvidia_driver() {
  demo_installed
  nvidia_card() { echo card0; }
  nvidia_driver() { echo nouveau; }
  nvidia_installed() { return 1; }
  drm_card_driver() { echo nouveau; }
  drm_card_name() { echo "NVIDIA GeForce GT 710"; }
  screen_nvidia_driver
}
demo_reload_if_updated() {
  SETUP_STAMP=old
  setup_stamp() { echo new; }
  SETUP_DIR=$FAKE/setup
  mkdir -p "$SETUP_DIR"
  printf '#!/bin/sh\nexec sleep 30\n' > "$SETUP_DIR/fliperos-setup"
  chmod +x "$SETUP_DIR/fliperos-setup"
  screen_reload_if_updated
}
demo_rom_cleaner_pick() { screen_rom_cleaner_pick players ""; }
demo_rom_cleaner_check() { screen_rom_cleaner_pick controls ""; }
demo_update_check() {
  patch_pending() { printf '%s\n' "179$(printf '\t')no$(printf '\t')PSP, FBNeo GGPO, kernel" "180$(printf '\t')yes$(printf '\t')Screen filter for LED and LCD TVs"; }
  screen_update_check
}
demo_whatsnew_check() {
  demo_installed
  whatsnew_text() {
    printf '%s\n\n' "FliperOS 0.37" "Every screen fits the monitor: LED and LCD TVs get a wider menu, frontend and Matchmaker." \
      "Screen filter: a RetroArch shader over the whole system, on LED and LCD screens." \
      "A mouse works too: point and click, the wheel scrolls."
  }
  whatsnew_seen() { :; }
  screen_whatsnew_check
}
# O filtro de tela (so numa tela de LED/LCD): o Video Setup com o item e a
# tela de escolha, com os presets ja instalados.
demo_shader() {
  conf_set monitor lcd
  SHADER_LIB=$FAKE/librashader.so SHADER_DIR=$FAKE/shaders
  : > "$SHADER_LIB"
  local key path
  while IFS='|' read -r key _ path _; do
    mkdir -p "$SHADER_DIR/$(dirname "$path")" && : > "$SHADER_DIR/$path"
  done < <(shader_table)
}
demo_video_setup_lcd() { demo_shader; screen_video_setup; }
demo_screen_filter() { demo_shader; screen_shader; }
demo_screen_filter_download() { conf_set monitor lcd; SHADER_LIB=$FAKE/none.so; screen_shader; }

case ${1:-} in
  mode480) demo_mode480 ;;
  colour) demo_colour ;;
  progress) demo_progress ;;
  failed) demo_failed ;;
  results) demo_results ;;
  testing) demo_testing ;;
  confirm) demo_confirm ;;
  main) demo_main ;;
  services) demo_services ;;
  *) "$@" ;;
esac
