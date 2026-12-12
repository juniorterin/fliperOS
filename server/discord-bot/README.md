# Robô do servidor do Discord

Faz no servidor do Discord o que os robôs fazem no grupo do Telegram
(t.me/fliperos15khz):

- **Canais de idioma** (🇧🇷 português, 🇺🇸 english, 🇪🇸 español, 🇮🇹 italiano): o que
  alguém escreve num aparece nos outros três, traduzido, com o nome e a foto de quem
  escreveu e a bandeira do canal de onde veio. Uma mensagem num idioma que não é o do
  canal ganha ali a tradução para o idioma do canal. Fotos, vídeos e arquivos vão
  junto (os maiores que o servidor aceita vão como link), uma resposta leva a linha
  de quem ela responde (com o link para a mensagem naquele canal), uma mensagem
  editada edita as cópias e uma apagada apaga as cópias.
- **Os outros canais**: cada mensagem ganha uma resposta com as traduções nos outros
  três idiomas. Editada, a resposta muda; apagada, a resposta sai. O canal dos
  pacotes, o de anúncios e os de `SKIP_CHANNELS` ficam sem tradução.
- **Pacotes de jogo custom e temas** (`JOGO.fliperos-customgame.zip`,
  `NOME.fliperos-theme.zip`), como anexo ou como link direto, em qualquer canal: o
  card (imagem, logotipo, vídeo, os dados em português e inglês, a descrição, como
  instalar e o arquivo) sai no canal dos pacotes. Quem abre e confere o zip é o mesmo
  robô do Telegram (`tools/telegram-customgame.py`), com o mesmo conferente do
  gabinete. Um pacote que não serve volta com a lista de problemas; um nome que o
  gabinete não reconhece (`COTTOn_fliperos_customgame_zip`) ganha a resposta com o
  nome certo.
- **Pacotes mandados no Telegram**: o robô de lá (workflow Telegram custom game), depois
  do card no tópico Files, posta o mesmo card no canal dos pacotes do Discord. No lugar
  do arquivo vai o **link para ele no Telegram** (`https://t.me/fliperos15khz/...`; de
  cada parte, num pacote dividido), já que o Discord não aceita arquivos desse
  tamanho.
- **Anúncios**: as versões e os updates vão ao canal de anúncios pelo mesmo
  `tools/telegram-post.py` que posta no Telegram (workflow Telegram).

A tradução é a mesma do Telegram: o Worker `tools/telegram-translate` (Gemma 4),
pelo caminho `POST /translate`.

### O que é diferente do Telegram

- Sem Nitro, o Discord só aceita anexos de até **10 MB** (50 MB num servidor com
  impulso nível 2, 100 MB no nível 3). Um pacote maior vai como **link direto** para
  o arquivo (uma release do GitHub, por exemplo): o robô lê só o fim do zip e os
  arquivos pequenos, por pedaços (HTTP Range), como faz pelo MTProto no Telegram. Por
  isso os pacotes em partes (`.zip.001`, `.002`…) não viram card aqui: o robô
  responde explicando.
- A cópia de uma resposta não é uma "resposta" de verdade (um webhook não responde):
  ela leva em cima a linha `↪ Nome`, com o link para a mensagem respondida.

## Uma vez só

1. **O robô no Discord.** Em https://discord.com/developers/applications, *New
   Application* (nome: FliperOS). Em **Bot**: *Reset Token* e guarde o token; ligue
   **Message Content Intent** (sem ela o robô não lê as mensagens). Em **General
   Information**, copie o *Application ID*.
2. **Convide o robô para o servidor**, trocando `APPLICATION_ID`:

       https://discord.com/oauth2/authorize?client_id=APPLICATION_ID&scope=bot&permissions=275414903824

   As permissões: ver canais, mandar mensagens (também em tópicos), gerenciar
   mensagens (apagar as cópias), links, anexos, histórico, gerenciar canais (criar os
   canais na primeira vez) e gerenciar webhooks (as cópias com o nome de quem
   escreveu).
3. **A tradução.** No Worker do Telegram, uma chave para o robô do Discord (um texto
   longo e aleatório) e o deploy:

       cd tools/telegram-translate
       npx wrangler secret put TRANSLATE_KEY
       npx wrangler deploy

   O endereço é o que o deploy imprime, com `/translate` no fim
   (`https://fliperos-telegram-translate.SUBDOMINIO.workers.dev/translate`).
4. **No Coolify**, no projeto FliperOS, um recurso novo do repositório (o mesmo
   GitHub App do site e do Matchmaker), branch `main`, *build pack* **Docker
   Compose**, *base directory* `/server/discord-bot`. Não tem domínio nem porta: o
   robô liga para o Discord. As variáveis:

   | Variável | O quê |
   |---|---|
   | `DISCORD_BOT_TOKEN` | o token do passo 1 |
   | `DISCORD_GUILD_ID` | o id do servidor (opcional se o robô está num servidor só) |
   | `TRANSLATE_URL` | o endereço do passo 3 |
   | `TRANSLATE_KEY` | a chave do passo 3 |
   | `SKIP_CHANNELS` | opcional: ids de canais sem tradução, separados por vírgula |

   Na primeira vez o robô cria as categorias e os canais (📢-anúncios, 📦-files e os
   quatro de idioma; o resto do servidor fica como está). Depois pode renomear e
   mover à vontade: ele guarda os ids no volume. O log do Coolify mostra
   `ready on ...` com os ids.
5. **Os anúncios.** Nos *secrets* do repositório (Settings > Secrets and variables >
   Actions): `DISCORD_BOT_TOKEN`; na aba *Variables*: `DISCORD_ANNOUNCE_CHANNEL`, o
   id do canal 📢-anúncios (o log do robô mostra, como `announce=...`), e
   `DISCORD_FILES_CHANNEL`, o do 📦-files (`files=...`), para os cards dos pacotes
   mandados no Telegram. Para outros
   servidores poderem *seguir* o canal, o servidor tem de ser **Comunidade**
   (Configurações do servidor > Ativar Comunidade) e o canal, de anúncios.
   Para postar uma versão só no Discord: *Actions > Telegram > Run workflow* posta
   nos dois; à mão, `python3 tools/telegram-post.py --only discord 0.33`.

## Testes

    docker build -f server/discord-bot/Dockerfile -t fliperos-discord-bot .
    docker run --rm -v "$PWD:/repo" -w /repo/server/discord-bot fliperos-discord-bot \
        python -m unittest -v tests.test_discord_bot

## Arquivos

- `bot.py`: o robô (discord.py): canais, ponte, traduções, editar e apagar, a fila
  dos pacotes.
- `logic.py`: o que ele decide, sem o Discord (os textos, os nomes).
- `packages.py`: os cards, pelo `tools/telegram-customgame.py`.
- `tools/discord_api.py`: a API REST e o HTML do Telegram em markdown do Discord
  (também do `tools/telegram-post.py`).
