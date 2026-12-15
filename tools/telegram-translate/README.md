# Bot tradutor do grupo do Telegram

Responde a cada mensagem do grupo com a tradução para os outros três idiomas
(português 🇧🇷, inglês 🇺🇸, espanhol 🇪🇸 e italiano 🇮🇹): português vira inglês,
espanhol e italiano, italiano vira português, inglês e espanhol, e assim por
diante. Mensagens curtas, só links,
comandos e mensagens de bots são ignoradas. Roda como Cloudflare Worker
(grátis, sempre ligado) e traduz com o Workers AI (Gemma 4).

## Uma vez só

1. Nada a contratar: a tradução usa o Workers AI da própria conta Cloudflare,
   dentro da cota gratuita. Um modelo de linguagem, o Gemma 4 26B
   (`@cf/google/gemma-4-26b-a4b-it`), reconhece o idioma e traduz para os
   outros três numa chamada só, no tom de quem escreveu, com os termos do
   fliperama (gabinete/cabinet/mueble/cabinato, controle/controller/mando);
   nomes de jogos, comandos e links ficam como estão. Uma mensagem em outro
   idioma fica sem tradução. Cada mensagem gasta uns 470 tokens de entrada e
   110 de saída (uns 7 neurons): a cota gratuita, de 10 mil neurons por dia,
   cobre mais de mil mensagens por dia. O Gemma responde em ~2 s, mas às
   vezes uma chamada empaca por 25 s: sem resposta em 6 s, sai uma segunda
   chamada junto (até três), e vale a primeira que responder. Um idioma que
   ele deixa vazio (raro) sai do m2m100. Se nenhuma chamada servir em 18 s, o
   m2m100 traduz tudo como antes, com o idioma achado por palavras comuns (o
   log do Worker diz o motivo: `npx wrangler tail`). Para trocar o modelo ou o
   texto que ele recebe: `LLM` e `LLM_PROMPT` no `worker.js`.
2. No @BotFather, no mesmo bot que posta as versões: `/setprivacy` > Disable,
   para ele ler todas as mensagens (como administrador do grupo ele já lê).
3. Deploy (precisa de Node e de uma conta Cloudflare):

       cd tools/telegram-translate
       npx wrangler login
       npx wrangler secret put TELEGRAM_BOT_TOKEN
       npx wrangler secret put WEBHOOK_SECRET     # texto longo e aleatório
       npx wrangler deploy

4. Aponte o webhook do Telegram para o worker (a URL que o deploy imprimiu):

       curl "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/setWebhook" \
         -d url=https://fliperos-telegram-translate.SUBDOMINIO.workers.dev \
         -d secret_token=$WEBHOOK_SECRET \
         -d 'allowed_updates=["message","edited_message"]'

5. Opcional: ponha o id do grupo em `ALLOWED_CHAT` no wrangler.toml e rode
   `npx wrangler deploy` de novo.

Para um tópico ficar sem tradução (como Files/Arquivos), ponha o número do
fim do link dele (`t.me/fliperos15khz/NUMERO`) em `SKIP_TOPICS` no
wrangler.toml, separado por vírgula, e rode `npx wrangler deploy`.

## Ponte entre os tópicos de idioma

O grupo tem um tópico por idioma: 🇧🇷 2372, 🇺🇸 2377, 🇪🇸 2374 e 🇮🇹 2381 (o número
no fim do link, `t.me/fliperos15khz/NUMERO`). O que alguém escreve num deles aparece
nos outros três, traduzido, com a bandeira do tópico de onde veio e o nome de quem
escreveu (`🇮🇹 **Mario Rossi**` e, embaixo, o texto). Cada tópico só tem o próprio
idioma: uma mensagem em inglês no tópico italiano ganha ali só a tradução em
italiano, e no tópico inglês aparece como foi escrita. Mensagem curta (`ok 👍`) ou em
outro idioma vai como veio.

- Foto, vídeo, áudio e arquivo vão copiados, com a legenda traduzida; figurinha,
  enquete, localização e o resto vão encaminhados (o Telegram mostra de quem é).
  Comandos, mensagens de robôs e avisos do grupo ficam de fora. Um álbum chega
  foto por foto.
- Uma resposta sai como resposta à mensagem certa em cada tópico, e uma mensagem
  editada edita as cópias. Para isso o Worker guarda qual mensagem é cópia de qual no
  D1 `fliperos-telegram-bridge` (binding `BRIDGE`; a tabela ele mesmo cria). Sem o
  D1 a ponte funciona, sem respostas e edições.
- Um pacote de jogo mandado num tópico de idioma também vai aos outros, e o robô dos
  pacotes faz o card no Files como sempre.
- O Telegram deixa um robô mandar umas 20 mensagens por minuto num grupo, e cada
  mensagem da ponte vira três (ou quatro). Numa conversa muito rápida o Telegram pede
  para esperar: até 8 s o robô espera e manda; mais que isso, a cópia se perde (o log
  diz: `npx wrangler tail`).
- O resto do grupo continua com as três traduções numa resposta. Agora uma mensagem
  editada muda a resposta que já tinha, em vez de ganhar outra.

Para mudar os tópicos: `BRIDGE_TOPICS` (`idioma:tópico`) e `BRIDGE_CHAT` (o nome do
grupo no link) no wrangler.toml, e `npx wrangler deploy`.

## Pacotes de jogo custom (o robô do tópico Files)

O mesmo worker avisa o GitHub quando alguém manda um `JOGO.fliperos-customgame.zip`
ao grupo (em qualquer tópico). O workflow **Telegram custom game**
(`.github/workflows/telegram-customgame.yml`, `tools/telegram-customgame.py`) abre o
pacote e posta no tópico **Files/Arquivos** um álbum com a imagem, o logotipo e o
vídeo do jogo, uma mensagem com os dados (modo de vídeo, categoria, ano,
desenvolvedora, jogadores, botões, controles, mapa do controle, `.ppdb`, tamanho) e a
descrição, em português e em inglês, e o próprio arquivo. Um zip mandado no próprio
tópico Files recebe a resposta com os dados, sem repetir o arquivo. Um pacote que não
serve volta com a lista de problemas, no lugar onde foi mandado.

Um tema do frontend (`NOME.fliperos-theme.zip`) segue o mesmo caminho: o card leva a
imagem de prévia do tema (ampliada sem borrar), o nome, a versão, o autor, os dados, a
descrição nos dois idiomas e como instalar (largar o zip na pasta `themes` do
gabinete). O zip é conferido pelo mesmo instalador do gabinete (`config/fliperos-theme`):
um tema que ele recusaria volta com o motivo, sem card.

Uma vez só:

1. Um token do GitHub só para isso (fine-grained, repositório `juniorterin/fliperOS`,
   permissão **Contents: Read and write**, que é a que o `repository_dispatch` pede):

       npx wrangler secret put GITHUB_TOKEN

   O repositório é `GITHUB_REPO` no `wrangler.toml`. `npx wrangler deploy` de novo.
2. Nos *secrets* do repositório (Settings > Secrets and variables > Actions):
   `TELEGRAM_BOT_TOKEN` (o do bot do grupo). Na aba *Variables*, se precisar,
   `TELEGRAM_CHAT_ID` (`@fliperos15khz` sem ela) e `TELEGRAM_FILES_TOPIC` (578, o
   número no fim do link do tópico Files).
3. **Pacotes grandes.** Um pacote leva a pasta do jogo inteira e costuma ter centenas
   de MB; a Bot API só entrega arquivos de até 20 MB. Para ler os maiores, crie um
   *api_id* e um *api_hash* em https://my.telegram.org e ponha os dois nos secrets
   `TELEGRAM_API_ID` e `TELEGRAM_API_HASH`: o robô entra como bot pelo MTProto
   (Telethon) e lê só o fim do zip e os arquivos pequenos (cfg, imagem, vídeo, texto),
   sem baixar o jogo. Sem eles, o post sai com o arquivo e o aviso de que os detalhes
   não deram para ler.
4. O bot precisa ser administrador do grupo (ou ter o `/setprivacy` desligado) para ver
   os arquivos mandados, como já precisa para a tradução.
5. **Pacotes em partes (mais de 2 GB).** O plano gratuito do Telegram aceita arquivos de até
   2 GB. No painel web (Jogos custom > Criar pacote) um pacote maior sai com um link para
   cada parte (`JOGO.fliperos-customgame.zip.001`, `.002`...; o tamanho de cada uma é um
   campo em MB no painel, 2000 por padrão, e quem tem Telegram Premium põe 4000; o painel as
   corta do zip que já está na pasta). Mande todas ao grupo, em qualquer ordem: o robô as
   trata como **um pacote só**, com **um card** (álbum e dados) e uma resposta a cada
   parte. Para isso o Worker precisa de um KV, que guarda as partes até a última chegar
   (a última é a menor):

       cd tools/telegram-translate
       npx wrangler kv namespace create PARTS

   Ponha o `id` que ele imprimir no `wrangler.toml` (as três linhas `[[kv_namespaces]]`
   comentadas no fim) e rode `npx wrangler deploy`. O `GITHUB_TOKEN` é o mesmo.
   Sem o KV as partes são ignoradas (o log do Worker diz que falta o binding `PARTS`).
   Se uma parte faltar, nada é postado até ela chegar (o KV esquece o conjunto em dois dias);
   com partes de tamanhos diferentes, ou numeração com furo ou repetida, o robô responde
   à primeira parte dizendo o que está errado. O robô lê as partes como se fossem o zip inteiro
   (MTProto), então este caminho também precisa de `TELEGRAM_API_ID` e `TELEGRAM_API_HASH`.
6. **Nome de arquivo errado.** Às vezes um programa de quem manda (o app do Telegram, o
   navegador que baixou a parte...) troca os pontos e hífens do nome por `_`:
   `COTTOn_fliperos_customgame_zip.002` em vez de `COTTOn.fliperos-customgame.zip.002`. O
   gabinete não reconhece esse arquivo, então o Worker não faz o card: responde à mensagem
   dizendo que o nome está inválido, com o nome errado e o certo de cada arquivo (as partes de
   um pacote ganham um aviso só, guardado no mesmo KV `PARTS`). O que foi postado antes disso
   se confere à mão: *Actions > Telegram custom game > Run workflow* com **check_names** =
   `all` (o grupo inteiro) ou as mensagens; com **no_post** o robô só mostra os avisos no log.
   Um pacote que já tem o aviso, ou que já veio de novo com o nome certo, fica de fora.

7. **Conferência (vírus).** Antes do card, o robô baixa o zip inteiro (pacote ou tema;
   acima de 20 MB, pelo MTProto), passa o ClamAV nos executáveis, bibliotecas, scripts e
   arquivos compactados de dentro e pergunta ao VirusTotal pelo hash dos executáveis (nunca
   manda o arquivo). O veredito vai assinado ao Worker (`/verified/<sha256 do zip>`), e o
   gabinete o confere ao instalar (`config/fliperos-verify`). Uma vez só:
   - a chave de assinatura (Ed25519): a privada no secret `PACKAGE_SIGN_KEY` do repositório
     (base64url dos 32 bytes); a pública está em `config/fliperos-verify` (`PUBKEY`). Trocar a
     chave pede um update com a pública nova;
   - um segredo para gravar no Worker, o mesmo nos dois lados: `npx wrangler secret put VERIFY_KEY`
     e o secret `VERIFY_KEY` do repositório;
   - o endereço próprio do Worker, `fliperos-verify.juniorter.in` (`routes` no `wrangler.toml`;
     o `npx wrangler deploy` cria o DNS). O gabinete pergunta ali;
   - opcional: o secret `VT_API_KEY` (uma conta gratuita em virustotal.com). Sem ele, só o ClamAV.

   Um pacote em que o ClamAV acha algo, ou que o VirusTotal acusa (3 motores ou mais), ou
   com um executável que o VirusTotal nunca viu, não vira card: quem mandou recebe a resposta
   de que ele espera um moderador, e o log do Actions mostra o JSON do pedido. Para liberar:
   *Run workflow* com esse JSON e **approve**. Para retirar um pacote já postado: *Run
   workflow* com **revoke** = `SHA256 motivo` (o sha256 do zip inteiro está no log da
   conferência). O gabinete deixa de instalá-lo em até um minuto. O admin
   (fliperos-admin.juniorter.in, Pacotes) faz o mesmo pelos botões **Liberar** e **Retirar**:
   ele pede ao Worker (`POST /moderate`, com o `VERIFY_KEY`), que chama o workflow
   (`repository_dispatch` `customgame-moderate`) com o mesmo `GITHUB_TOKEN` dos pacotes.

Rodar à mão: *Actions > Telegram custom game > Run workflow*, com o JSON do pedido
(`chat_id`, `message_id`, `file_id`, `file_name`, `file_size`…). Com **no_post** o robô
lê o pacote de verdade (Bot API ou MTProto) e só mostra o post no log, sem postar no
grupo: serve para conferir um pacote grande sem repetir o post. Com **dry_run** só o
pedido é conferido. (Um bot nem sempre acha uma mensagem do grupo por id pelo MTProto:
nesse caso o arquivo é aberto pelo `file_id` da Bot API, decodificado por
`decode_file_id`; o log diz qual caminho foi usado.) Para ver o post de
um zip do disco sem rede: `python3 tools/telegram-customgame.py --zip JOGO.fliperos-customgame.zip --out pasta`.

Para desligar: `deleteWebhook`. Os posts de versões e updates
(`tools/telegram-post.py`) só usam `sendMessage` e não dependem do webhook.

## O robô do Discord

O robô do servidor do Discord (`server/discord-bot`) traduz pelo mesmo Worker:
`POST /translate` com `{"text": "..."}` e o cabeçalho `x-fliperos-key` igual ao segredo
`TRANSLATE_KEY` (`npx wrangler secret put TRANSLATE_KEY`). A resposta é o idioma e as
traduções (`{"src": "pt", "out": {"en": "...", "es": "...", "it": "..."}}`), ou `{}` para
uma mensagem curta ou em outro idioma. Sem o segredo, a porta responde 403.
