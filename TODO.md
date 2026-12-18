# Pendências do FliperOS

O que já foi pedido e ainda não foi feito. Quando um item fica pronto, ele sai daqui e o que mudou vai para o [CHANGELOG](CHANGELOG.md).

## Frontend do FliperOS

É o padrão desde 2026-10-23 (c5bc185), e o que foi decidido no desenho está na wiki ([Frontends](docs/wiki/Frontends.md)). Falta conferir com o painel de verdade, segurando o direcional, a rolagem que acelera aos poucos e o modo letra.

- **Troca de sistema que volta ao mesmo (pedido de 2026-12-18):** apertando para os lados e voltando ao sistema em que já estava, a lista refaz a animação dos jogos entrando, mesmo sendo a mesma lista. Se o sistema que fica depois da troca é o de antes, a lista fica como estava, sem a animação.
- **Jogos de 1 jogador fora do online (pedido de 2026-12-18):** um jogo de um jogador só (o nplayers da lista) não aparece no Matchmaker, não ganha a luvinha no frontend, não abre conexão (party nem duel) e não gera avisos de outros jogando nem convites.

## Mídia física: CD, DVD e o leitor de cartuchos

Pedido de 2026-11-07. Os discos (a fileira PHYSICAL MEDIA, o cartão com PLAY / EMULATOR / RIP TO FOLDER e o Boot from media) estão feitos e testados só com imagens de disco e drives de mentira; nunca rodou um drive de verdade. Falta num gabinete com um drive:
- **Jogar do drive:** o DuckStation com `/dev/srN`, o PCSX2 com `-disc` e um core do RetroArch com `cdrom://driveN.cue` (o RetroArch do pacote tem de ter vindo com o `HAVE_CDROM`; o usuário precisa do grupo `cdrom`, que vale depois de reiniciar).
- **O rip:** um CD de PlayStation com o `cdrdao` e o `chdman`, um com faixas de áudio (PC Engine CD ou Sega CD), e um DVD de PS2.
- **O reconhecimento** em discos de verdade de cada console (Saturn, Sega CD, PC Engine CD, 3DO, Neo Geo CD, PC-FX).
- **OSCR (Open Source Cartridge Reader):** o patch do firmware (`patches/oscr`, compila nas duas variantes do HW5 com `tools/oscr-firmware.sh`) e a parte do frontend estão feitos, testados só com um OSCR de mentira num pseudo-terminal. Falta num OSCR de verdade: gravar o firmware, o `SCAN` a 3,3 V de cada slot (quais cartuchos de 5 V respondem assim), o `DUMP` de cada sistema sem o botão (algum menu do firmware pode ainda esperar), o `GET` a 1 Mbaud pelo CH340, e o save ao lado da ROM no RetroArch. A gravação pelo Setup > System > Cartridge reader (backup, `avrdude` pelo bootloader do Mega, a conferência e o Restore) só rodou com um `avrdude` de mentira.

## Vídeo: conferir no tubo

Os hacks de entrelaçado, a calibração de cor, as scanlines de 31 kHz e o monitor vertical foram vistos no CRT em 2026-11-13. Falta:
- **OSD:** o atalho do painel abriu a OSD no gabinete em 2026-11-13 (Direita + Start, escolhido em Frontend controls > OSD MENU; antes do 216ee7a o vigia recomeçava a cada meio segundo e segurar 1 s nunca completava). Falta a geometria num jogo do RetroArch (em KMS, só foi testada no frontend).
- **Atalhos do jogo (Frontend controls):** EXIT GAME e EMULATOR MENU segurados no painel de verdade, e o Esc do menu do PCSX2, do PCSX2x6 e do DuckStation (sem jogo nem BIOS no gabinete, não testados). Os outros menus foram abertos por teclado virtual (RetroArch, GroovyMAME, Flycast, SM2-Emu).
- **Troca de tela pelo cabo (Video Setup > Screen Switch, `lib/screens.sh`):** só testada com bash e o cabo simulado. No gabinete (amdgpu sem DC, só o tubo) o EDID trocado com o sistema ligado entrou na lista e o DDC do tubo voltou vazio, mas o EDID ficou guardado depois de um `detect` (por isso a volta ao tubo no mesmo boot reinicia). Falta, com um monitor de 31 kHz ou um plasma de verdade: o boot do tubo com o modo no EDID (`fliperos-screen.bin`), o plasma pegando 640x480 no frontend, no X e num jogo do GroovyMAME e do RetroArch sem reiniciar, o vigia cortando o sinal ao tirar o cabo dele, e uma placa com DC e uma Intel.

## GroovyMAME no KMS

É o padrão desde 2026-11-05 (144835f), com o SDL2 do pacote `fliperos-sdl2-kms`; no gabinete, sf2 e kof98 abriram no modo de cada jogo. Falta:
- **Vários monitores com os jogos de várias telas:** hoje esse caso fica no X (`config/fliperos-groovymame`, `use_kms`). Para ir ao KMS: o `fliperos-kms-run` não desligar os monitores extras para o GroovyMAME (ele chama `fliperos-setup --outputs main`), o `-screenN` de cada tela vir dos conectores do DRM em vez da ordem do `xrandr`, e conferir se o Switchres troca o modo no conector certo de cada tela (o comentário do `custom_video_drmkms.cpp` diz que ele pode voltar ao primeiro conector). Precisa de um gabinete com dois monitores ligados.
- **Conferir no KMS:** um jogo escolhido na interface do MAME (no X era aí o bug da velocidade, do emusync), um jogo de 480i, um jogo que troca de resolução no meio, a pistola de luz e as placas Intel e NVIDIA. Se algum falhar, `groovymame_video=x11` no `fliperos.conf` volta ao X.
- **Instalações só atualizadas pela rede** ficam no X: o pacote vem no repositório da ISO, que a atualização não traz.

## Todos os emuladores atualizáveis

Pedido de 2026-11-06: cada emulador que vem na imagem chega pelos updates (um pacote do FliperOS, release `packages` + `updates/packages.list`) e tem, no Setup > Emulators & Games, a opção do mais novo do projeto com os nossos patches e a volta ao pacote (`fliperos-emulators edge`, 9b3bdeb).
- **Flycast, RetroArch, Dolphin:** pacotes (updates 43, 47 e o 0.21) com a opção do mais novo (9b3bdeb, 04aacb0; o Dolphin pela tag estável). Falta rodar a opção num gabinete.
- **GroovyMAME, Supermodel, OpenBOR, PCSX2 e Gum:** pacotes feitos e publicados (b926e6e, 97519cf), os quatro emuladores com a opção do mais novo. Estão como `installed` na `updates/packages.list` (um pacote novo entra assim: nenhum gabinete o ganha). Falta testar cada um num gabinete; depois, `always` e um update.
- **PCSX2x6:** virar pacote depois que o trabalho dele assentar.
- **Kernel:** `KERNEL_BUILD=2` (97519cf): vira `6.18.54-15khz.2`, um pacote novo ao lado do antigo (o Limine guarda o anterior). Falta compilar, publicar (`tools/publish-packages.sh` pega o `output/kernel`) e testar o boot num gabinete antes de `always`.

## Placas de vídeo

- **Driver da NVIDIA:** o que se mediu numa GTX 980 Ti com o driver 580 (2026-10-26) ainda não entrou no Setup:
  - o KMS dele (`nvidia-drm`) só aceita os modos progressivos do EDID, e um EDID só com 1280x480i deixa o boot preto. Com esse driver, o boot precisa de um EDID com modos progressivos (1280x240 e 640x240 funcionaram);
  - o `xorg.conf` só ganha a seção `Driver "nvidia"` com o `ModeValidation` quando há um modeline ou outra tela (`fliperos-setup/lib/xorg.sh`). Subindo pelo EDID, o X fica sem ela, e é ela que deixa passar os modos de 15 kHz.
- **Card firmware (ATOM-15):** a gravação de verdade nunca rodou numa placa, só com um `amdvbflash` falso nos testes. Precisa de uma placa AMD de reserva, sem ATOM-15, e do `amdvbflash` em `~/vbios`. Também nunca foram comparadas com o `atom-15.exe` as opções Avivo/DCE8, 25 e 31 kHz, o sync composto e a mudança do GOP.

## Jogos em rede: link e net play

O link e o net play pelo frontend entraram na 0.19; depois, o net play ganhou todo core do RetroArch marcado "deterministic", o GGPO do Flycast e o Dolphin (com o patch próprio). Falta:
- **Duas pessoas jogando de verdade:** uma corrida inteira em link e um crédito inteiro em net play. Até aqui, as telas e as entradas de cada lado foram conferidas com teclas por script e controles virtuais.
- **Net play com outro core além do FBNeo:** os outros aparecem no frontend, mas nenhum foi jogado entre duas máquinas.
- **Party do RetroArch sem espera:** quem abre já entra no jogo e os outros entram com ele rodando (o aviso "NOME IS PLAYING", com o sininho). Testado só no loopback e nas telas desenhadas; falta entre dois gabinetes, vendo o RetroArch do anfitrião aceitar quem chega com o jogo andando.
- **GGPO de até quatro (patch 0002 do Flycast):** provado com três Flycast num PC (Isuka 2+1+1, cada ficha na porta certa) e entre o gabinete e o PC (2026-11-06: a party do frontend, as portas de cada plano certas; travadas curtas e leves, provavelmente do lado do PC, Flycast em Docker com vídeo por software atrás de uma ponte UDP). Falta entre dois gabinetes no cabo, para ver se as travadas somem. Patches 0003 a 0005 testados em 2026-11-07 entre o gabinete e o PC com jogadores por script (seis sessões, wiki Linked-cabinets): a party travada (atraso 1, previsão ≤ 2) ficou a 1 quadro, sem esperas e com menos engasgos. Sobra um quadro de ≥34 ms na maioria dos segundos em todas as configurações (o laço de emulação do Flycast, não a rede); falta ver no CRT se ele aparece, e testar entre dois gabinetes. No gabinete do dono o binário foi posto à mão (o original em `/usr/local/bin/flycast.orig`); o pacote `fliperos-flycast` ainda não foi publicado com o patch: depois do teste, subir `PKG_REVISION` para 1fliperos2, publicar o .deb (`tools/publish-packages.sh`) e um update. Até lá os outros gabinetes ficam no GGPO de dois.
- **GGPO do Flycast:** nenhuma partida foi aberta pelo frontend ainda. Entre o gabinete e um PC com Windows, o lado do cliente não foi provado (dois Flycast do gabinete ligaram, numa rede de teste dentro da mesma máquina).
- **Initial D Ver. 3 e F355 Challenge:** o link entre dois Flycast começou numa máquina só, mas as telas não foram vistas, e os dois não estão na lista do frontend.
- **Dirt Devils em quatro** não ligou nos testes; o perfil dele diz dois.
- **Mais jogos em link**, cada um depois de testado em pares: os outros do Model 2 (o papel de cada máquina fica no menu de teste de cada jogo), Gunbuster, Model 1 e System 32.
- **Perguntas em aberto** do plano ([link-frontend-plan](docs/research/link-frontend-plan.md)): começar com menos máquinas que o máximo, duas festas do mesmo jogo, mandar as ROMs sem perguntar ao dono do outro gabinete, recusar sets de regiões diferentes.

## Matchmaker online

Pedido de 2026-11-27: duelos e parties pela internet num programa à parte do frontend (o FliperOS Matchmaker). A fase 0, as telas e as decisões, está em [matchmaker-plan](docs/research/matchmaker-plan.md). Falta construir, nesta ordem:
- **Fase 1:** o servidor está no ar (`wss://fliperos-matchmaker.juniorter.in/ws`: identidade `APELIDO#xxxx`, presença, salas e a ficha assinada). O Matchmaker só de leitura existe (`gui/fliperos-matchmaker`, em Setup > Games > Frontend): confere a internet e o servidor ao abrir, as páginas por emulador com o ONLINE NOW, o lobby de cada jogo. Testado só no Docker (prints de `tools/matchmaker/shots.py`). Falta abrir num gabinete, com o servidor de verdade, e publicar o update que leva os arquivos novos.
- **Fase 2:** o túnel WireGuard da party (direto, ou pelo relay da Cloudflare só quando não há outro caminho) e a party da rede local dentro dele estão feitos (`gui/fetunnel.py`, `gui/fenat.py`, `gui/mmparty.py`, `config/fliperos-online-tunnel`). Testados no laboratório de NAT (`tools/matchmaker/natlab`) e entre o gabinete e o PC, direto e pelo relay. Quem entra sem o jogo o copia só pelo caminho direto, sem sobrescrever nada do acervo. Uma party de verdade, aberta pela tela do gabinete com o PC do outro lado, já abriu o jogo em sincronia e voltou. Falta o update com o `wireguard-tools`, o ajudante e a linha do sudo (o Matchmaker continua escondido).
- **Fase 3:** feita (2026-12-02). Os favoritos com placar (o detector do Fightcade) viram cartas de duelo no FT escolhido (0 é o FREE PLAY, sem fim). As cartas sobem da fileira DUEL embaixo da tira, na ordem favoritos, semelhantes (a conta do Arcadeflow) e ping, com o selo NEW; um punho chega como aviso (DUEL ou LATER). DUEL e FT são a mesma party de dois, e o QUICK JOIN entra na de menor ping. Depois do jogo, o `fliperos-versus tally` dos dois gabinetes vai ao servidor, que só conta o que os dois disserem igual; a tela do resultado tem o REMATCH com os lados trocados. Testado no gabinete contra um gabinete virtual, com o lockstep em sincronia. Falta uma partida de verdade, com lutas, entre dois gabinetes (o resultado contado no recorde), e o update: só quando o Matchmaker estiver pronto.
- **Backup na nuvem:** feito (2026-12-02). O `online.key` não sobe mais em claro; sobe o `online.fpo`, o segredo cifrado (AES-256-GCM) com a chave do PIN de 6 algarismos (scrypt, 128 MiB por tentativa). PIN em Tab > MATCHMAKER OPTIONS > BACKUP PIN; num gabinete reinstalado, o Matchmaker pede o PIN antes de criar um jogador novo. Testado no gabinete.
- **Fase 4 (FairPlay v1):** feito (2026-12-02). O resultado só conta com o mesmo build dos dois lados (o binário do emulador e o plugin do placar) e sem um quadro com duas somas do lockstep; no máximo 20 partidas por dia entre os mesmos dois; cada partida contada entra no livro encadeado e assinado (`GET /ledger`).
- **FairPlay v2:** feito (2026-12-02).
  - **Jogo travado no duelo:** o GroovyMAME roda sem truques (`-nocheat`, sem os plugins cheat e autofire, `-norewind`) e sem as teclas de salvar e carregar estado, pausa, avanço rápido e reset (o `default.cfg` da pasta da party). O RetroArch roda sem estados, rewind, avanço rápido, pausa e truques.
  - **Quem sai no meio perde:** quem sai de um FT no meio de uma série, sem estar na frente, perde a série. Quem fechou o jogo vem do log do lockstep ou da ordem dos relatórios; quem some sem relatório perde em 60 s.
  - **REPORT na tela do resultado:** CHEATING, LEFT ON PURPOSE ou OFFENSIVE NAME. Uma denúncia por dia a cada jogador, e só de quem jogou com você.
  - **Banimento com prazo:** a tela BANNED diz até quando, e quem é banido online cai em 15 s.
  - **Apelidos:** o filtro pega leet, letras repetidas e palavras inteiras, mais as palavras do admin. O admin também pode forçar um apelido.
  - **CLI do admin:** `python -m matchmaker.admin` no terminal do container no Coolify, com os comandos players, player, reports, close, ban, unban, bans, nick, words e ledger.
- ~~Fase 5: replays e espectadores~~ (fora do plano, a pedido: 2026-12-02).
- **Fase 6:** no lugar do Flycast Dojo, o Dreamcast online pelo GGPO do Flycast do sistema (feito em 2026-12-02, 6120be7). O GGPO do Flycast normal já aceitava o Dreamcast; só o FliperOS limitava. Na party, a memória do console e os VMUs partem dos de fábrica, e o VMU por jogo fica desligado. Não entraram o modo de treino do Dojo (decisão do usuário) nem replays e espectadores (fora por enquanto). Testado com o Soul Calibur (.cdi) entre o gabinete .241 e um Flycast no PC, pelo relay da Cloudflare: 150 s sem erro. Para passar da conferência do GGPO, a party fixa as portas (um controle e um VMU por jogador) e a região, o sistema de TV e a língua (951a394).
- **Fase 7:** rollback no GroovyMAME e no hbgroovymame. O do GroovyMAME está feito (2026-12-03: 3b60ad4, 4c31749 e 60a3cec, `packaging/patches/groovymame/0002-rollback.patch`).
  - **Som:** no gabinete, com o rollback, o som ficou bom (como no lockstep) depois de 60a3cec; as somas do FairPlay deixam de fora o estado do som.
  - **Como funciona:** online, ninguém espera o quadro do outro. O estado de cada quadro fica em memória, e o GroovyMAME volta e refaz os quadros quando o controle de verdade chega.
  - **Testes:**
    - synctest: 17.892 quadros sem diferença;
    - duas máquinas no PC com 80 ms de ping: 119 de 119 somas iguais;
    - no gabinete .241 contra o PC pelo relay: duas partidas com todas as somas iguais.
  - **Custo no i7-870:** 2,7 ms por quadro refeito, no pior caso (botões aleatórios a cada quadro).
  - **Falta:**
    - os pacotes do GroovyMAME e do hbgroovymame com o rollback (saem no próximo build dos pacotes). O hbgroovymame aplica o mesmo 0002, mais a sua versão da correção do Z80 (`hbgroovymame/0004`), e ainda não foi compilado nem testado;
    - um duelo entre dois gabinetes de verdade;
    - ficar de olho numa partida que se separou uma vez no quadro ~330 e não se repetiu.
  - **Placar:** o plugin fliperos-versus vê os quadros refeitos, mas conta certo, porque a vitória pede 30 quadros seguidos e o rollback refaz no máximo 8. Em 10 minutos com o plugin nas duas máquinas e ~2.000 voltas em cada, as duas anotaram a mesma sequência de vitórias.

## Wine e jogos custom: conferir no gabinete

- **Jogos custom num monitor de 31 kHz** (2026-11-30): o 240p e o 240p hack viram 640x480, um modo com mais linhas que o monitor (1024x768 a 31 kHz vira 1024x480) ganha a tela do tamanho pedido reduzida no modo (`--fit` do `fliperos-x11-client`, pelo modo que o `xrandr` diz), e a super resolução só alarga o que fica abaixo do dotclock mínimo. Os números são os do Switchres 2.2.1 num container, e o passo do `--fit` foi testado com um `xrandr` falso. Falta num monitor de 31 kHz (ou VGA): um jogo do Windows em 240p, um em 240p hack (MUGEN) e um em 1024x768, com e sem uma placa de super resolução, e o 16:9 crop; no tubo de 15 kHz, conferir que o 240p hack segue igual.

Feito em 2026-11-07 e testado só no Docker:
- **Filtro de flicker e OSD nos jogos do Wine:** a camada de 32 bits (compilada pelo Extras junto com o Wine) e o nome próprio de cada jogo custom (`--app custom_<grupo>_<nome>`, com linha em Interlaced hacks). A camada compila em 32 bits, e o carregador pula a da outra arquitetura (Docker noble), mas nenhum jogo do Wine rodou com ela. A camada do Vulkan de 32 bits (DXVK) passou no teste com o lavapipe de 32 bits (`ARCH=i386 tools/vkfps-test.sh`). Falta abrir no gabinete um jogo de 32 bits do Wine em 640x480i, um em OpenGL e um em DXVK, e ver a OSD com a linha do filtro.
- **Pastas de jogo em squashfs** (Custom games > Pack a game folder): empacotar, montar, gravar por cima, desmontar e desempacotar foram testados num container com a home em tmpfs, com lz4 (o kernel do WSL não tem o zstd do squashfs; o do FliperOS tem). Falta num gabinete: um jogo do Wine empacotado abrindo, o serviço montando no boot e o compartilhamento de rede com a pasta montada.
- **Pacotes de jogo custom** (`JOGO.fliperos-customgame.zip`, 2026-11-14): criar, instalar, os azulejos e o executor foram testados no Docker. Falta num gabinete:
  - um pacote feito no assistente e instalado em outro gabinete;
  - o jogo aberto pelo frontend (antes os custom davam "CANNOT OPEN THIS GAME") e pelo painel web;
  - o duplo clique num `.fliperos-customgame.zip` no desktop (2026-11-25, `fliperos-setup --install-package`, tipo `application/x-fliperos-customgame`): a lógica e as bases (mime, desktop) foram testadas no Docker, mas o PCManFM nunca abriu um. Ver numa máquina com o update: o duplo clique abre a janela do Setup (e não o gerenciador de zip), um nome com espaço e parênteses chega inteiro, vários zips escolhidos abrem uma janela só, e o `Abrir com` ainda lista o gerenciador de zip.
- **Controller configuration** (OSD dos jogos custom): o teclado foi conferido em imagem (320x240, 256x224, vertical) e o `gamekeys` pelo socket, sem controle de verdade. Falta:
  - no tubo, ler as teclas;
  - com o painel, capturar um botão e o jogo receber a tecla;
  - um controle lido pelo HIDAPI calado com a OSD aberta;
  - um painel que se diz teclado (I-PAC): o jogo recebe a tecla nova e também a original;
  - um jogo custom sem `.key` abrindo a OSD sozinha no teclado 2 s depois de aparecer (uma vez por jogo aberto), e o Save vazio parando de perguntar.
- **PortProton**: a instalação sem janelas (scripts fixos, primeiro download num Xvfb, o curl por https) e o `.ppdb` deram certo num container Ubuntu 24.04 (~3 GB). Nenhum jogo abriu ainda. Falta:
  - instalar pelo Setup num gabinete;
  - abrir um `.exe` de verdade em 640x240 e 480i;
  - ver se o filtro e a OSD entram no runtime dele (`PW_USE_RUNTIME=1`, bubblewrap). Se não entrarem, gravar `PW_USE_RUNTIME=0` no `.ppdb` gerado;
  - ver se alguma janela do yad aparece no meio do jogo.
- **Wine Staging** (Extras): o repositório e os pacotes foram conferidos (`winehq-staging` 11.21 para o noble, chave D43F...672F), mas a instalação nunca rodou. Falta instalar num gabinete que já tem o Wine do Ubuntu (a troca pelo apt) e abrir o Fightcade (FBNeo, SNES9x, FBA) com ele.

## Painel web e API REST (fase 5)

As fases 5a (leitura), 5b (controle) e 5c (a tela ao vivo e o marquee para o OBS, com som desde o update 27) estão feitas e rodam no gabinete, em http://fliperos.local:8081. Falta:
- **Trackball pelo celular:** pronto, mas desligado desde 2026-10-17, a pedido. O cartão está escondido e `FLIPEROS_WEB_TRACKBALL=1` no serviço liga de novo.
- **A carga da tela ao vivo com um jogo pesado aberto** (o serviço roda com Nice=10).
- **Remote play:** ficou para depois, a pedido. Seria um controle virtual alimentado pelo navegador.
- **O Setup inteiro no painel e os jogos custom por ele** (Sistema > Setup): testados no Docker (o Setup de verdade nos testes, a página no Chromium sem tela). Falta num gabinete:
  - "Abrir no gabinete" de uma tela de vídeo (a Geometria) e de uma de controle (o Button mapping), voltando ao frontend no fim;
  - a tabela com uma pasta de jogo do Windows e uma do Linux copiadas para `~/games` e compactadas, abrindo pelo frontend;
  - Importar de uma pasta num disco USB, e Colar de uma planilha copiada do Google Planilhas no celular;
  - uma pasta com a estrutura do pacote (o zip aberto: `JOGO/`, `JOGO.jpg`, `JOGO.mp4`, `JOGO.key`, `JOGO.ppdb`...) preenchendo a linha sozinha, com a miniatura da imagem, e o Create package do Setup pulando o `.exe` e o Wine com o `JOGO.cfg`;
  - Apagar o grupo (painel e Setup) com um jogo instalado de um pacote, mantendo e apagando as pastas, e um jogo aberto segurando a pasta (o Retry);
  - as areas Install games / Create package no Setup e as abas do painel, com zips de verdade em `~/roms/custom-packages` (os de antes movidos pelo update), os cartoes com video tocando no celular, e a pergunta de apagar o pacote;
  - o Testar do Criar pacote com um jogo do Windows (PortProton demorando) e um do Linux, o aviso das teclas e o `.key` do teste indo no pacote;
  - o submenu Games > Custom games do LXDE abrindo um jogo e voltando ao desktop;
  - Bluetooth (procurar e parear pelo painel), Quirks e Pastas mudados de longe.
- **Jogos custom numa página só no painel** (2026-11-18: Jogos juntou Instalar pacotes; Criar pacote ganhou os vários de uma vez): testado no Docker (os testes, o Setup de verdade, a página no Chromium sem tela), nunca num gabinete. Falta:
  - enviar um zip grande (centenas de MB) e ele se instalar sozinho no grupo, com a barra andando no alto da página, e "Apagar o pacote depois de instalar" tirando o zip;
  - editar um jogo do Windows instalado (o `.exe` numa lista da pasta montada em squashfs, o runner, o mapa do controle apagado ou "joystick") e baixar o pacote: o zip tem de levar as mudanças e o `.key` feito na OSD; sem mudar nada, o Baixar não refaz o zip (`fliperos-customgame synced`);
  - o download do navegador começando sozinho depois da tarefa do pack (um clique sintético: o Safari do iPhone pode recusar);
  - Criar vários pacotes de uma pasta com uma subpasta por jogo (a tabela virando cartões ao lado do menu do Setup) e a pergunta de instalar no fim;
  - o robô do Telegram (`tools/telegram-customgame.py`): nunca falou com o Telegram de verdade. Falta o `GITHUB_TOKEN` no Worker, os secrets (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`) e conferir com um zip real no grupo, sobretudo a leitura por pedaços do MTProto (Telethon, `iter_download`) de um pacote de ~500 MB.

## Bugs

- **Atalhos de teclado do RetroArch não funcionam no master de 2026-10-12.** Num jogo o teclado chega ao core (as setas movem), mas nenhum atalho funciona (Esc, F1, F2). Isso acontece com linuxraw e com udev, mesmo com um `retroarch.cfg` vazio. O master está no meio da reescrita da entrada (teclado por jogador, `input_hotkey_follows_player1`, `input_hotkey_port_seen`). Não foi conferido de novo: o build da ISO ainda pega o master do dia (`git clone --depth=1`). Opções:
  - **(a)** achar por bisect o commit que quebrou e fixar um commit do master anterior a ele (mantém o motor de modelines do CRT dentro do RetroArch);
  - **(b)** a versão estável v1.22.2, que usa a libswitchres no lugar desse motor (validar o 15 kHz de novo);
  - **(c)** esperar.

  Enquanto isso: Start+Select no painel abre o menu (fora do frontend do FliperOS; aberto por ele, o menu é o atalho EMULATOR MENU e o Start+Select fica desligado), e de lá dá para usar Quit. Em 2026-11-13, no commit fixado hoje (7d2e953), o F1 injetado por uinput abriu e fechou o Quick Menu no gabinete (é por ele que sai o EMULATOR MENU do frontend); Esc e F2 ainda não foram conferidos.
- **RetroArch não fecha com Esc quando aberto pelo "jogo direto do boot"** (PS1, MAME 2010). SM2-Emu, GroovyMAME e Supermodel fecham. Provavelmente é o mesmo bug dos atalhos.
- **Menu embaralhado uma vez** depois de sair de um jogo pelo botão de desligar. Não reproduzido; o log mostra a interface gráfica aberta normalmente.

## Downloader

- **Um filtro de torrent por vez.** Aplicar o filtro de outro emulador enquanto um download ainda corre desmarca os arquivos pendentes do anterior, e salvar um filtro novo substitui o que estava salvo. Falta um filtro por emulador. Desde a2d67bb, a limpeza só mexe nas pastas do filtro atual, então trocar de emulador não apaga mais os jogos do outro.

## Placar versus entre dois gabinetes

A fase 1 (as saídas dos jogos) está feita. O placar já lê vitórias e personagens pelos detectores do Fightcade, mas ainda não foi visto num display de LED de verdade.
- **Fase 2:** os pontos ao vivo dependem de `config/versus-games.conf`, que está vazio. É preciso descobrir os endereços de memória de cada jogo.
- **Fase 3:** o netplay na rede local já está no frontend (ver "Jogos em rede" acima), só pelo cabo de rede, com a presença por broadcast UDP em vez de mDNS. Falta ligar o placar versus a ele.
- **Fase 4:** um PC com dois monitores (GroovyMAME `-numscreens 2` para jogos de uma tela).

## HUD do ZeDMD por estilo de jogo

Hoje o ZeDMD mostra arte, texto e o placar de luta (`versus_frame` em `config/fliperos-dmd`). Vidas, munição e recoil do Model 2 já saem pela porta 8000, mas ninguém os desenha. Falta um layout por estilo e um estado de entrada normalizado. Decidido: layouts e contrato primeiro, leitores depois.
- **Estilos (128x32):** `fighter` (nomes e personagens, barra de vida, vitórias, pontos), `lightgun` (vidas, pente em barras, créditos), `racing` (posição, volta, tempo, velocidade), `shmup` (pontos, vidas, bombas, power, stage), `platform`, `puzzle`, `sports` e `generic` (placar e créditos, o padrão). O estilo vem do gênero do `catver.ini` e da família `lightgun` (`annotate()` em `config/fliperos-romclean`).
- **Telas de evento por cima do HUD:** INSERT COIN piscando, ficha entrou (CREDIT +1), contador de CONTINUE (9 a 0 com barra), ganhou, perdeu, game over e hi-score.
- **Entrada:** o arquivo `$XDG_RUNTIME_DIR/fliperos-hud`, em `chave=valor` como o `fliperos-marquee`. Os nomes seguem o vocabulário do SM2-Emu em minúsculas: `style`, `state` (attract/play/continue/over), `credits`, `stage`, `time`, `hi`, `p1_`/`p2_` + `score life life_max lives ammo ammo_max bombs power combo wins rounds char name`, e os de cada estilo (`speed lap laps pos pos_of round level lines next`). Eventos: `event` (coin/start/win/lose/continue/gameover/hiscore), `event_side`, `event_seq` (repete o mesmo evento) e `continue` (segundos restantes). Ausente = omitido; inválido ou desconhecido = ignorado; `style` desconhecido = `generic`.
- **Eventos que o próprio `hud` deduz:** `credits` subiu → ficha; `wins` subiu → ganhou ou perdeu (em rede, "YOU" ou "RIVAL" pelo `versus_side`); `life` zerou → perdeu; `lives` zerou → game over. Um `event` explícito vence o deduzido.
- **Código:** em `config/fliperos-dmd` (Pillow, DMDStream RGB24 128x32): fonte bitmap 5x7 própria (referência: `GLYPHS` em `website/src/components/LedMatrix.tsx`), leitura tolerante do arquivo, uma função de layout por estilo, subcomando `hud` (relê o arquivo só quando muda, ~10 fps), `hud --demo ESTILO`, `hud --demo-events` e `hud --sheet SAIDA.png` (folha de prévia em 4x). Testes em `ZeDMDTests` (imagem `fliperos-tests-pil`).
- **Fontes que já existem:** o `config/fliperos-versus` já reúne Fightcade (detectores `.inf`), GroovyMAME (plugin, `fliperos-versus.feed`), RetroArch/FBNeo (UDP 55355) e Model 2 (`P1_Wins`) em `wins1/wins2/score1/score2/char1/char2`. Falta só gravar também o arquivo do HUD (`style=fighter`): a luta fica pronta de ponta a ponta sem leitor novo.
- **Sem fonte hoje:** vidas, munição, recoil e créditos fora do Model 2 (precisa de um leitor genérico da porta 8000, que só abre com HOTR, QMamehook ou LEDSpicer, ver `fliperos-x11-run`) e o **contador de continue** (precisa do endereço de memória de cada jogo na `versus-games.conf` ou de uma saída do jogo). Corrida, shmup, plataforma, puzzle e esportes também dependem dos endereços de cada jogo (fase 2 do versus).
- Nunca visto num LED de verdade.

## Site

- **Prints a refazer:** os de `gui/` são de 2026-10-15 e os de `frontend/` de 2026-10-24, antes das mudanças das últimas versões. Faltam `gui/video-driver`, `gui/unsupported`, `gui/lab` e `frontend/options`, que hoje aparecem como cartões só de texto.
- **Vídeo de apresentação:** a cena do primeiro boot ainda é a pergunta antiga (o que abrir ao ligar), não o assistente de primeiro boot da 0.15.

## Modo Tour/Welcome (fase 4)

**Adiado em 2026-10-16; talvez nem seja feito.** Seria uma tela animada na interface gráfica que apresentaria o menu, os botões e as seções, oferecida no primeiro boot e no Setup.
