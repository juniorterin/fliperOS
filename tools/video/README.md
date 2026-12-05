# Vídeo de apresentação

O vídeo que mostra o uso do FliperOS: instalação, primeiro boot, Setup, downloads, frontend e o painel web num tablet ao lado do tubo de verdade. São 1920x1080 a 30 fps, sem som, com legenda dupla (português em cima, inglês embaixo).

Tudo roda em Docker. O comando é `tools/video/render.sh`, e a saída fica em `.shots/video/out`:

- `fliperos-apresentacao.mp4`: o vídeo com a legenda gravada na imagem;
- `fliperos-apresentacao-sem-legenda.mp4`: o mesmo vídeo, sem legenda;
- `fliperos-apresentacao.pt-BR.srt` e `fliperos-apresentacao.en.srt`: as legendas para o YouTube.

## Do zero

```sh
sh tools/video/render.sh all 192.168.1.155
```

Ou etapa por etapa:

| Etapa | O que faz | Precisa do gabinete |
| --- | --- | --- |
| `images` | Cria as imagens `fliperos-guitest`, `fliperos-video` e `fliperos-video-web` | não |
| `library IP` | Copia do gabinete a biblioteca de amostra do frontend: jogos conhecidos com tela, capa, logo, marquee, vídeo e informação (~750 MB, em `.shots/video/demo.tar`) | sim |
| `scenes [CENA]` | Grava as cenas do CRT em `.shots/video/clips` (todas, ou só a cena dada) | não |
| `web IP` | Grava o painel web no tablet e, ao mesmo tempo, a tela do gabinete | sim |
| `gifs [CENA]` | Grava as animações do site que não são o painel (`tools/video/gifs/`): hoje o modo comercial, com duas fichas | não |
| `gifs-live IP` | Grava o painel web no desktop com o Street Fighter II rodando e os botões sendo apertados, e corta as animações do site | sim |
| `compose [TRECHO]` | Monta o vídeo (ou só um trecho, para conferir) | não |

Mudou só um texto? Basta rodar `compose` de novo. Mudou uma cena? Rode `scenes NOME` e depois `compose`.

## Onde está cada coisa

- **`script.py`** é o roteiro do vídeo:
  - `CARDS`: os cartões de abertura, de capítulo e de fim;
  - `SUBS`: as legendas de cada trecho, em PT e EN, com o tempo contado do começo do trecho;
  - `PLAN`: a ordem dos trechos e a duração de cada cartão;
  - `CLIPS`: a gravação de cada cena.
- **`scenes/`** tem uma cena por arquivo:
  - as do Setup (`def script(R)`) são telas de `fliperos-setup/gui`. Elas são gravadas em tempo virtual por `gui_rec.py`, com `R.push`, `R.key`, `R.type`, `R.wait`, `R.boot`...;
  - as do frontend (`TIMELINE`) são o `fliperos-frontend` de verdade, com a biblioteca de amostra e os vídeos dos jogos. Elas são gravadas em tempo real por `fe_rec.py`; cada linha é `(segundo, tecla)`.
- **`web_rec.py`** é o roteiro do painel web: o que o "dedo" toca e quando.
- **`compose.py`** cuida do visual: o fundo, as molduras do CRT e do tablet, as scanlines, os cartões e o estilo das legendas.

## A etapa `web`

Ela mexe no gabinete, então:

- deixe o gabinete no frontend, sem jogo aberto;
- tenha o `sf2.zip` em `~/roms/mame`.

Durante a gravação, o painel:

1. abre o Street Fighter II no gabinete;
2. leva a saturação a 0 e a 190, e depois a devolve ao valor de antes;
3. abre o terminal;
4. fecha o jogo.

A tela do gabinete é gravada no próprio gabinete, a partir da tela ao vivo do painel (go2rtc), por 190 s. Depois, `sync.py` alinha o tubo com o tablet pela abertura do SF2, que aparece nos dois.

## As animações do painel web para o site

`sh tools/video/render.sh gifs-live IP` grava `web-library`, `web-frontend`, `web-live`, `web-controller` e `web-settings` em `.shots/video/gifs`, prontas para `website/public/screenshots/anim`. Mexe no gabinete como a etapa `web`: abre o SF2 pelo painel, fecha no fim e deixa a saturação como estava.

Quem aperta os botões é o `vpad.py`, que roda no gabinete e cria um Xbox 360 virtual (uinput) por controle do Button mapping, com o mesmo VID/PID e os mesmos eixos de um xpad de verdade. O SDL numera os controles na ordem em que aparecem e o mapa fala em 0 e 1, então o `pads.sh` solta os Xbox 360 de verdade do driver `xpad` enquanto grava, e o `render.sh` os religa no fim, mesmo se a gravação falhar. O `fliperos-buttons watch` (o controle do OBS), a página do gabinete e o MAME enxergam os controles virtuais como os do painel de verdade.

- **`web_gifs.py`** é o roteiro: biblioteca (busca e Jogar), a página do gabinete, Ao vivo, o controle do OBS, os ajustes de cor e o fechamento do jogo. O lutador do SF2 está nele, com golpes longos o bastante para aparecerem a 12 quadros por segundo. `STOP_AT=marca` e `SKIP_PLAY=1` servem para ensaiar sem repetir tudo.
- **`web_gifs_cut.py`** corta cada par de marcas `nome:start` / `nome:end` em um WebP animado.
- **`frontend_motion.py`** grava o movimento novo do frontend (`python3 tools/video/frontend_motion.py PASTA all --sheet`, em qualquer lugar com pygame e Pillow, como o WSL): o frontend de verdade, sem remendo, com biblioteca e rede de mentira (uma sala de Daytona, uma festa do Tournament Battle que já começou, um party de X-Men) e o relógio virtual a 50 quadros por segundo. `menu` é o menu do jogo num jogo de link e de party (o PLAY que pulsa, o globo que gira, a onda nos gabinetes, as vagas, o aperto e o STARTED que treme) e `more` é a página do "+" (os componentes entrando, a troca de página, o replay ao voltar); saem `frontend-menu.webp` e `frontend-page.webp`, prontos para `website/public/screenshots/anim` e `docs/telegram/img`. `--sheet` grava a folha de contato para conferir os quadros.
- **`gifs/commercial.py`** é a cena do frontend em modo comercial (`render.sh gifs commercial`, com a biblioteca de amostra e sem o gabinete): INSERT COIN, duas fichas com 2 s entre elas e o relógio.

## A série do YouTube

Um vídeo curto por feature, todos no mesmo padrão. O visual é o do `brand.py`, que também é o do vídeo de apresentação. Cada episódio é um arquivo de dados em `episodes/NN_slug.py`: o `META` traz o título, a thumbnail, o trecho do Short, a música e a descrição, e o `BODY` traz os trechos, com corte, capítulo e legendas. O `01_instalacao.py` explica cada campo.

| Comando | O que faz |
| --- | --- |
| `render.sh episode NN` | Monta o episódio em `.shots/video/ep/NN`: o 16:9, o Short 9:16, os `.srt`, a `thumb.png` e a `description.txt` |
| `render.sh thumb NN` | Gera só a thumbnail e a descrição (rápido, para ajustar o texto) |
| `render.sh thumbs` | Monta a folha de contato das thumbnails, no tamanho real e no do feed (`ep/thumbs.png`) |
| `render.sh channel` | Gera a arte do canal em `.shots/video/channel`: o banner (com a área segura marcada no `banner-safe.png`), o avatar, a marca d'água e o fundo da tela final |
| `render.sh youtube-login` | Entra na conta do canal uma vez (`publish.py`). Precisa do cliente OAuth "Desktop" em `.shots/video/youtube/client.json`; o token fica ao lado, fora do git |
| `render.sh publish NN` | Envia o episódio ao canal pela API: o 16:9, a thumbnail, as legendas e o Short, com o link do episódio. Cada passo fica em `ep/NN/published.json`, então rodar de novo continua de onde parou. Um episódio gasta ~4.900 da cota de 10.000 por dia |

O padrão de cada episódio:

- **16:9:** vinheta de 2,5 s; o corpo, com as cenas na moldura do CRT, o número e o título no canto nos primeiros segundos e o logo de marca d'água; e a tela final de 12 s, com as áreas do próximo vídeo e do botão de inscrever da end screen do YouTube;
- **Short:** o trecho `META["short"]` do corpo, com o título em cima, o CRT no meio e a legenda embaixo, até 58 s;
- **Idiomas:** o inglês vem primeiro, em cima e maior, e o português depois. Nos roteiros, todo par de textos é (EN, PT);
- **Imagem do tubo:** passa pelo `crt.py`, que roda um preset de verdade do RetroArch (os slang-shaders da libretro): o **crt-guest-advanced-ntsc**, com scanlines, máscara, brilho e o sinal NTSC. Quem roda é o `crtshader/`, um programa pequeno em Rust com o librashader em Vulkan/GL por software, que compila o shader uma vez e filtra o trecho inteiro (uns 0,3 s por quadro). Também vale para a thumbnail, e o trecho filtrado fica guardado para o Short. `CRT_PRESET=/shaders/crt/outro.slangp` troca o preset e `CRT_PARAMS=nome=valor,...` muda os parâmetros dele. Para comparar presets: `shader_compare.sh` e `shader_sheet.py` na imagem `fliperos-shaders` (folhas em `.shots/video/shaders`);
- **Splash do boot:** as cenas de boot desenham o tema padrão `fliperos-text` (`splash_text.py`, que reproduz o script do Plymouth);
- **Som:** a música do FliperOS por baixo (`gui/sounds/music`, crédito na descrição); os sons do menu nas teclas das cenas do Setup (o `gui_rec.py` grava o `.events.txt` ao lado do clip); e o som de verdade nas gravações do gabinete (`kind: "tube"`), com a música mais baixa. Tudo sai normalizado a -14 LUFS.

As cenas vêm, de preferência, do gabinete. No Docker algumas coisas saem estranhas, e as cenas antigas do frontend não acompanham o frontend de hoje. O Docker fica para o que o gabinete não mostra, como o boot pelo pendrive e a instalação.

O Setup no tubo (EP03 em diante) é gravado assim:

- **`tube/tuberec.sh`**, no gabinete, abre uma tela do Setup como o "Abrir no gabinete" do painel, grava o tubo com o som (`fliperos-stream record`) e roda um roteiro de teclas;
- **`vkey.py`** é o teclado virtual (uinput) que aperta essas teclas: `key`, `sleep` e `mark`, que imprime o tempo para o corte. Os roteiros ficam em `tube/epNN-*.txt`;
- o `.mp4` volta a 320x240 nativo antes do filtro (`setpts=PTS-STARTPTS,fps=30,scale=320:240:flags=neighbor`, FFV1 e PCM) e vai para `.shots/video/clips/epNN_tube_*.mkv`;
- **`geometry_grid.py`** simula a grade da Geometry (o Switchres lê as teclas do terminal e reabre a grade a cada tecla, o que não se grava bem): ela sai com o mesmo desenho da grade real e o `.events.txt` dos sons.
