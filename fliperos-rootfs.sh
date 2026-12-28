#!/usr/bin/env bash
# Instala os arquivos do FliperOS num rootfs: o fliperos-setup, a sessao de
# boot, o LXDE, a paleta do console e a configuracao de video de partida.
# Usado pelo fliperos-mkiso.sh e pelas ferramentas de auditoria em tools/.
#
#   fliperos-rootfs.sh RAIZ
#
# O que depende do monitor (modo de boot, Switchres, Xorg) NAO sai daqui:
# e decidido na midia pelo teste de saidas e gravado pelo fliperos-setup.
set -euo pipefail
src=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=${1:?Uso: fliperos-rootfs.sh RAIZ}
[[ -d "$root/etc" ]] || { echo "Invalid rootfs: $root" >&2; exit 2; }
home="$root/home/fliperos"

# ── fliperos-setup (o gasetup do FliperOS) ────────────────────────
rm -rf "$root/usr/local/lib/fliperos-setup"
mkdir -p "$root/usr/local/lib"
cp -r "$src/fliperos-setup" "$root/usr/local/lib/fliperos-setup"
find "$root/usr/local/lib/fliperos-setup" -type d -exec chmod 755 {} +
find "$root/usr/local/lib/fliperos-setup" -type f -exec chmod 644 {} +
chmod 755 "$root/usr/local/lib/fliperos-setup/fliperos-setup"
# A interface grafica do Setup (lib/ui.sh a abre no menu do gabinete).
chmod 755 "$root/usr/local/lib/fliperos-setup/gui/fliperos-gui"
mkdir -p "$root/usr/local/bin" "$root/usr/local/sbin"
ln -sfn /usr/local/lib/fliperos-setup/fliperos-setup "$root/usr/local/bin/fliperos-setup"
install -Dm644 "$src/config/fliperos-setup.desktop" "$root/usr/share/applications/fliperos-setup.desktop"
# O changelog, para a tela What's new do Setup (lib/whatsnew.sh). Uma arvore
# sem ele deixa o que ja estava.
[[ ! -f $src/CHANGELOG.md ]] || install -Dm644 "$src/CHANGELOG.md" "$root/usr/local/share/fliperos/CHANGELOG.md"
# E as notas de cada update (updates/notes), que a mesma tela mostra debaixo
# do titulo dele.
if [[ -d $src/updates/notes ]]; then
  mkdir -p "$root/usr/local/share/fliperos/update-notes"
  cp "$src"/updates/notes/*.md "$root/usr/local/share/fliperos/update-notes/" 2> /dev/null || true
fi

# Diagnostico do modo ativo (alimenta o "Testing Results") e EDIDs por preset.
install -Dm755 "$src/fliperos-video-check.py" "$root/usr/local/bin/fliperos-video-check"
install -Dm755 "$src/config/fliperos-rebuild-edids" "$root/usr/local/sbin/fliperos-rebuild-edids"
# O tunel WireGuard da party online do Matchmaker (gui/fetunnel.py o chama pelo
# sudo sem senha, abaixo): so a interface wg-fliperos, com tudo conferido.
install -Dm755 "$src/config/fliperos-online-tunnel" "$root/usr/local/sbin/fliperos-online-tunnel"
# O EDID com os dois modos do console em pe (lib/video.sh vertical_edid).
install -Dm755 "$src/config/fliperos-edid-modes" "$root/opt/fliperos/bin/fliperos-edid-modes"
install -Dm755 "$src/config/fliperos-edid-hook" "$root/etc/initramfs-tools/hooks/fliperos-edid"
# A VGA de uma ponte DisplayPort (APUs Kaveri, Trinity, Richland) ligada
# depois da deteccao, no lugar do "e" da linha do kernel (lib/video.sh,
# video_force_after_detect).
install -Dm755 "$src/config/fliperos-video-force" "$root/opt/fliperos/bin/fliperos-video-force"
install -Dm644 "$src/config/99-fliperos-video.rules" "$root/etc/udev/rules.d/99-fliperos-video.rules"

# ── Estado e sessao de boot ───────────────────────────────────────
mkdir -p "$root/etc/fliperos" "$root/etc/fliperos/mame" "$root/etc/fliperos/retroarch"
install -Dm644 "$src/config/fliperos-sessions.conf" "$root/etc/fliperos/sessions.conf"
# O frontend do FliperOS abre ao ligar (Setup > Frontend troca).
[[ -f "$root/etc/fliperos/session" ]] || printf 'fliperos\n' > "$root/etc/fliperos/session"
chmod 755 "$root/usr/local/lib/fliperos-setup/gui/fliperos-frontend" "$root/usr/local/lib/fliperos-setup/gui/fliperos-scrape" \
  "$root/usr/local/lib/fliperos-setup/gui/fliperos-matchmaker" "$root/usr/local/lib/fliperos-setup/gui/fliperos-ui" \
  "$root/usr/local/lib/fliperos-setup/gui/fliperos-ui-shell"
# O Python da interface (o frontend, o Matchmaker, o Setup) ja compilado: o
# __pycache__ e do root, e o frontend, que roda como a pessoa, nao grava la e
# recompilava os modulos a cada abertura. Os dois scripts sem .py tambem (o
# Matchmaker e lido como modulo pelo frontend). Com o python3 do sistema
# instalado: o do gabinete no update (/), o da imagem no build da ISO (chroot).
pyc='import compileall, py_compile, sys
g = sys.argv[1]
compileall.compile_dir(g, quiet=1)
for n in ("fliperos-frontend", "fliperos-matchmaker"):
    py_compile.compile(g + "/" + n)'
if [[ $root == / ]]; then
  python3 -c "$pyc" /usr/local/lib/fliperos-setup/gui > /dev/null || echo "warning: the interface was not compiled"
elif [[ ${FLIPEROS_ROOTFS_CHROOT:-} == 1 ]]; then
  chroot "$root" python3 -c "$pyc" /usr/local/lib/fliperos-setup/gui > /dev/null ||
    echo "warning: the interface was not compiled"
fi
for name in fliperos-session fliperos-bootgame fliperos-kms-run fliperos-x11-run fliperos-x11-client fliperos-lxde fliperos-launch \
  fliperos-tty1 fliperos-ini-set fliperos-resolution fliperos-logout fliperos-escquit fliperos-powerkey fliperos-desktop-deflicker fliperos-osd-x11 \
  fliperos-panning fliperos-automount fliperos-multiscreen fliperos-dlopen-links fliperos-browser fliperos-magnet fliperos-cheevos fliperos-cloud fliperos-openbor-meta fliperos-gpufit fliperos-wine-renderer; do
  install -Dm755 "$src/config/$name" "$root/opt/fliperos/bin/$name"
done
# Pastas do acervo em ~/roms (uma por emulador e por core do RetroArch) e os
# temas do splash em ~/splashscreen.
install -Dm755 "$src/config/fliperos-roms" "$root/opt/fliperos/bin/fliperos-roms"
# Console calado depois do boot tambem: o 10-console-messages.conf do Ubuntu
# volta o nivel do console para 4 (kernel.printk = 4 4 1 7) no meio do boot,
# por cima do loglevel=3 da linha do kernel, e um erro do kernel depois que o
# Plymouth sai aparecia na tela (no gabinete, "hdaudio hdaudioC0D3: Unable
# to configure", o codec HDMI da Intel sem uso). 3: so os criticos.
mkdir -p "$root/etc/sysctl.d"
printf 'kernel.printk = 3 4 1 3\n' > "$root/etc/sysctl.d/99-fliperos-console.conf"
# Samba: \\fliperos\FliperOS (/opt/fliperos) e \\fliperos\roms.
install -Dm644 "$src/config/smb.conf" "$root/etc/samba/smb.conf"
# Sons do menu do Setup (Audio Setup > Menu sounds): os WAV da pessoa, que
# ela grava pela rede (\\fliperos\FliperOS\sounds\menu).
install -d -m 775 "$root/opt/fliperos/sounds/menu"
[[ -f "$root/opt/fliperos/sounds/menu/_info.txt" ]] || cat > "$root/opt/fliperos/sounds/menu/_info.txt" << 'EOF'
Menu sounds of the FliperOS Setup (WAV):
  move.wav    when the cursor moves
  select.wav  on Enter
They play once they are here; Setup > Audio Setup > Menu sounds turns them
on and off. FliperOS doesn't come with game sounds: use your own.
EOF
chown -R 1000:1000 "$root/opt/fliperos/sounds" 2> /dev/null || true
# fliperos-menu: do shell de volta ao menu (o laco do fliperos-tty1).
install -Dm755 "$src/config/fliperos-menu" "$root/usr/local/bin/fliperos-menu"
# Controle como teclado nos menus do setup (o servico so age com o menu na
# tela; ver config/fliperos-padkeys).
install -Dm755 "$src/config/fliperos-padkeys" "$root/opt/fliperos/bin/fliperos-padkeys"
install -Dm644 "$src/config/fliperos-padkeys.service" "$root/etc/systemd/system/fliperos-padkeys.service"
# O controle como mouse e o teclado na tela no desktop (config/fliperos-lxde o abre).
install -Dm755 "$src/config/fliperos-deskpad" "$root/opt/fliperos/bin/fliperos-deskpad"
mkdir -p "$root/etc/systemd/system/multi-user.target.wants"
ln -sfn /etc/systemd/system/fliperos-padkeys.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-padkeys.service"
# O Start e o Select da pistola de luz como as teclas do jogador dela nos
# jogos (config/fliperos-gunkeys).
install -Dm755 "$src/config/fliperos-gunkeys" "$root/opt/fliperos/bin/fliperos-gunkeys"
install -Dm644 "$src/config/fliperos-gunkeys.service" "$root/etc/systemd/system/fliperos-gunkeys.service"
ln -sfn /etc/systemd/system/fliperos-gunkeys.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-gunkeys.service"
# As miras transparentes (cross1-8.png): com uma pistola ligada, os MAME nao
# desenham a mira por cima do jogo (config/fliperos-lightgun, fliperos-groovymame).
for n in 1 2 3 4 5 6 7 8; do
  install -Dm644 "$src/config/crosshair-blank.png" "$root/usr/local/share/fliperos/crosshair/cross$n.png"
done
# A OSD: volume, filtro, geometria e cores por cima do jogo (config/fliperos-osd).
install -Dm755 "$src/config/fliperos-osd" "$root/opt/fliperos/bin/fliperos-osd"
install -Dm644 "$src/config/fliperos-osd.service" "$root/etc/systemd/system/fliperos-osd.service"
ln -sfn /etc/systemd/system/fliperos-osd.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-osd.service"
# O openbox do fliperos-x11-run (encaixa a janela na tela a cada troca de
# modo; config/fliperos-x11-client).
install -Dm644 "$src/config/openbox-x11-run.xml" "$root/etc/fliperos/openbox-x11-run.xml"
install -Dm644 "$src/config/openbox-black-themerc" "$root/usr/share/themes/FliperOS-Black/openbox-3/themerc"
# O picom do autostart do pacote fica de fora do desktop: o fliperos-lxde
# poe /etc/fliperos/xdg antes no XDG_CONFIG_DIRS, e o do filtro de flicker
# (fliperos-desktop-deflicker) e o unico compositor.
install -Dm644 "$src/config/picom-autostart-hidden.desktop" "$root/etc/fliperos/xdg/autostart/picom.desktop"
# O FPS dos emuladores em Vulkan para o painel web: a camada implicita
# (config/fliperos-vkfps.c, compilada com o filtro de flicker; tambem o filtro), que so entra
# com FLIPEROS_VK_FPS=1 (o fliperos-kms-run e o fliperos-x11-client).
install -Dm644 "$src/config/fliperos-vkfps.json" "$root/usr/share/vulkan/implicit_layer.d/fliperos-vkfps.json"
# Modo de video de cada emulador do fliperos-x11-run (640x240 nos de 480i
# num monitor de 15 kHz). O usuario pode editar: a imagem nao sobrescreve.
[[ -f "$root/etc/fliperos/emulator-modes.conf" ]] \
  || install -Dm644 "$src/config/fliperos-emulator-modes.conf" "$root/etc/fliperos/emulator-modes.conf"
# Tabelas de versoes anteriores: Model 2 e 3 em 496x384 no 15 kHz, que so
# existe entrelacado. So muda a linha que ainda e a de fabrica.
sed -i -E 's/^(supermodel|fliperos-model2|fliperos-model3)( +)496x384@57\.524  496x384@57\.524$/\1\2640x240@57.524  496x384@57.524/' \
  "$root/etc/fliperos/emulator-modes.conf"
# O SNES9x do Fightcade era 320x240 no 15 kHz; agora o do console. A sala
# era 640x480; agora 512x448 (o texto maior).
sed -i -E -e 's/^fightcade-snes9x    320x240@60      640x480@60$/fightcade-snes9x    256x224@60.0988 640x480@60/' \
  -e 's/^fightcade           640x480@60      640x480@60$/fightcade           512x448@60      640x480@60/' \
  "$root/etc/fliperos/emulator-modes.conf"
# O Odin (Sega Hikaru, Gaelco 3D) abria em 320x240 no 15 kHz, mas a janela dele
# tem minimo de 640x480: so aparecia o canto de cima, a esquerda, da imagem (um
# quarto). Agora 640x480 (entrelacado no tubo). So muda a linha de fabrica.
sed -i -E 's/^(fliperos-odin|odin)( +)320x240@60      640x480@60$/\1\2640x480@60      640x480@60/' \
  "$root/etc/fliperos/emulator-modes.conf"
# O Amiga (Copperline, Amiberry) era 640x288@50 e 640x576@50: agora os 49,92 Hz dele
# no tubo e 768x576 (4:3 de pixel quadrado) a 31 kHz. So muda a linha de fabrica.
sed -i -E 's/^(fliperos-copperline|copperline|fliperos-amiberry|amiberry)( +)640x288@50      640x576@50$/\1\2640x288@49.920410 768x576@50/' \
  "$root/etc/fliperos/emulator-modes.conf"
# O Neo Geo Launcher no tubo era 320x224@60 nos jogos e 640x480 (entrelacado) na
# biblioteca, onde um jogo aberto nela tambem ficava: agora os dois no modo da placa
# MVS, 320x224 a 59,1856 Hz. So muda a linha de fabrica.
sed -i -E -e 's/^fliperos-neogeo-launcher 320x224@60 640x480@60$/fliperos-neogeo-launcher 320x224@59.1856 640x480@60/' \
  -e 's/^neogeo-launcher     320x224@60      640x480@60$/neogeo-launcher     320x224@59.1856 640x480@60/' \
  -e 's/^fliperos-neogeo-launcher:library 640x480@60 640x480@60$/fliperos-neogeo-launcher:library 320x224@59.1856 640x480@60/' \
  -e 's/^neogeo-launcher:library 640x480@60  640x480@60$/neogeo-launcher:library 320x224@59.1856 640x480@60/' \
  "$root/etc/fliperos/emulator-modes.conf"
# Uma tabela de antes de um programa (o Fightcade, o SM2-Emu, o DuckStation)
# ganha a linha dele, a do config/: sem ela o fliperos-x11-run o abriria em
# 320x240. A linha que ja existe, mudada pela pessoa ou nao, fica.
while IFS= read -r line; do
  grep -q "^${line%%[[:space:]]*}[[:space:]]" "$root/etc/fliperos/emulator-modes.conf" ||
    printf '%s\n' "$line" >> "$root/etc/fliperos/emulator-modes.conf"
done < <(grep -E '^[^#[:space:]]+[[:space:]]' "$src/config/fliperos-emulator-modes.conf")
# Model 2 e Model 3 no Keisho (pacote fliperos-keisho): o mesmo lancador com
# dois nomes, no PATH, para os frontends tambem chamarem.
install -Dm755 "$src/config/fliperos-model2" "$root/usr/local/bin/fliperos-model2"
install -Dm755 "$src/config/fliperos-model2" "$root/usr/local/bin/fliperos-model3"
# Odin (Sega Hikaru e Gaelco 3D, pacote opcional fliperos-odin): o comando vem
# com o sistema, o programa so quando a pessoa o instala.
install -Dm755 "$src/config/fliperos-odin" "$root/usr/local/bin/fliperos-odin"
# Sega Chihiro (o xemu do Tovarichtch, pacote opcional fliperos-xemu-chihiro): o
# comando vem com o sistema, o programa so quando a pessoa o instala.
install -Dm755 "$src/config/fliperos-chihiro" "$root/usr/local/bin/fliperos-chihiro"
# O preparo do disco (o .7z do TOSEC, .cue, .gdi, .chd viram a imagem de netboot que o xemu abre na
# primeira abertura) e o que ele usa: o chihiro-netboot do Tovarichtch (MIT) e a tabela dos sets
# da Chihiro do MAME. A chave de cada jogo vem do romset do MAME (fliperos-downloader fetch-sets).
install -Dm755 "$src/config/fliperos-chihiro-prepare" "$root/opt/fliperos/bin/fliperos-chihiro-prepare"
# Os controles dos jogos: as teclas de cada funcao no xemu.toml e o .key do painel
# (config/fliperos-chihiro-input), que o fliperos-buttons gamekeys aperta.
install -Dm755 "$src/config/fliperos-chihiro-input" "$root/opt/fliperos/bin/fliperos-chihiro-input"
# Neo Geo Launcher (pacote opcional fliperos-neogeo-launcher, o AppImage oficial): o
# comando vem com o sistema, o programa so quando a pessoa o instala. Em
# /opt/fliperos/bin tambem: a linha do frontend (fetch:fliperos-neogeo-launcher) o
# procura la para instalar.
install -Dm755 "$src/config/fliperos-neogeo-launcher" "$root/usr/local/bin/fliperos-neogeo-launcher"
ln -sfn /usr/local/bin/fliperos-neogeo-launcher "$root/opt/fliperos/bin/fliperos-neogeo-launcher"
# CPS-2 Recomp (pacote opcional fliperos-cps2recomp, o release oficial): como o Neo
# Geo Launcher, o comando vem com o sistema e o programa so com o pacote.
install -Dm755 "$src/config/fliperos-cps2recomp" "$root/usr/local/bin/fliperos-cps2recomp"
ln -sfn /usr/local/bin/fliperos-cps2recomp "$root/opt/fliperos/bin/fliperos-cps2recomp"
# Copperline (pacote opcional fliperos-copperline, o AppImage oficial): como o Neo Geo
# Launcher, o comando vem com o sistema e o programa so com o pacote. O AmigaVision
# (um jogo da lista dele ou do Amiberry) roda nele ou no Amiberry: o comando dele vem com o
# sistema, e a pagina onde a pessoa acha o torrent dele.
install -Dm755 "$src/config/fliperos-copperline" "$root/usr/local/bin/fliperos-copperline"
ln -sfn /usr/local/bin/fliperos-copperline "$root/opt/fliperos/bin/fliperos-copperline"
# Amiberry (pacote opcional fliperos-amiberry, o AppImage oficial): como o Copperline, o
# comando vem com o sistema e o programa so com o pacote; o AmigaVision roda num dos dois.
install -Dm755 "$src/config/fliperos-amiberry" "$root/usr/local/bin/fliperos-amiberry"
ln -sfn /usr/local/bin/fliperos-amiberry "$root/opt/fliperos/bin/fliperos-amiberry"
# PPSSPP (PSP, pacote opcional fliperos-ppsspp, o AppImage oficial): como o Amiberry, o
# comando vem com o sistema e o programa so com o pacote.
install -Dm755 "$src/config/fliperos-ppsspp" "$root/usr/local/bin/fliperos-ppsspp"
ln -sfn /usr/local/bin/fliperos-ppsspp "$root/opt/fliperos/bin/fliperos-ppsspp"
# Os dois supoem pixel quadrado: no tubo, rodam numa tela 4:3 virtual (o 4:3 so nas
# linhas que o vidro mostra).
install -Dm755 "$src/config/fliperos-crt43" "$root/usr/local/bin/fliperos-crt43"
ln -sfn /usr/local/bin/fliperos-crt43 "$root/opt/fliperos/bin/fliperos-crt43"
install -Dm755 "$src/config/fliperos-amigavision" "$root/usr/local/bin/fliperos-amigavision"
ln -sfn /usr/local/bin/fliperos-amigavision "$root/opt/fliperos/bin/fliperos-amigavision"
install -Dm644 "$src/config/fliperos-amigavision-link" "$root/usr/local/share/fliperos/amigavision-link"
rm -rf "$root/usr/local/share/fliperos/chihiro"
install -d "$root/usr/local/share/fliperos/chihiro"
install -m644 "$src"/config/chihiro/* "$root/usr/local/share/fliperos/chihiro/"
# A lista dos jogos do menu do desktop e a mudanca das pastas do SM2-Emu.
install -Dm755 "$src/config/fliperos-sm2emu" "$root/usr/local/bin/fliperos-sm2emu"
# Os patches que o SM2-Emu aplicava no fonte compilado no gabinete: agora vem
# no pacote (packaging/patches/keisho).
rm -rf "$root/usr/local/share/fliperos/sm2-emu-patches"
# O firmware do leitor de cartuchos (Setup > System > Cartridge reader,
# lib/oscr.sh): o OSCR com o patch do FliperOS (patches/oscr), feito pelo
# tools/oscr-firmware.sh. Vem no config/ para os updates o levarem.
rm -rf "$root/usr/local/share/fliperos/oscr"
install -d "$root/usr/local/share/fliperos/oscr"
install -m644 "$src"/config/oscr/*.hex "$src/config/oscr/README.md" "$root/usr/local/share/fliperos/oscr/"
# Fightcade 2 (Setup > Frontend): o que o baixa do site dele e o abre, e o
# openbox dele (Alt+Tab entre a sala de jogos e o emulador). O programa em si
# nao vem na imagem (codigo fechado).
install -Dm755 "$src/config/fliperos-fightcade" "$root/opt/fliperos/bin/fliperos-fightcade"
# O FBNeo das partidas online (o pacote fliperos-fbneo-ggpo): o lancador da party.
install -Dm755 "$src/config/fliperos-fbneo-ggpo" "$root/opt/fliperos/bin/fliperos-fbneo-ggpo"
install -Dm644 "$src/config/openbox-fightcade.xml" "$root/etc/fliperos/openbox-fightcade.xml"
# EmulationStation-DE e Pegasus (Setup > Frontend): nao vem na imagem. O
# Setup os compila no gabinete na primeira escolha, com a receita e os patches
# abaixo (a mesma receita da CI). O programa tem o nome do pacote: e o nome que
# escolhe a receita.
install -Dm755 "$src/config/fliperos-frontend-build" "$root/opt/fliperos/bin/fliperos-emulationstation"
install -Dm755 "$src/config/fliperos-frontend-build" "$root/opt/fliperos/bin/fliperos-pegasus"
install -Dm755 "$src/packaging/build-deb.sh" "$root/usr/local/share/fliperos/packaging/build-deb.sh"
# Os emuladores em pacote (RetroArch, Dolphin, Flycast, GroovyMAME,
# Keisho, OpenBOR, PCSX2): a receita e os patches tambem vem para o Setup >
# Emulators & Games compilar (ou baixar, o GroovyMAME) o mais novo do projeto
# com eles (config/fliperos-emulators edge).
for recipe in fliperos-emulationstation fliperos-pegasus fliperos-retroarch fliperos-dolphin fliperos-flycast \
  fliperos-groovymame fliperos-keisho fliperos-openbor fliperos-pcsx2; do
  install -Dm644 "$src/packaging/packages/$recipe.sh" "$root/usr/local/share/fliperos/packaging/packages/$recipe.sh"
done
rm -rf "$root/usr/local/share/fliperos/packaging/patches"
for patch in "$src"/packaging/patches/{emulationstation,retroarch,dolphin,flycast,keisho}/*.patch; do
  install -Dm644 "$patch" "$root/usr/local/share/fliperos/packaging/patches/$(basename "$(dirname "$patch")")/${patch##*/}"
done
# Arcadeflow, o tema padrao do Attract-Mode Plus (Setup > Frontend): o que o
# baixa do GitHub dele. O tema em si nao vem na imagem (sem licenca).
install -Dm755 "$src/config/fliperos-arcadeflow" "$root/opt/fliperos/bin/fliperos-arcadeflow"
# O logotipo do FliperOS na abertura dele (o "Custom splash logo" do tema).
install -Dm644 "$src/config/arcadeflow-splash.png" "$root/usr/local/share/fliperos/arcadeflow-splash.png"
# A arte das telas com nome proprio no menu dele (MAME 2010: a do MAME do tema
# com "2010" por cima), feita na maquina a partir da arte do tema.
install -Dm755 "$src/config/fliperos-arcadeflow-art" "$root/opt/fliperos/bin/fliperos-arcadeflow-art"
# As saidas dos jogos (porta 8000, o protocolo do MAMEHooker) para placas e
# LEDs: o helper que os lancadores chamam e a chave do PPA do LEDSpicer. O
# Hook Of The Reaper e o LEDSpicer em si vem pelo Setup > Games > Extras.
install -Dm755 "$src/config/fliperos-outputs" "$root/opt/fliperos/bin/fliperos-outputs"
install -Dm644 "$src/config/ledspicer-ppa.asc" "$root/usr/local/share/fliperos/ledspicer-ppa.asc"
# Wine, Steam, Heroic e o Pixelcade nao vem na imagem: o Setup > Games > Extras os
# instala. O Wine Staging vem do repositorio da WineHQ, com a chave dela
# (fixada). Com qualquer Wine, o Extras compila a camada do filtro de flicker
# e da OSD em 32 bits (a dos jogos do Wine): o fonte e o script vao junto.
install -Dm755 "$src/config/fliperos-extras" "$root/opt/fliperos/bin/fliperos-extras"
install -Dm644 "$src/config/winehq-archive.asc" "$root/usr/local/share/fliperos/winehq-archive.asc"
install -Dm644 "$src/config/fliperos-deflicker.c" "$root/usr/local/lib/fliperos/src/fliperos-deflicker.c"
install -Dm644 "$src/config/fliperos-vkfps.c" "$root/usr/local/lib/fliperos/src/fliperos-vkfps.c"
install -Dm755 "$src/config/fliperos-deflicker-build" "$root/usr/local/lib/fliperos/src/fliperos-deflicker-build"
# E a camada do Vulkan de 32 bits (os jogos do Wine em DXVK): o manifesto dela,
# com library_arch 32, so o carregador de 32 bits pega; sem a biblioteca
# (sem Wine), nenhum carregador a abre.
install -Dm644 "$src/config/fliperos-vkfps-i386.json" "$root/usr/share/vulkan/implicit_layer.d/fliperos-vkfps-i386.json"
# Os jogos guardados em squashfs (Setup > Games > Custom games > Pack a game
# folder): o ajudante root, que as monta no boot pelo servico.
install -Dm755 "$src/config/fliperos-squashgames" "$root/opt/fliperos/bin/fliperos-squashgames"
# Os pacotes de jogo custom (JOGO.fliperos-customgame.zip: conferir, instalar,
# fazer) e o executor que os NOME.sh dos jogos custom chamam.
install -Dm755 "$src/config/fliperos-customgame" "$root/opt/fliperos/bin/fliperos-customgame"
# O sandbox (bwrap) onde os jogos custom e o PortProton rodam: um pacote vem de
# qualquer pessoa, e o jogador tem sudo (docs/wiki/Custom-games.md "Security").
install -Dm755 "$src/config/fliperos-sandbox" "$root/opt/fliperos/bin/fliperos-sandbox"
install -Dm755 "$src/config/fliperos-verify" "$root/opt/fliperos/bin/fliperos-verify"
# Os temas das telas em HTML (docs/wiki/Themes.md): o instalador e o vigia de
# ~/themes (um NOME.fliperos-theme.zip largado ali se instala sozinho).
install -Dm755 "$src/config/fliperos-theme" "$root/opt/fliperos/bin/fliperos-theme"
# O motor do frontend (o ui_engine ou o padrao: HTML, o classico ate 2 GB de memoria).
install -Dm755 "$src/config/fliperos-ui-engine" "$root/opt/fliperos/bin/fliperos-ui-engine"
install -Dm644 "$src/config/fliperos-themes.path" "$root/etc/systemd/system/fliperos-themes.path"
install -Dm644 "$src/config/fliperos-themes.service" "$root/etc/systemd/system/fliperos-themes.service"
mkdir -p "$root/etc/systemd/system/multi-user.target.wants"
ln -sfn /etc/systemd/system/fliperos-themes.path "$root/etc/systemd/system/multi-user.target.wants/fliperos-themes.path"
# O PortProton dos jogos do Windows: o instalador (so roda quando o primeiro
# jogo do Windows aparece) e o curl dele, que vai por https.
install -Dm755 "$src/config/fliperos-portproton" "$root/opt/fliperos/bin/fliperos-portproton"
install -Dm755 "$src/config/fliperos-portproton-curl" "$root/opt/fliperos/bin/fliperos-portproton-curl"
install -Dm644 "$src/config/fliperos-squashgames.service" "$root/etc/systemd/system/fliperos-squashgames.service"
ln -sfn /etc/systemd/system/fliperos-squashgames.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-squashgames.service"
# Setup > Games > Emulators & Games: o estado de cada emulador e a instalacao dos que
# nao vem na imagem; o KOF Final Attack no Ikemen GO (config/fliperos-kof).
install -Dm755 "$src/config/fliperos-emulators" "$root/opt/fliperos/bin/fliperos-emulators"
install -Dm755 "$src/config/fliperos-kof" "$root/usr/local/bin/fliperos-kof"
# O DuckStation (PlayStation) tambem e de la: a licenca dele nao deixa
# redistribuir, e o config/fliperos-duckstation baixa o AppImage oficial.
install -Dm755 "$src/config/fliperos-duckstation" "$root/opt/fliperos/bin/fliperos-duckstation"
# O core do RetroArch que falta para um jogo de ~/roms/retroarch/<core>, baixado
# antes de o jogo abrir (o frontend do FliperOS e o fliperos-kms-run).
install -Dm755 "$src/config/fliperos-core" "$root/opt/fliperos/bin/fliperos-core"
# Pixelcade (marquee de LED/LCD): o pixelweb e a arte sao baixados pelo
# Setup > Games > Extras para ~/pixelcade (codigo fechado). Daqui vem o que liga os
# frontends e os lancadores a ele, o servico (so sobe com o pixelweb
# baixado) e a regra da udev que o abre quando o marquee e conectado.
install -Dm755 "$src/config/fliperos-marquee" "$root/opt/fliperos/bin/fliperos-marquee"
# O nome de antes: os scripts do ES-DE e o plugin do Attract-Mode Plus ja
# instalados (e os gabinetes num update antigo) ainda chamam fliperos-pixelcade.
ln -sfn fliperos-marquee "$root/opt/fliperos/bin/fliperos-pixelcade"
install -Dm644 "$src/config/attractplus-plugins/Pixelcade/plugin.nut" \
  "$root/usr/local/share/fliperos/attractplus-plugins/Pixelcade/plugin.nut"
install -Dm644 "$src/config/fliperos-pixelcade.service" "$root/etc/systemd/system/fliperos-pixelcade.service"
install -Dm644 "$src/config/99-fliperos-pixelcade.rules" "$root/etc/udev/rules.d/99-fliperos-pixelcade.rules"
mkdir -p "$root/etc/systemd/system/multi-user.target.wants"
ln -sfn /etc/systemd/system/fliperos-pixelcade.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-pixelcade.service"
# O logo do FliperOS que o marquee (e o ZeDMD) mostra ao ligar, o servico do
# Pixelcade LCD ligado pela USB (aberto pela udev) e o do DOFLinx, os efeitos
# durante o jogo (so sobe com o Setup > Games > Extras > DOFLinx instalado).
install -Dm644 "$src/config/pixelcade-fliperos.png" "$root/usr/local/share/fliperos/pixelcade/fliperos.png"
install -Dm644 "$src/config/fliperos-pixelcade-lcd@.service" \
  "$root/etc/systemd/system/fliperos-pixelcade-lcd@.service"
install -Dm644 "$src/config/fliperos-doflinx.service" "$root/etc/systemd/system/fliperos-doflinx.service"
ln -sfn /etc/systemd/system/fliperos-doflinx.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-doflinx.service"
# ZeDMD (DMD de LED open source): os mesmos eventos, desenhados pelo
# fliperos-dmd. O dmdserver (libdmdutil) e o Pillow vem pelo Setup > Games > Extras.
install -Dm755 "$src/config/fliperos-dmd" "$root/opt/fliperos/bin/fliperos-dmd"
# As cenas do Matchmaker no ZeDMD (fliperos-dmd mm), carregadas pelo fliperos-dmd.
install -Dm755 "$src/config/fliperos-dmd-mm" "$root/opt/fliperos/bin/fliperos-dmd-mm"
# O ArcadeDMD (placar, vidas e creditos ao vivo no ZeDMD e no Pixelcade): a
# licenca dele nao deixa redistribuir, entao so a ponte vem daqui; o servico
# baixa o release oficial para ~/arcadedmd e o atualiza sozinho.
install -Dm755 "$src/config/fliperos-arcadedmd" "$root/opt/fliperos/bin/fliperos-arcadedmd"
install -Dm644 "$src/config/fliperos-arcadedmd.service" "$root/etc/systemd/system/fliperos-arcadedmd.service"
ln -sfn /etc/systemd/system/fliperos-arcadedmd.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-arcadedmd.service"
# O logotipo escrito de cada sistema no marquee, da fonte do tema Arcadeflow
# (que o Setup baixa: nada dele vem na imagem).
install -Dm755 "$src/config/fliperos-syslogo" "$root/opt/fliperos/bin/fliperos-syslogo"
# A fonte e a tabela dos logotipos do Arcadeflow (com a autorizacao do autor
# do tema): o logotipo dos sistemas sem o tema instalado.
install -Dm644 "$src/config/syslogo/font_Roboto-Allcaps-EXT4X.ttf" "$root/usr/local/share/fliperos/syslogo/font_Roboto-Allcaps-EXT4X.ttf"
install -Dm644 "$src/config/syslogo/data_systems.txt" "$root/usr/local/share/fliperos/syslogo/data_systems.txt"
# Os logotipos dos sistemas que a fonte nao tem (a Sega Chihiro): um PNG por sistema, branco em
# fundo transparente (config/syslogo/extra, lidos pelo fliperos-syslogo e pelo frontend).
for logo in "$src"/config/syslogo/extra/*.png; do
  install -Dm644 "$logo" "$root/usr/local/share/fliperos/syslogo/extra/${logo##*/}"
done
# A abertura do ZeDMD: a animacao vetorial 3D do logo (tools/zedmd-vector-anim.py).
install -Dm644 "$src/config/zedmd-fliperos.gif" "$root/usr/local/share/fliperos/pixelcade/zedmd-fliperos.gif"
install -Dm644 "$src/config/fliperos-zedmd.service" "$root/etc/systemd/system/fliperos-zedmd.service"
install -Dm644 "$src/config/99-fliperos-zedmd.rules" "$root/etc/udev/rules.d/99-fliperos-zedmd.rules"
ln -sfn /etc/systemd/system/fliperos-zedmd.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-zedmd.service"
# O ZeDMD emulado (config/zedmd-emu): o marquee sem a placa, aberto pelo painel
# web (Setup > Marquee > ZeDMD emulator) e visto em fliperos.local/zedmd. O
# shim.c ele compila na primeira vez (o gcc ja vem na imagem).
for f in zedmd-emu.py shim.c viewer.html; do
  install -Dm644 "$src/config/zedmd-emu/$f" "$root/usr/local/lib/fliperos/zedmd-emu/$f"
done
install -Dm644 "$src/config/fliperos-zedmd-emu.service" "$root/etc/systemd/system/fliperos-zedmd-emu.service"
# O placar de uma partida versus no LED do gabinete: o programa que o le e
# conta as vitorias, a tabela de enderecos por jogo, o plugin do GroovyMAME
# que publica o placar como saidas e o Network Command Interface do RetroArch
# (junto so num jogo da tabela).
install -Dm755 "$src/config/fliperos-versus" "$root/opt/fliperos/bin/fliperos-versus"
install -Dm644 "$src/config/versus-games.conf" "$root/etc/fliperos/versus-games.conf"
install -Dm644 "$src/config/retroarch-versus.cfg" "$root/etc/fliperos/retroarch/versus.cfg"
for file in plugin.json init.lua; do
  install -Dm644 "$src/config/mame-plugins/fliperos-versus/$file" \
    "$root/usr/local/share/fliperos/mame-plugins/fliperos-versus/$file"
done
# groovymame: o atalho (config/fliperos-groovymame) na frente do binario do
# release, em /usr/local/libexec. Num sistema de antes, o binario compilado
# estava no lugar do atalho: muda de pasta.
gm="$root/usr/local/bin/groovymame"
if [[ -f $gm ]] && [[ $(head -c 4 "$gm" | od -An -c | tr -d ' ') == '177ELF' ]]; then
  mkdir -p "$root/usr/local/libexec"
  mv -f "$gm" "$root/usr/local/libexec/groovymame"
fi
install -Dm755 "$src/config/fliperos-groovymame" "$gm"
# Sem o "Initializing..." ao abrir o jogo: o texto vira vazio no binario do
# release (config/fliperos-groovymame-quiet; o build da imagem faz o mesmo
# ao instalar o GroovyMAME).
install -Dm755 "$src/config/fliperos-groovymame-quiet" "$root/opt/fliperos/bin/fliperos-groovymame-quiet"
[[ -f $root/usr/local/libexec/groovymame ]] &&
  python3 "$src/config/fliperos-groovymame-quiet" "$root/usr/local/libexec/groovymame" > /dev/null
# hbgroovymame: o mesmo atalho com outro nome (o nome decide, o HBMAME com o
# Switchres do pacote opcional fliperos-hbgroovymame): o comando vem com o
# sistema, o binario so quando a pessoa o instala. Num update, o "Initializing..."
# sai do binario novo, se ja esta aqui.
install -Dm755 "$src/config/fliperos-groovymame" "$root/usr/local/bin/hbgroovymame"
[[ -f $root/usr/local/libexec/hbgroovymame ]] &&
  python3 "$src/config/fliperos-groovymame-quiet" "$root/usr/local/libexec/hbgroovymame" > /dev/null
# Jogos de 2 ou 3 telas com mais de um monitor: o numscreens de cada um, do
# XML do GroovyMAME (Setup > Video Setup > Multiple Monitors).
install -Dm755 "$src/config/fliperos-mame-screens" "$root/opt/fliperos/bin/fliperos-mame-screens"
# A opcao GroovyMAME 4:3 saiu do Video Setup: o gerador, os .ini por jogo e
# a chave de uma instalacao anterior vao embora.
rm -rf "$root/opt/fliperos/bin/fliperos-mame-aspect" "$root/etc/fliperos/mame/aspect"
[[ -f "$root/etc/fliperos/fliperos.conf" ]] && sed -i '/^mame_crt_aspect=/d' "$root/etc/fliperos/fliperos.conf"
# O mame.ini completo, como o GroovyArcade (o -createconfig do GroovyMAME com
# as opcoes do config/mame.ini por cima): o build o roda.
install -Dm755 "$src/config/fliperos-mame-ini" "$root/opt/fliperos/bin/fliperos-mame-ini"
# Setup > Joysticks > Button mapping: os botoes de cada jogador no RetroArch
# e no GroovyMAME.
install -Dm755 "$src/config/fliperos-buttons" "$root/opt/fliperos/bin/fliperos-buttons"
# Setup > Joysticks > Bluetooth: parear, conectar e esquecer controles pelo
# bluetoothctl do BlueZ (o pacote bluez, fliperos-mkiso.sh).
install -Dm755 "$src/config/fliperos-bluetooth" "$root/opt/fliperos/bin/fliperos-bluetooth"
# Setup > Games > Cleaner > MAME ROM Cleaner: o que sai de uma pasta de ROMs, pelo XML do MAME.
install -Dm755 "$src/config/fliperos-romclean" "$root/opt/fliperos/bin/fliperos-romclean"
# O sistema de cada set do FBNeo: o fliperos-kms-run abre os de console que
# estao soltos na pasta dos arcades.
install -Dm755 "$src/config/fliperos-fbneo" "$root/opt/fliperos/bin/fliperos-fbneo"
# O ROM de um .zip de software list do MAME com o nome que o core aceita (fliperos-kms-run).
install -Dm755 "$src/config/fliperos-ra-content" "$root/opt/fliperos/bin/fliperos-ra-content"
# A pistola de luz como mouse num jogo de pistola do RetroArch (fliperos-kms-run),
# e os jogos de pistola dos consoles.
install -Dm755 "$src/config/fliperos-lightgun" "$root/opt/fliperos/bin/fliperos-lightgun"
install -Dm644 "$src/config/lightgun-games.tsv" "$root/usr/local/share/fliperos/lightgun-games.tsv"
# Setup > Games > Folders > External storage > Batocera filesystem: os consoles
# do Batocera (o nome da pasta de roms/ dele) e o que o FliperOS abre em cada um.
install -Dm644 "$src/config/batocera-systems.list" "$root/usr/local/share/fliperos/batocera-systems.list"
# Setup > Games > Downloader > Free games: homebrew de codigo aberto para as pastas de ~/roms.
install -Dm755 "$src/config/fliperos-freeroms" "$root/opt/fliperos/bin/fliperos-freeroms"
# Setup > Games > Scraper > progetto-SNAPS: as capturas dos jogos de arcade.
install -Dm755 "$src/config/fliperos-snaps" "$root/opt/fliperos/bin/fliperos-snaps"
# Setup > Games > Downloader: o romset e os CHDs por link magnetico, so o que o filtro
# do ROM cleaner escolhe. O servico sobe quando um download e pedido (o
# "enabled" de versoes anteriores sai) e, no boot, so com um download pela
# metade e sem a pausa (fliperos-downloader-boot.service).
install -Dm755 "$src/config/fliperos-downloader" "$root/opt/fliperos/bin/fliperos-downloader"
install -Dm644 "$src/config/fliperos-transmission.service" "$root/etc/systemd/system/fliperos-transmission.service"
rm -f "$root/etc/systemd/system/multi-user.target.wants/fliperos-transmission.service"
install -Dm644 "$src/config/fliperos-downloader-boot.service" "$root/etc/systemd/system/fliperos-downloader-boot.service"
mkdir -p "$root/etc/systemd/system/multi-user.target.wants"
ln -sfn /etc/systemd/system/fliperos-downloader-boot.service   "$root/etc/systemd/system/multi-user.target.wants/fliperos-downloader-boot.service"
# O painel web (config/fliperos-web, Setup > System > Services > Web panel):
# sobe depois do boot (web=after no services.conf) ate a pessoa mudar.
install -Dm755 "$src/config/fliperos-web" "$root/opt/fliperos/bin/fliperos-web"
# O cliente OAuth do Entrar com o Google (backup na nuvem, config/fliperos-cloud).
# No git ele fica vazio (o push protection do GitHub recusa o cliente): o
# preenchido vem do release "packages" ou foi posto no gabinete, e um update
# nao o troca pelo vazio.
if ! grep -qE '^client_id=.+' "$root/etc/fliperos/google-oauth.conf" 2> /dev/null; then
  install -Dm644 "$src/config/google-oauth.conf" "$root/etc/fliperos/google-oauth.conf"
fi
install -Dm644 "$src/config/fliperos-web.service" "$root/etc/systemd/system/fliperos-web.service"
rm -rf "$root/usr/local/share/fliperos/web"
install -Dm644 -t "$root/usr/local/share/fliperos/web" "$src"/config/web/*
grep -q '^web=' "$root/etc/fliperos/services.conf" 2> /dev/null ||
  echo 'web=after' >> "$root/etc/fliperos/services.conf"
# Desligar sem esperar 90 s pelo que ficou preso na sessao do tty1.
install -Dm644 "$src/config/fliperos-session-stop.conf" \
  "$root/etc/systemd/system/session-.scope.d/fliperos-stop.conf"
# Nem por um servico (do sistema ou do usuario) que nao sai no SIGTERM.
install -Dm644 "$src/config/fliperos-stop-timeout.conf" "$root/etc/systemd/system.conf.d/fliperos-stop.conf"
install -Dm644 "$src/config/fliperos-stop-timeout.conf" "$root/etc/systemd/user.conf.d/fliperos-stop.conf"
# Ligar mais rapido: o login automatico do tty1 nao espera a rede subir.
install -Dm644 "$src/config/fliperos-user-sessions.service" "$root/etc/systemd/system/systemd-user-sessions.service"
# O pam_lastlog saiu do Ubuntu 24.04, mas a linha dele ficou no login: um
# erro a cada login, nada mais.
if [[ -f "$root/etc/pam.d/login" && ! -e "$root/usr/lib/security/pam_lastlog.so" ]]; then
  sed -i '/^[^#]*pam_lastlog\.so/d' "$root/etc/pam.d/login"
fi
# O scrape automatico (config/fliperos-scrape.service, Setup > System >
# Services > Auto scrape): sobe depois do boot (scrape=after) ate a pessoa
# mudar, e segue com um jogo aberto.
install -Dm644 "$src/config/fliperos-scrape.service" "$root/etc/systemd/system/fliperos-scrape.service"
grep -q '^scrape=' "$root/etc/fliperos/services.conf" 2> /dev/null ||
  echo 'scrape=after' >> "$root/etc/fliperos/services.conf"
# A tela ao vivo no painel web (config/fliperos-stream): o go2rtc e o ffmpeg
# vem pelo Setup > Games > Extras > Live screen, que liga o servico.
install -Dm755 "$src/config/fliperos-stream" "$root/opt/fliperos/bin/fliperos-stream"
install -Dm644 "$src/config/fliperos-stream.service" "$root/etc/systemd/system/fliperos-stream.service"
# Setup > System > Lab mode: o painel web num endereco temporario da internet
# (o cloudflared vem da rede na primeira vez; config/fliperos-lab).
install -Dm755 "$src/config/fliperos-lab" "$root/opt/fliperos/bin/fliperos-lab"
# Setup > Video Setup > Video driver numa NVIDIA: o driver dela, do apt do
# Ubuntu, compilado pelo DKMS para o kernel 15 kHz (config/fliperos-nvidia).
install -Dm755 "$src/config/fliperos-nvidia" "$root/opt/fliperos/bin/fliperos-nvidia"
install -Dm644 "$src/config/fliperos-lab.service" "$root/etc/systemd/system/fliperos-lab.service"
install -Dm644 "$src/config/fliperos-downloader-magnets" "$root/usr/local/share/fliperos/downloader-magnets"
# Setup > Games > Scraper > Art packs by torrent: logos e videos de pacotes em
# torrent, so os dos jogos das pastas, pelo mesmo Transmission.
install -Dm755 "$src/config/fliperos-mediapacks" "$root/opt/fliperos/bin/fliperos-mediapacks"
install -Dm644 "$src/config/fliperos-media-torrents" "$root/usr/local/share/fliperos/media-torrents"
# Setup > Games > Downloader > Download BIOS: as BIOS que faltam aos jogos das
# pastas, uma a uma, do pacote de referencia (um torrent do archive.org).
install -Dm755 "$src/config/fliperos-bios" "$root/opt/fliperos/bin/fliperos-bios"
install -Dm644 "$src/config/fliperos-bios-pack" "$root/usr/local/share/fliperos/bios-pack"
# Link play do frontend (gui/felink.py): a NVRAM de cada numero de gabinete dos
# jogos de link (mestre e escravos), que o frontend poe onde o emulador a le.
rm -rf "$root/usr/local/share/fliperos/link-nvram"
mkdir -p "$root/usr/local/share/fliperos"
cp -r "$src/config/link-nvram" "$root/usr/local/share/fliperos/link-nvram"
# Updates sem ISO nova (patches do updates/index, em ordem), perguntados no
# boot pelo fliperos-tty1.
install -Dm755 "$src/config/fliperos-update" "$root/opt/fliperos/bin/fliperos-update"
# O relatorio de uso anonimo de cada dia (fliperos-report.service, pelo
# --services-late) e o que ele conta de cada jogo (o fliperos-playlog, ao lado
# do jogo no fliperos-kms-run e no fliperos-x11-run).
install -Dm755 "$src/config/fliperos-report" "$root/opt/fliperos/bin/fliperos-report"
install -Dm755 "$src/config/fliperos-playlog" "$root/opt/fliperos/bin/fliperos-playlog"
# catver.ini, nplayers.ini e controls.xml do ROM cleaner (config/romclean):
# os desta pasta valem quando o romset nao traz os dele (lib/romclean.sh); e
# onde ele guarda o que leu do XML do MAME.
mkdir -p "$root/var/cache/fliperos"
for file in catver.ini nplayers.ini controls.xml flycast-controls.tsv; do
  install -Dm644 "$src/config/romclean/$file" "$root/usr/local/share/fliperos/romclean/$file"
done
[[ -f "$root/etc/fliperos/mame/mame.ini" ]] || install -Dm644 "$src/config/mame.ini" "$root/etc/fliperos/mame/mame.ini"
# Os jogos 2D da Midway voltam ao modo de sempre (400x254 a 54,7 Hz, o do
# proprio jogo): o ini por driver que os punha em 320x240p a 59 Hz (update 65)
# saiu. O arquivo e tirado das maquinas que o tem, so se for o que o FliperOS
# instalou (um source/<driver>.ini que o usuario escreveu fica).
for driver in midyunit midtunit midwunit midxunit; do
  ini="$root/etc/fliperos/mame/source/$driver.ini"
  if [[ -f $ini ]] && head -1 "$ini" | grep -q '^# Jogos 2D da Midway'; then
    rm -f "$ini"
  fi
done
# Cores Dracula da interface do GroovyMAME; o ui.ini e do usuario porque o
# MAME o regrava quando a interface e personalizada pelo proprio menu.
[[ -f "$root/etc/fliperos/mame/ui.ini" ]] || install -Dm644 "$src/config/mame-ui.ini" "$root/etc/fliperos/mame/ui.ini"
# A tela de avisos ao abrir o jogo sai tambem num ui.ini de antes, que ja
# tem o skip_warnings 0 do -createconfig.
sed -i 's/^skip_warnings[[:space:]].*/skip_warnings             1/' "$root/etc/fliperos/mame/ui.ini"
# A nvram do MAME agora fica em ~/nvram/mame (config/fliperos-roms): os
# caminhos padrao de antes mudam junto; uma pasta escolhida pela pessoa fica.
[[ ! -f $root/etc/fliperos/mame/mame.ini ]] ||
  sed -i -E 's#^(nvram_directory[[:space:]]+)(\$HOME|/home/fliperos)(/\.mame)?/nvram/?[[:space:]]*$#\1$HOME/nvram/mame#' \
    "$root/etc/fliperos/mame/mame.ini"
# Numa instalacao anterior, o mame.ini e o ui.ini ganham as chaves de
# config/ que ainda nao tem; as que o Setup, o MAME ou o usuario ja
# gravaram ficam como estao.
for ini in mame.ini:mame.ini ui.ini:mame-ui.ini; do
  target="$root/etc/fliperos/mame/${ini%%:*}"
  while read -r key value; do
    grep -qE "^${key}[[:space:]]" "$target" || printf '%-25s %s\n' "$key" "$value" >> "$target"
  done < <(grep -vE '^[[:space:]]*(#|$)' "$src/config/${ini#*:}")
  # As pastas: uma relativa (o "cfg", "snap", "." do -createconfig puro)
  # depende da pasta de onde o GroovyMAME e aberto, e ele enchia a home de
  # cfg/nvram; sai, e sem nenhuma absoluta vale a do config/. As de procura
  # do config/ (a BIOS em ~/bios/mame, a arte em ~/media/<tipo>/mame)
  # entram tambem na lista que ja existe, sem tirar as que estao la; as de
  # ~/.mame/scraped (o Scraper de antes do ~/media) e as de
  # ~/media/<tipo>/arcade (de quando a arte ficava por plataforma) saem.
  while read -r key value; do
    case $key in *path | *_directory) ;; *) continue ;; esac
    add=0
    case $key in
      rompath | snapshot_directory | covers_directory | flyers_directory | marquees_directory | logos_directory) add=1 ;;
    esac
    awk -v k="$key" -v want="$value" -v add="$add" '
      $1 == k && !done {
        cur = $0
        sub(/^[[:space:]]*[^[:space:]]+[[:space:]]*/, "", cur)
        n = split(cur, have, ";")
        out = ""
        for (i = 1; i <= n; i++) {
          if (have[i] !~ /^[\/$~]/ || have[i] ~ /\/\.mame\/scraped\// || have[i] ~ /\/media\/[a-z]+\/arcade\/?$/) continue
          out = out (out == "" ? "" : ";") have[i]
          seen[have[i]] = 1
        }
        m = split(want, extra, ";")
        if (add || out == "")
          for (i = 1; i <= m; i++) if (!(extra[i] in seen)) out = out (out == "" ? "" : ";") extra[i]
        printf "%-25s %s\n", k, out
        done = 1
        next
      }
      { print }' "$target" > "$target.new" && mv -f "$target.new" "$target"
  done < <(grep -vE '^[[:space:]]*(#|$)' "$src/config/${ini#*:}")
done
# O modesetting 0 de antes (o GroovyMAME no KMS) no X nao troca o modo do
# jogo: passa para o 1 do config/mame.ini.
sed -i -E 's/^(modesetting[[:space:]]+)0[[:space:]]*$/\11/' "$root/etc/fliperos/mame/mame.ini"
# Os cheats do GroovyMAME ficam ligados (~/cheats/mame, config/fliperos-roms):
# o -createconfig de antes gravou "cheat 0", o padrao do MAME, e o Setup nao
# tem como mudar isso. O cheatpath de antes (~/.mame/cheat) segue valendo: vira
# um link para a pasta nova no login.
sed -i -E 's/^(cheat[[:space:]]+)0[[:space:]]*$/\11/' "$root/etc/fliperos/mame/mame.ini"
# O sound portaudio de uma atualizacao de 2026-10-23 deixava o jogo mudo (o
# portaudio do MAME abre o hw: da placa): volta ao sdl do config/mame.ini.
sed -i -E 's/^(sound[[:space:]]+)portaudio[[:space:]]*$/\1sdl/' "$root/etc/fliperos/mame/mame.ini"
chown -R 1000:1000 "$root/etc/fliperos/mame" 2> /dev/null || true
# A pasta do hbmame.ini (o pacote opcional hbgroovymame a cria; o comando o refaz).
[[ ! -d $root/etc/fliperos/hbmame ]] || chown -R 1000:1000 "$root/etc/fliperos/hbmame" 2> /dev/null || true
install -Dm644 "$src/config/retroarch.cfg" "$root/etc/fliperos/retroarch/retroarch.cfg"
install -Dm644 "$src/config/retroarch-gl.cfg" "$root/etc/fliperos/retroarch/retroarch-gl.cfg"
install -Dm644 "$src/config/retroarch-vulkan.cfg" "$root/etc/fliperos/retroarch/retroarch-vulkan.cfg"
# PCSX2.ini de partida: o fliperos-x11-run o copia para o usuario na
# primeira abertura (sem o assistente, Big Picture, BIOS e jogos em ~).
install -Dm644 "$src/config/pcsx2.ini" "$root/etc/fliperos/pcsx2.ini"
# Os botoes do PCSX2x6 (arcade Namco 246/256) na secao [JVS] do ini dele: um
# por papel do SDL do Button mapping (tools/pcsx2x6-jvs-bindings.py).
install -Dm644 "$src/config/pcsx2x6-jvs-bindings" "$root/etc/fliperos/pcsx2x6-jvs-bindings"
# As configuracoes originais dos emuladores, intactas, para o Restore FliperOS
# settings de Emulators & Games (config/fliperos-emulators restore): as que
# esta instalacao so poe na primeira vez (o mame.ini, o emu.cfg do Flycast, os
# remaps e os switchres.ini por core do RetroArch). A pasta e refeita inteira.
defaults_dir="$root/usr/local/share/fliperos/emulator-defaults"
rm -rf "$defaults_dir"
install -Dm644 "$src/config/mame.ini" "$defaults_dir/mame.ini"
install -Dm644 "$src/config/mame-ui.ini" "$defaults_dir/mame-ui.ini"
install -Dm644 "$src/config/flycast-emu.cfg" "$defaults_dir/flycast-emu.cfg"
for file in "$src"/config/retroarch-remaps/*.rmp; do
  install -Dm644 "$file" "$defaults_dir/retroarch-remaps/${file##*/}"
done
for file in "$src"/config/retroarch-switchres/*.switchres.ini; do
  install -Dm644 "$file" "$defaults_dir/retroarch-switchres/${file##*/}"
done
# Os pacotes de ROM (Game Packages > ROMs: TITULO.fliperos-EMULADOR.zip, fazer,
# conferir e instalar), no Setup e no painel web.
install -Dm755 "$src/config/fliperos-rompack" "$root/opt/fliperos/bin/fliperos-rompack"
# Os metadados editados de cada jogo (o "+" do Create package > ROMs), postos
# nas listas de jogos do FliperOS.
install -Dm755 "$src/config/fliperos-gamemeta" "$root/opt/fliperos/bin/fliperos-gamemeta"
install -Dm755 "$src/config/fliperos-batocera-media" "$root/opt/fliperos/bin/fliperos-batocera-media"

# Emuladores no menu do LXDE (Jogos). O TryExec esconde o que nao foi
# compilado; os icones dos projetos vem do build de cada um. Os que nao
# entram na imagem com icone (o GroovyMAME do release, o Keisho, com o Model 2
# e o Model 3, e o Fightcade) levam o oficial de config/icons. O Supermodel
# saiu: o item e o icone dele tambem.
rm -f "$root/usr/local/share/applications/fliperos-supermodel.desktop" \
  "$root/usr/local/share/pixmaps/fliperos-supermodel.svg" \
  "$root/usr/local/share/fliperos/packaging/packages/fliperos-supermodel.sh"
for file in "$src"/config/applications/*.desktop; do
  install -Dm644 "$file" "$root/usr/local/share/applications/${file##*/}"
done
for file in "$src"/config/icons/*.svg "$src"/config/icons/*.png; do
  install -Dm644 "$file" "$root/usr/local/share/pixmaps/${file##*/}"
done
# Os monogramas que os oficiais substituiram.
rm -f "$root"/usr/local/share/pixmaps/fliperos-{groovymame,model2,fightcade}.svg
# Os temas do FliperOS para 240p (lib/frontends.sh os deixa escolhidos num
# monitor de 15 kHz). O do Pegasus: na pasta de temas do sistema, onde o
# Pegasus os procura.
for file in "$src"/config/pegasus-theme-fliperos/*; do
  install -Dm644 "$file" "$root/usr/share/pegasus-frontend/themes/fliperos-240p/${file##*/}"
done
# E o do ES-DE, na pasta de temas dele (o nome da pasta e o que vai na opcao
# Theme do es_settings.xml).
for file in "$src"/config/esde-theme-fliperos/*; do
  install -Dm644 "$file" "$root/usr/share/es-de/themes/fliperos-240p-es-de/${file##*/}"
done
# Falkon e Transmission (vem na imagem): no menu do LXDE o nome diz para que
# servem, "Falkon (browser)" e "Transmission (torrent)". A entrada do pacote
# e copiada para /usr/local/share/applications (que vem antes) com o nome
# trocado em todos os idiomas, so no grupo principal: as acoes ficam.
for pair in org.kde.falkon.desktop:browser transmission-gtk.desktop:torrent; do
  entry="$root/usr/share/applications/${pair%%:*}"
  [[ -f $entry ]] || continue
  awk -v suffix=" (${pair#*:})" '
    /^\[/ { main = ($0 == "[Desktop Entry]") }
    main && /^Name(\[[^]]*\])?=/ && index($0, suffix) == 0 { $0 = $0 suffix }
    { print }' "$entry" > "$root/usr/local/share/applications/${pair%%:*}"
done

# App Store (GNOME Software + Flathub): sem atualizacao sozinha nem tela de
# boas-vindas. O org.gnome.Software.desktop de config/applications, com o
# mesmo ID do pacote, vem antes dele (/usr/local/share) e a chama de "App
# Store" no menu; o painel tem um botao para ela.
install -Dm644 "$src/config/fliperos-software.gschema.override" \
  "$root/usr/share/glib-2.0/schemas/90_fliperos-software.gschema.override"
# O teclado na tela do desktop (Onboard), aberto pelo config/fliperos-lxde.
install -Dm644 "$src/config/fliperos-onboard.gschema.override" \
  "$root/usr/share/glib-2.0/schemas/90_fliperos-onboard.gschema.override"
if [[ -x "$root/usr/bin/glib-compile-schemas" ]] && [[ -d "$root/proc/1" || -n ${FLIPEROS_ROOTFS_CHROOT:-} ]]; then
  chroot "$root" glib-compile-schemas /usr/share/glib-2.0/schemas || true
fi

# O duplo clique num JOGO.fliperos-customgame.zip no desktop instala o jogo: o
# tipo de arquivo dele (glob *.fliperos-customgame.zip, um zip) e a entrada
# fliperos-customgame-install.desktop (config/applications, ja copiada acima) que
# o abre. As duas bases tem de ser refeitas, senao o desktop segue vendo um zip
# qualquer: a de tipos (update-mime-database) e a do que cada entrada abre
# (update-desktop-database, o mimeinfo.cache de /usr/local/share/applications).
# So com o sistema em pe: num rootfs sem proc (os testes) nao ha o que rodar, e
# no update das maquinas e este mesmo passo que as gera.
install -Dm644 "$src/config/fliperos-customgame.xml" "$root/usr/share/mime/packages/fliperos-customgame.xml"
# E o NOME.fliperos-theme.zip (config/fliperos-theme.xml): o duplo clique instala o tema
# (config/applications/fliperos-theme-install.desktop).
install -Dm644 "$src/config/fliperos-theme.xml" "$root/usr/share/mime/packages/fliperos-theme.xml"
# E o icone dele (config/icons/mimetypes): o do tipo de arquivo tem o nome do tipo com "-" no
# lugar da "/" (application-x-fliperos-customgame), e o tema de icones o acha no hicolor, onde
# todo tema cai quando nao tem o icone.
for file in "$src"/config/icons/mimetypes/*.svg; do
  install -Dm644 "$file" "$root/usr/local/share/icons/hicolor/scalable/mimetypes/${file##*/}"
done
if [[ -d "$root/proc/1" || -n ${FLIPEROS_ROOTFS_CHROOT:-} ]]; then
  if [[ -x "$root/usr/bin/update-mime-database" ]]; then
    chroot "$root" update-mime-database /usr/share/mime > /dev/null 2>&1 || true
  fi
  if [[ -x "$root/usr/bin/update-desktop-database" ]]; then
    chroot "$root" update-desktop-database /usr/local/share/applications > /dev/null 2>&1 || true
  fi
fi

# Xorg sem descanso de tela ate o fliperos-setup gerar a configuracao do
# monitor (ele reescreve este arquivo).
mkdir -p "$root/etc/X11/xorg.conf.d"
[[ -f "$root/etc/X11/xorg.conf.d/10-fliperos.conf" ]] || cat > "$root/etc/X11/xorg.conf.d/10-fliperos.conf" << 'EOF'
# Gerado pelo fliperos-setup; o Video Setup reescreve este arquivo.
Section "ServerFlags"
    Option "BlankTime" "0"
    Option "StandbyTime" "0"
    Option "SuspendTime" "0"
    Option "OffTime" "0"
EndSection
EOF

# ── Perifericos (light gun, volantes) ─────────────────────────────
install -Dm755 "$src/config/fliperos-guncon2-calibrate" "$root/usr/local/bin/fliperos-guncon2-calibrate"
# Calibrador do Setup > Joysticks (GunCon 2, volante, pedais, analogico).
install -Dm755 "$src/config/fliperos-calibrate" "$root/opt/fliperos/bin/fliperos-calibrate"
install -Dm644 "$src/config/99-fliperos-input.rules" "$root/etc/udev/rules.d/99-fliperos-input.rules"
install -Dm755 "$src/config/fliperos-padcolor" "$root/opt/fliperos/bin/fliperos-padcolor"
install -Dm755 "$src/config/fliperos-padcolor-8bitdo" "$root/opt/fliperos/bin/fliperos-padcolor-8bitdo"
# Vibracao nos controles modernos ao abrir/fechar frontend e jogo
# (gui/fehaptic.py tem os padroes; o menu e o frontend vibram por conta propria).
install -Dm755 "$src/config/fliperos-haptic" "$root/opt/fliperos/bin/fliperos-haptic"
# Discos montados sozinhos em /media/fliperos, com um icone no desktop para
# cada um (config/fliperos-automount); sem senha pelo polkit.
install -Dm644 "$src/config/99-fliperos-disks.rules" "$root/etc/udev/rules.d/99-fliperos-disks.rules"
install -Dm644 "$src/config/fliperos-automount@.service" "$root/etc/systemd/system/fliperos-automount@.service"
install -Dm644 "$src/config/50-fliperos-udisks.rules" "$root/etc/polkit-1/rules.d/50-fliperos-udisks.rules"
if [[ ! -f "$root/etc/fliperos/guncon2.conf" ]]; then
  cat > "$root/etc/fliperos/guncon2.conf" << 'EOF'
# Faixa util do GunCon 2 neste monitor. Os valores abaixo sao o exemplo do
# upstream e NAO servem pra todo tubo — calibre no seu e ajuste aqui.
X_MIN=175
X_MAX=720
Y_MIN=20
Y_MAX=240
EOF
fi

# Mapeamentos de controle do SDL2 (AntiMicroX, emuladores SDL): o
# fliperos-controllers completa o mapeamento automatico do SDL (botoes que ele
# deixa de fora, direcional digital mandado como eixos) no boot e a cada
# controle ligado, em /var/lib/fliperos/gamecontrollerdb.txt. Todo login le o
# /etc/environment; o fliperos-lxde e os lancadores tambem exportam.
install -Dm755 "$src/config/fliperos-controllers" "$root/opt/fliperos/bin/fliperos-controllers"
install -Dm644 "$src/config/fliperos-controllers.service" "$root/etc/systemd/system/fliperos-controllers.service"
mkdir -p "$root/etc/systemd/system/multi-user.target.wants" "$root/var/lib/fliperos"
ln -sfn /etc/systemd/system/fliperos-controllers.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-controllers.service"
rm -f "$root/etc/fliperos/gamecontrollerdb.txt"
sed -i '/^SDL_GAMECONTROLLERCONFIG_FILE=/d' "$root/etc/environment" 2> /dev/null || true
echo 'SDL_GAMECONTROLLERCONFIG_FILE=/var/lib/fliperos/gamecontrollerdb.txt' >> "$root/etc/environment"

# ── Teclas de volume ──────────────────────────────────────────────
# O triggerhappy le o /dev/input e roda o fliperos-setup --volume: vale em
# qualquer tela (KMS, X, console). O servico do pacote roda os comandos como
# "nobody", sem acesso ao /dev/snd; aqui ele roda como root, e so executa o
# que esta em /etc/triggerhappy/triggers.d (de root).
install -Dm644 "$src/config/fliperos-volume.triggers" "$root/etc/triggerhappy/triggers.d/fliperos-volume.conf"
mkdir -p "$root/etc/systemd/system/triggerhappy.service.d"
cat > "$root/etc/systemd/system/triggerhappy.service.d/fliperos.conf" << 'EOF'
[Service]
ExecStart=
ExecStart=/usr/sbin/thd --triggers /etc/triggerhappy/triggers.d/ --socket /run/thd.socket --deviceglob /dev/input/event*
EOF
# O thd abre o proprio socket. O triggerhappy.socket do Ubuntu e de stream,
# mas o th-cmd que a regra do udev (60-triggerhappy.rules) chama manda
# datagrama ("Transport endpoint is not connected"): um teclado, painel ou
# controle ligado depois do boot (e os aparelhos virtuais do padkeys e do
# gunkeys, refeitos quando o servico deles reinicia) nunca chegava ao thd,
# e o botao de desligar e o volume deles nao faziam nada. E cada restart do
# servico apagava o /run/thd.socket do socket do systemd.
ln -sfn /dev/null "$root/etc/systemd/system/triggerhappy.socket"

# ── Botao de desligar ─────────────────────────────────────────────
# Com um jogo aberto o botao fecha o jogo e volta ao frontend; sem jogo,
# desliga (config/fliperos-powerkey, pelo triggerhappy). O logind desligaria
# a maquina a cada aperto, com jogo aberto e tudo: aqui ele ignora o botao.
# Segurar o botao por 4 s segue cortando a energia (quem faz e a placa-mae).
install -Dm644 "$src/config/fliperos-power.triggers" "$root/etc/triggerhappy/triggers.d/fliperos-power.conf"
mkdir -p "$root/etc/systemd/logind.conf.d"
printf '[Login]\nHandlePowerKey=ignore\n' > "$root/etc/systemd/logind.conf.d/fliperos.conf"

# ── Sem servidor de som ───────────────────────────────────────────
# Tudo toca direto no ALSA (o dmix do /etc/asound.conf). Um pacote instalado
# depois pode trazer o PulseAudio ou o PipeWire (o blueman recomenda o
# pulseaudio-module-bluetooth): o servico do usuario subia no login, o SDL2 e
# o "default" do ALSA passavam por ele, e ele escolhia a placa Loopback do
# Live como saida — o frontend e os emuladores ficavam mudos, so o teste do
# Audio Setup (que abre a placa direto) tocava. Aqui os servicos ficam
# mascarados para todo usuario e o cliente nao sobe o daemon sozinho.
mkdir -p "$root/etc/systemd/user" "$root/etc/pulse/client.conf.d"
for unit in pulseaudio.service pulseaudio.socket pipewire.service pipewire.socket \
  pipewire-pulse.service pipewire-pulse.socket wireplumber.service; do
  ln -sfn /dev/null "$root/etc/systemd/user/$unit"
done
printf 'autospawn = no\n' > "$root/etc/pulse/client.conf.d/99-fliperos.conf"
# O autostart do pacote no desktop roda "pulseaudio --start", que nao olha o
# autospawn: o do /etc/fliperos/xdg (antes no XDG_CONFIG_DIRS) o esconde.
install -Dm644 "$src/config/pulseaudio-autostart-hidden.desktop" "$root/etc/fliperos/xdg/autostart/pulseaudio.desktop"

# ── Rede ──────────────────────────────────────────────────────────
# O Ubuntu manda o NetworkManager entregar o DNS ao systemd-resolved, que nao
# esta na imagem: o /etc/resolv.conf nunca era atualizado (ficava o DNS do
# container do build) e o gabinete nao resolvia nome nenhum — sem System
# Update nem frontends pelo apt. Aqui o proprio NM escreve o resolv.conf com
# o DNS do DHCP. O 10-globally-managed-devices.conf vazio anula o do Ubuntu
# (que so deixa o NM cuidar do Wi-Fi): o cabo de rede tambem pega IP.
mkdir -p "$root/etc/NetworkManager/conf.d"
cat > "$root/etc/NetworkManager/conf.d/90-fliperos-dns.conf" << 'EOF'
[main]
dns=default
rc-manager=file
EOF
: > "$root/etc/NetworkManager/conf.d/10-globally-managed-devices.conf"

# ── Splash e console ──────────────────────────────────────────────
# Os temas que vem na imagem (config/splashscreen): no Plymouth e em
# /usr/share/fliperos/splashscreen, de onde o fliperos-roms os copia para
# ~/splashscreen. Setup > System > Splash screen escolhe o do boot entre os de la.
rm -rf "$root/usr/share/fliperos/splashscreen"
mkdir -p "$root/usr/share/fliperos"
cp -r "$src/config/splashscreen" "$root/usr/share/fliperos/splashscreen"
for theme in "$src"/config/splashscreen/*/; do
  theme=$(basename "$theme")
  rm -rf "$root/usr/share/plymouth/themes/$theme"
  mkdir -p "$root/usr/share/plymouth/themes"
  cp -r "$src/config/splashscreen/$theme" "$root/usr/share/plymouth/themes/$theme"
done
chmod -R a+rX "$root/usr/share/fliperos/splashscreen" "$root/usr/share/plymouth/themes"
# A memoria dos arcades que vem na imagem (config/nvram, com o que os jogos
# destravam ja destravado): o fliperos-roms a copia para ~/nvram.
rm -rf "$root/usr/share/fliperos/nvram"
cp -r "$src/config/nvram" "$root/usr/share/fliperos/nvram"
chmod -R a+rX "$root/usr/share/fliperos/nvram"
# O tema do FliperOS segue o monitor em pe (lib/splash.sh splash_orientation):
# a copia nova volta a orientacao gravada (a imagem nova ainda nao tem o
# fliperos.conf).
orientation=$(sed -n 's/^orientation=//p' "$root/etc/fliperos/fliperos.conf" 2> /dev/null | tail -1) || orientation=""
if [[ $orientation == vertical-cw || $orientation == vertical-ccw ]]; then
  sed -i "s/^orientation = \"[^\"]*\";/orientation = \"$orientation\";/" "$root"/usr/share/plymouth/themes/*/*.script
fi
# O tema de texto na area que o tubo mostra, a mesma conta do Setup (lib/splash.sh
# splash_visible_size): num monitor de 31 kHz o 640x480 do boot (25 kHz: o
# modo gravado), porque o Plymouth as vezes recebe um framebuffer maior que o
# modo do CRT. Sem isso a copia nova do tema desfaria o que o Setup gravou, e o
# initramfs seria refeito a cada update.
vis_freq=$(sed -n 's/^frequency=//p' "$root/etc/fliperos/fliperos.conf" 2> /dev/null | tail -1) || vis_freq=""
vis_res=$(sed -n 's/^boot_resolution=//p' "$root/etc/fliperos/fliperos.conf" 2> /dev/null | tail -1) || vis_res=""
vis_w=0 vis_h=0
if [[ $vis_freq == 25* || $vis_freq == 31* ]] && [[ $vis_res =~ ^([0-9]+)x([0-9]+) ]]; then
  vis_w=${BASH_REMATCH[1]} vis_h=${BASH_REMATCH[2]}
elif [[ $vis_freq == 31* ]]; then
  vis_w=640 vis_h=480
fi
if ((vis_w > 0)); then
  for script in "$root"/usr/share/plymouth/themes/*/*.script; do
    grep -q '^visible_w = ' "$script" 2> /dev/null &&
      sed -i -e "s/^visible_w = [0-9]*;/visible_w = $vis_w;/" -e "s/^visible_h = [0-9]*;/visible_h = $vis_h;/" "$script"
  done
fi
# JetBrains Mono, a fonte do tema de texto, tambem no initramfs (o hook).
rm -rf "$root/usr/share/fonts/truetype/fliperos"
install -Dm644 -t "$root/usr/share/fonts/truetype/fliperos" \
  "$src"/config/fonts/jetbrains-mono/*.ttf "$src/config/fonts/jetbrains-mono/OFL.txt"
install -Dm755 "$src/config/fliperos-initramfs-fonts" "$root/etc/initramfs-tools/hooks/fliperos-fonts"
# O nouveau e o firmware da NVIDIA fora do initramfs (105 MB a menos nele):
# o udev carrega o nouveau do disco, com o firmware de la.
install -Dm755 "$src/config/fliperos-initramfs-nvidia" "$root/etc/initramfs-tools/hooks/fliperos-nvidia"

# ── OpenBOR ───────────────────────────────────────────────────────
# Onde ha o OpenBOR 4 (compilado no fliperos-mkiso.sh): o comando openbor e
# o 3.0 build 6391 dos paks que o 4 recusa (config/fliperos-openbor).
if [[ -x $root/usr/local/lib/openbor/OpenBOR ]]; then
  install -Dm755 "$src/config/fliperos-openbor" "$root/usr/local/bin/openbor"
  install -Dm755 "$src/config/openbor-legacy/OpenBOR-3.0" "$root/usr/local/lib/openbor/OpenBOR-3.0"
  install -Dm644 "$src/config/openbor-legacy/LICENSE" "$root/usr/local/share/doc/openbor-3.0/LICENSE"
fi
# Paleta Dracula no console: o setvtrgb.service do Ubuntu aplica /etc/vtrgb
# no boot, e /etc/vtrgb e uma alternativa (a de maior prioridade vence).
install -Dm644 "$src/config/vtrgb-dracula" "$root/etc/fliperos/vtrgb-dracula"
if [[ -x "$root/usr/bin/update-alternatives" ]] && [[ -d "$root/proc/1" || -n ${FLIPEROS_ROOTFS_CHROOT:-} ]]; then
  chroot "$root" update-alternatives --install /etc/vtrgb vtrgb /etc/fliperos/vtrgb-dracula 100 > /dev/null
else
  ln -sfn /etc/fliperos/vtrgb-dracula "$root/etc/vtrgb"
fi

# ── Drivers ───────────────────────────────────────────────────────
# radeon ou amdgpu nas placas SI/CIK: so a linha do kernel escolhe
# (AMD_DRIVER_KEYS em fliperos-setup/lib/bootloader.sh); aqui so o dpm.
# Som HDA sempre ligado: com o power_save do kernel do Ubuntu (1 s) o codec
# desliga em silencio e religa no proximo som, e cada liga-desliga estala
# nas caixas (no gabinete, "puffs" com o menu parado).
cat > "$root/etc/modprobe.d/fliperos.conf" << 'EOF'
options radeon dpm=1
options snd_hda_intel power_save=0 power_save_controller=N
EOF
# amdgpu.dc=0 nas Tonga (R9 285, 380, 380X) ja no boot da midia, antes de
# qualquer Setup (config/fliperos-amdgpu-load). Sem o script, ou se ele
# falhar, o amdgpu carrega como sempre: um erro aqui apagaria toda placa
# AMD do amdgpu. O hook leva o script para o initramfs.
install -Dm755 "$src/config/fliperos-amdgpu-load" "$root/opt/fliperos/bin/fliperos-amdgpu-load"
install -Dm755 "$src/config/fliperos-initramfs-amdgpu" "$root/etc/initramfs-tools/hooks/fliperos-amdgpu"
cat > "$root/etc/modprobe.d/fliperos-amdgpu.conf" << 'EOF'
install amdgpu /bin/sh /opt/fliperos/bin/fliperos-amdgpu-load $CMDLINE_OPTS || /sbin/modprobe --ignore-install amdgpu $CMDLINE_OPTS
EOF
# O live-config do Debian criaria um usuario padrao no mesmo UID 1000.
ln -sf /dev/null "$root/etc/systemd/system/live-config.service"

# ── Latencia (docs/wiki/Latency.md) ───────────────────────────────
# O modo escolhido em Setup > System > Latency vale desde o boot.
install -Dm644 "$src/config/fliperos-latency.service" "$root/etc/systemd/system/fliperos-latency.service"
mkdir -p "$root/etc/systemd/system/multi-user.target.wants"
ln -sfn /etc/systemd/system/fliperos-latency.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-latency.service"

# ── Teste da troca de driver de video (Setup > Video Setup > Video driver) ─
# Sem confirmar a imagem no boot seguinte, volta ao driver anterior.
install -Dm644 "$src/config/fliperos-driver-trial.service" "$root/etc/systemd/system/fliperos-driver-trial.service"
ln -sfn /etc/systemd/system/fliperos-driver-trial.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-driver-trial.service"

# ── Troca de tela pelo cabo (Setup > Video Setup > Screen switch) ───
# O tubo de 15 kHz ou o monitor de 31 kHz no mesmo cabo, pelo EDID lido no
# DDC (fliperos-ddc); o vigia corta o sinal quando o de 31 kHz sai do cabo.
install -Dm755 "$src/config/fliperos-ddc" "$root/opt/fliperos/bin/fliperos-ddc"
install -Dm644 "$src/config/fliperos-screen-watch.service" "$root/etc/systemd/system/fliperos-screen-watch.service"
ln -sfn /etc/systemd/system/fliperos-screen-watch.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-screen-watch.service"

# ── Teste da BIOS da placa (Setup > Video Setup > Card firmware) ─────
# Sem confirmar no boot seguinte, volta a BIOS original.
install -Dm755 "$src/config/fliperos-atom15" "$root/opt/fliperos/bin/fliperos-atom15"
install -Dm644 "$src/config/fliperos-atom15-guard.service" "$root/etc/systemd/system/fliperos-atom15-guard.service"
ln -sfn /etc/systemd/system/fliperos-atom15-guard.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-atom15-guard.service"

# ── Servicos (Setup > System > Services, lib/services.sh) ─────────
# O Wi-Fi em "After boot"/"Off" desligado antes do NetworkManager; os "After
# boot" sobem depois da primeira tela (fliperos-services-screen.timer, ligado
# pelo fliperos-tty1) ou, sem tela, pelo timer de reserva.
for unit in fliperos-services.service fliperos-services-late.service fliperos-services-late.timer \
  fliperos-services-screen.timer; do
  install -Dm644 "$src/config/$unit" "$root/etc/systemd/system/$unit"
done
ln -sfn /etc/systemd/system/fliperos-services.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-services.service"
mkdir -p "$root/etc/systemd/system/timers.target.wants"
ln -sfn /etc/systemd/system/fliperos-services-late.timer \
  "$root/etc/systemd/system/timers.target.wants/fliperos-services-late.timer"
# O update do FliperOS: procurado em segundo plano depois da primeira tela
# (o --services-late liga o check) e aplicado ao desligar.
for unit in fliperos-update-check.service fliperos-update-shutdown.service fliperos-report.service; do
  install -Dm644 "$src/config/$unit" "$root/etc/systemd/system/$unit"
done
ln -sfn /etc/systemd/system/fliperos-update-shutdown.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-update-shutdown.service"
# O backup na nuvem de hora em hora e ao desligar (config/fliperos-cloud
# backup; so age com o automatico ligado e uma conta configurada).
for unit in fliperos-cloud-backup.service fliperos-cloud-backup.timer fliperos-cloud-shutdown.service; do
  install -Dm644 "$src/config/$unit" "$root/etc/systemd/system/$unit"
done
ln -sfn /etc/systemd/system/fliperos-cloud-backup.timer \
  "$root/etc/systemd/system/timers.target.wants/fliperos-cloud-backup.timer"
ln -sfn /etc/systemd/system/fliperos-cloud-shutdown.service \
  "$root/etc/systemd/system/multi-user.target.wants/fliperos-cloud-shutdown.service"
# O compartilhamento (o smbd e o nmbd, que sozinho levava uns 13 s no boot)
# sobe depois da primeira tela ate a pessoa mudar.
if ! grep -q '^samba=' "$root/etc/fliperos/services.conf" 2> /dev/null; then
  echo 'samba=after' >> "$root/etc/fliperos/services.conf"
  rm -f "$root/etc/systemd/system/multi-user.target.wants/smbd.service" \
    "$root/etc/systemd/system/multi-user.target.wants/nmbd.service"
fi
# Nada de apt nem man-db rodando sozinho no meio de uma partida (picos de
# CPU e disco). Atualizar fica no Setup > System > System Update, como no GA.
for timer in apt-daily.timer apt-daily-upgrade.timer man-db.timer; do
  ln -sfn /dev/null "$root/etc/systemd/system/$timer"
done
# O que o Ubuntu sobe no boot e um fliperama nao usa: o Samba como
# controlador de dominio (o compartilhamento e o smbd), o gpu-manager (placas
# hibridas de notebook; mexeria no Xorg que o Setup grava), o Ubuntu Pro e as
# noticias do MOTD pela rede.
for unit in samba-ad-dc.service gpu-manager.service ubuntu-advantage.service ua-reboot-cmds.service \
  ua-timer.timer motd-news.timer motd-news.service; do
  ln -sfn /dev/null "$root/etc/systemd/system/$unit"
done
# Servicos de versoes anteriores (conferencia fixa de VGA-1 a 15 kHz).
rm -f "$root/etc/systemd/system/multi-user.target.wants/fliperos-video-check.service" \
  "$root/etc/systemd/system/fliperos-video-check.service"

# ── Usuario: login no tty1, frontend e setup ──────────────────────
if [[ -d "$home" ]]; then
  # O fluxo do .bash_profile do GroovyArcade (config/fliperos-tty1): no
  # disco instalado abre o launcher padrao e, quando ele fecha, o setup; na
  # midia de instalacao abre direto o setup. O shell do usuario e o zsh
  # (Oh My Zsh + Dracula); o .bash_profile fica para quem voltar ao bash.
  cat > "$home/.zprofile" << 'EOF'
if [[ -z "${DISPLAY:-}" && "$(tty)" == /dev/tty1 ]]; then
    /opt/fliperos/bin/fliperos-tty1
fi
EOF
  cat > "$home/.bash_profile" << 'EOF'
[[ -f ~/.bashrc ]] && . ~/.bashrc
if [[ -z "${DISPLAY:-}" && "$(tty)" == /dev/tty1 ]]; then
    /opt/fliperos/bin/fliperos-tty1
fi
command -v fliperos-motd > /dev/null && fliperos-motd
EOF
  install -m644 "$src/config/zshrc" "$home/.zshrc"
  # Remaps dos cores de MAME do RetroArch: o botao N do painel e o Button N
  # (config/retroarch-remaps). Um remap salvo pelo menu do RetroArch (sem o
  # cabecalho "# FliperOS") fica.
  for rmp in "$src"/config/retroarch-remaps/*.rmp; do
    name=$(basename "$rmp" .rmp)
    target="$home/.config/retroarch/config/remaps/$name/$name.rmp"
    if [[ ! -f $target ]] || head -1 "$target" | grep -q '^# FliperOS'; then
      install -Dm644 "$rmp" "$target"
    fi
  done
  # switchres.ini de um core so (config/retroarch-switchres): o CRT SwitchRes
  # do RetroArch o le por cima do /etc/switchres.ini ao abrir um jogo naquele
  # core. Como nos remaps, um arquivo sem o cabecalho "# FliperOS" fica.
  for ini in "$src"/config/retroarch-switchres/*.switchres.ini; do
    name=$(basename "$ini" .switchres.ini)
    target="$home/.config/retroarch/config/$name/$name.switchres.ini"
    if [[ ! -f $target ]] || head -1 "$target" | grep -q '^# FliperOS'; then
      install -Dm644 "$ini" "$target"
    fi
  done
  chown -R 1000:1000 "$home/.config/retroarch" 2> /dev/null || true
  # O MAME 2010 le o teclado direto, e as teclas do painel sao as padrao do
  # MAME: cada botao chegava duas vezes (teclado e RetroPad), e o Buttons
  # layout so trocava uma delas. O default.cfg do core deixa os botoes so no
  # RetroPad (config/mame2010-default.cfg). Um sem o P4 Button 6 nosso (o
  # de antes, ou o que o menu do MAME gravou) e trocado.
  mame2010_cfg="$root/opt/fliperos/saves/retroarch/MAME 2010/mame2010/cfg"
  if [[ ! -f $mame2010_cfg/default.cfg ]] || ! grep -q JOYCODE_4_BUTTON6 "$mame2010_cfg/default.cfg"; then
    mame2010_ok=1
    for dir in "$root/opt/fliperos/saves" "$root/opt/fliperos/saves/retroarch" \
      "$root/opt/fliperos/saves/retroarch/MAME 2010" "${mame2010_cfg%/cfg}" "$mame2010_cfg"; do
      # Um link quebrado (~/save num disco que ainda nao tem a pasta retroarch)
      # cria o destino dele: install -d no proprio link falhava e parava o update.
      # Sem a pasta de cima (o disco fora), fica para o fliperos-roms do login.
      if [[ -L $dir && ! -e $dir ]]; then
        dir=$(readlink -m -- "$dir")
        [[ -d ${dir%/*} ]] || { mame2010_ok=0; break; }
      fi
      [[ -d $dir ]] || install -d -o 1000 -g 1000 "$dir" || { mame2010_ok=0; break; }
    done
    ((mame2010_ok == 0)) || install -m644 -o 1000 -g 1000 "$src/config/mame2010-default.cfg" "$mame2010_cfg/default.cfg"
  fi
  # Acervo em ~/roms; /opt/fliperos/roms vira um link para la, e os caminhos
  # antigos (mame.ini, frontends, Hypseus, OpenBOR) continuam valendo. Uma
  # instalacao com ROMs em /opt/fliperos/roms as leva junto: so renomeia
  # (mesmo disco), sem sobrescrever nada; se sobrar algo, fica onde esta.
  roms_merge() {
    local from=$1 to=$2 item
    mkdir -p "$to"
    for item in "$from"/* "$from"/.[!.]*; do
      [[ -e $item || -L $item ]] || continue
      if [[ ! -e $to/${item##*/} && ! -L $to/${item##*/} ]]; then
        mv "$item" "$to/"
      elif [[ -d $item && ! -L $item && -d $to/${item##*/} ]]; then
        roms_merge "$item" "$to/${item##*/}"
      fi
    done
    rmdir "$from" 2> /dev/null || true
  }
  # O mesmo com a BIOS: ~/bios e o system_directory do RetroArch.
  for dir in roms bios; do
    old="$root/opt/fliperos/$dir"
    # Um link para um disco ou uma pasta da rede que nao responde agora (o NAS
    # desligado): o mkdir dizia "File exists" e o update parava. Fica como esta.
    [[ -L $home/$dir ]] || mkdir -p "$home/$dir"
    if [[ -d $old && ! -L $old && -d $home/$dir ]]; then
      roms_merge "$old" "$home/$dir"
    fi
    if [[ ! -e $old && ! -L $old ]]; then
      mkdir -p "$(dirname "$old")"
      ln -s "/home/fliperos/$dir" "$old"
    elif [[ ! -L $old ]]; then
      echo "warning: $old has files that also exist in ~/$dir; nothing was deleted" >&2
    fi
    chown 1000:1000 "$home/$dir" 2> /dev/null || true
  done
  # Flycast: o jogador 2 (porta B) com controle, que o padrao deixa sem, as
  # ROMs em ~/roms/dreamcast, a interpolacao linear desligada (o padrao dele
  # borra a imagem ao leva-la para o modo do tubo) e a classificacao de
  # transparencia por pixel (pvr.rend 3, OpenGL com OIT; o padrao e por
  # tira). So na primeira vez: depois o arquivo e dele.
  if [[ ! -f $home/.config/flycast/emu.cfg ]]; then
    install -Dm644 "$src/config/flycast-emu.cfg" "$home/.config/flycast/emu.cfg"
  fi
  # Num emu.cfg de antes, cada uma so muda se a opcao ainda nao esta gravada:
  # gravada (o Flycast grava todas ao fechar), a escolha e dele.
  if ! grep -q '^rend\.LinearInterpolation' "$home/.config/flycast/emu.cfg"; then
    bash "$src/config/fliperos-ini-set" "$home/.config/flycast/emu.cfg" config rend.LinearInterpolation no
  fi
  if ! grep -q '^pvr\.rend' "$home/.config/flycast/emu.cfg"; then
    bash "$src/config/fliperos-ini-set" "$home/.config/flycast/emu.cfg" config pvr.rend 3
  fi
  # Texture Filtering em Force Nearest (1): o padrao (0) deixa o jogo filtrar
  # as texturas, que no tubo saem borradas. O Flycast grava o 0 ao fechar,
  # entao num emu.cfg de antes vale uma vez so (a marca em /var/lib); depois
  # a escolha e dele.
  if [[ ! -e $root/var/lib/fliperos/flycast-texture-nearest ]]; then
    if ! grep -qE '^rend\.TextureFiltering = [12]' "$home/.config/flycast/emu.cfg"; then
      bash "$src/config/fliperos-ini-set" "$home/.config/flycast/emu.cfg" config rend.TextureFiltering 1
    fi
    mkdir -p "$root/var/lib/fliperos" && : > "$root/var/lib/fliperos/flycast-texture-nearest"
  fi
  # A BIOS em ~/bios/dc (fliperos-roms), tambem num emu.cfg de antes dela.
  if ! grep -q '^Dreamcast.BiosPath' "$home/.config/flycast/emu.cfg"; then
    bash "$src/config/fliperos-ini-set" "$home/.config/flycast/emu.cfg" config Dreamcast.BiosPath /home/fliperos/bios/dc
  fi
  # As pastas dos arcades do Flycast (~/roms/naomi, naomi2, atomiswave, do
  # MAME ROM Cleaner) na lista de jogos dele, junto das que ja estao la.
  for dir in naomi naomi2 atomiswave; do
    grep -qE "^Dreamcast\.ContentPath = .*/home/fliperos/roms/$dir(;|\$)" "$home/.config/flycast/emu.cfg" ||
      sed -i -E "s|^(Dreamcast\.ContentPath = .*[^;[:space:]]);?[[:space:]]*\$|\1;/home/fliperos/roms/$dir|" \
        "$home/.config/flycast/emu.cfg"
  done
  chown -R 1000:1000 "$home/.config/flycast" 2> /dev/null || true
  # GroovyMAME: o que ele grava vai para ~/.mame (config/mame.ini). Antes ia
  # para a pasta de onde ele era aberto (a home, pelo menu): cfg, nvram e
  # companhia mudam para la, sem sobrescrever. O ~/snap fica: no Ubuntu e do
  # snapd.
  mkdir -p "$home/.mame"
  # Com as duas (um mame.ini de pastas relativas gravou na home depois),
  # cada arquivo fica na versao mais nova: e o mesmo arquivo do MAME, e o da
  # home costuma ser o do ultimo jogo.
  mame_merge() {
    local from=$1 to=$2 item
    for item in "$from"/* "$from"/.[!.]*; do
      [[ -e $item || -L $item ]] || continue
      if [[ ! -e $to/${item##*/} && ! -L $to/${item##*/} ]]; then
        mv "$item" "$to/"
      elif [[ -d $item && ! -L $item && -d $to/${item##*/} ]]; then
        mame_merge "$item" "$to/${item##*/}"
      elif [[ -f $item && -f $to/${item##*/} ]]; then
        if [[ $item -nt $to/${item##*/} ]]; then
          mv -f "$item" "$to/${item##*/}"
        else
          rm -f "$item"
        fi
      fi
    done
    rmdir "$from" 2> /dev/null || true
  }
  # A nvram nao entra: ~/nvram e a pasta dela (config/fliperos-roms), e o
  # ~/.mame/nvram e um link para dentro dela. Juntar as duas apagava tudo.
  for dir in cfg sta inp diff comments hiscore; do
    if [[ -d $home/$dir && ! -L $home/$dir && ! -e $home/.mame/$dir ]]; then
      mv "$home/$dir" "$home/.mame/$dir"
    elif [[ -d $home/$dir && ! -L $home/$dir && -d $home/.mame/$dir ]]; then
      mame_merge "$home/$dir" "$home/.mame/$dir"
    fi
  done
  chown -R 1000:1000 "$home/.mame" 2> /dev/null || true
  # Sem MOTD nem "Last login" entre o Plymouth e o setup/frontend.
  : > "$home/.hushlogin"
  # LXDE como o do GroovyArcade (ver config/lxde), com o papel de parede da
  # imagem esticado na tela (o CRT e 4:3 em qualquer modo).
  install -Dm644 "$src/config/wallpaper.jpg" "$root/usr/share/fliperos/wallpaper.jpg"
  mkdir -p "$home/.config"
  cp -r "$src/config/lxde/." "$home/.config/"
  # No desktop, o atalho da pasta pessoal (roms, bios, media, config).
  [[ -d $home/Desktop ]] || install -d -o 1000 -g 1000 "$home/Desktop"
  install -m755 -o 1000 -g 1000 "$src/config/fliperos-home.desktop" "$home/Desktop/home.desktop"
  # E o da App Store (o mesmo do menu e do painel).
  install -m755 -o 1000 -g 1000 "$src/config/applications/org.gnome.Software.desktop" \
    "$home/Desktop/app-store.desktop"
  # E o do Desktop Resolution (o mesmo de Preferencias no menu).
  install -m755 -o 1000 -g 1000 "$src/config/applications/fliperos-resolution.desktop" \
    "$home/Desktop/desktop-resolution.desktop"
  # Layouts do Attract-Mode Plus (config/attractplus-layouts): os de
  # ~/.attract/layouts valem antes dos de /usr/share/attractplus de mesmo nome.
  mkdir -p "$home/.attract/layouts"
  for layout in "$src"/config/attractplus-layouts/*/; do
    layout=$(basename "$layout")
    rm -rf "$home/.attract/layouts/$layout"
    cp -r "$src/config/attractplus-layouts/$layout" "$home/.attract/layouts/$layout"
    chown -R 1000:1000 "$home/.attract/layouts/$layout" 2> /dev/null || true
  done
  chown 1000:1000 "$home/.attract" "$home/.attract/layouts" 2> /dev/null || true
  # Janelas e menus do Openbox no tema Dracula (fliperos-dracula.sh): o
  # openbox-lxde le ~/.config/openbox/lxde-rc.xml, que nasce da copia do
  # padrao do sistema; so o nome do tema muda, e a janela do Desktop
  # Resolution abre maximizada (o Openbox a reajusta a cada troca de modo).
  # O do LXDE e do openbox-lxde-session; o do openbox puro fica de reserva.
  for rc in etc/xdg/openbox/LXDE/rc.xml etc/xdg/openbox/rc.xml; do
    [[ -f "$root/$rc" ]] || continue
    mkdir -p "$home/.config/openbox"
    sed -e '/<theme>/,/<\/theme>/ s|<name>[^<]*</name>|<name>Dracula</name>|' \
      -e 's|</applications>|  <application title="Desktop Resolution"><maximized>yes</maximized></application>\n</applications>|' \
      "$root/$rc" > "$home/.config/openbox/lxde-rc.xml"
    break
  done
  chown -R 1000:1000 "$home/.zprofile" "$home/.bash_profile" "$home/.zshrc" "$home/.hushlogin" "$home/.config" 2> /dev/null || true
fi
# zsh como shell do usuario, se estiver na imagem (o root continua no bash).
if [[ -x "$root/usr/bin/zsh" ]]; then
  sed -i 's|^\(fliperos:.*:\)/bin/bash$|\1/usr/bin/zsh|' "$root/etc/passwd"
fi
# fliperos-setup sem senha tambem cobre o --session-start/--session-end que
# o fliperos-session chama em volta do launcher (governador da CPU), e o
# fliperos-online-tunnel, o WireGuard da party online do Matchmaker, e o
# fliperos-update, que o Matchmaker roda ao entrar (todos online jogam o update
# mais novo: goto latest). O 440 da vez anterior nao deixa um usuario comum
# reescrever (os testes): sai antes.
rm -f "$root/etc/sudoers.d/fliperos-setup"
cat > "$root/etc/sudoers.d/fliperos-setup" << 'EOF'
fliperos ALL=(root) NOPASSWD: /usr/local/bin/fliperos-setup, /usr/bin/setterm, /usr/bin/plymouth quit, /usr/local/sbin/fliperos-online-tunnel, /opt/fliperos/bin/fliperos-update
EOF
chmod 440 "$root/etc/sudoers.d/fliperos-setup"

# Splash ate o FliperOS ter o que mostrar: quem tira o Plymouth e o
# fliperos-tty1, logo antes do launcher, do menu ou do aviso de update. O
# plymouth-quit do Ubuntu o tirava ao liberar os logins, e o login e a
# espera da rede do update ficavam ~16 s com a tela preta. Ele passa a ser
# a rede de seguranca (tira o splash 90 s depois, se nada o tirou), e o
# plymouth-quit-wait nao espera mais: o getty do tty1 e ordenado depois dele.
mkdir -p "$root/etc/systemd/system/plymouth-quit.service.d" \
  "$root/etc/systemd/system/plymouth-quit-wait.service.d"
cat > "$root/etc/systemd/system/plymouth-quit.service.d/fliperos.conf" << 'EOF'
[Service]
Type=exec
ExecStart=
ExecStart=-/bin/sh -c 'sleep 90; exec /usr/bin/plymouth quit'
EOF
cat > "$root/etc/systemd/system/plymouth-quit-wait.service.d/fliperos.conf" << 'EOF'
[Service]
ExecStart=
ExecStart=/bin/true
EOF
rm -f "$root/etc/sudoers.d/fliperos-installer"

# MOTD: ao entrar no shell, como abrir o menu (config/fliperos-motd, chamado
# pelo ~/.zshrc, pelo ~/.bash_profile e pelo fliperos-menu). O aviso de uma
# linha de antes, no /etc/profile.d, saia no boot, antes do launcher.
install -Dm755 "$src/config/fliperos-motd" "$root/usr/local/bin/fliperos-motd"
rm -f "$root/etc/profile.d/fliperos.sh"
