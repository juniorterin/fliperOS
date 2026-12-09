![](docs/telegram/img/update136-esqueleto.png)

🇧🇷 **Atualização 136 do FliperOS: temas do frontend em HTML (beta)** 🎨

O frontend do FliperOS agora pode ser desenhado por um **tema feito em HTML, CSS e JavaScript**, pela placa de vídeo. Ligue em **Setup > Games > Frontend > Themes** (Engine: HTML themes); se um tema não abrir, o frontend clássico abre no lugar.

🇺🇸 **FliperOS update 136: frontend themes in HTML (beta)** 🎨

The FliperOS frontend can now be drawn by a **theme written in HTML, CSS and JavaScript**, by the graphics card. Turn it on in **Setup > Games > Frontend > Themes** (Engine: HTML themes); if a theme does not open, the classic frontend opens instead.

---

🇧🇷 **Faça o seu tema**

- Dois temas vêm com o sistema: o padrão, com a cara do frontend clássico, e o **Esqueleto** (na foto), feito para copiar e mudar.
- Um `NOME.fliperos-theme.zip` largado na pasta nova `~/themes` (também compartilhada na rede) se instala sozinho. O painel web também mostra os temas.
- Como fazer um tema, passo a passo, com o SDK e as receitas: https://github.com/juniorterin/fliperOS/wiki/Themes

🇺🇸 **Make your own theme**

- Two themes come with the system: the default one, which looks like the classic frontend, and **Esqueleto** (in the picture), made to be copied and changed.
- A `NAME.fliperos-theme.zip` dropped in the new `~/themes` folder (also shared on the network) installs by itself. The web panel lists the themes too.
- How to make a theme, step by step, with the SDK and the recipes: https://github.com/juniorterin/fliperOS/wiki/Themes

---

🇧🇷 **🤖 Uma skill do Claude para criar temas**

Toda cópia de tema vem com a **skill `fliperos-theme`** para o Claude: ela ensina a documentação, as regras do tubo (320x240, movimento nítido, sem internet) e uma lista de conferência. É só dizer o que você quer ("uma lista à esquerda como um menu de VHS, verde no preto") e ver o resultado no gabinete.

- **Claude Code**: abra a pasta do seu tema (o compartilhamento `themes`) e peça; a skill é achada sozinha.
- **claude.ai** ou o app do Claude: compacte a pasta `.claude/skills/fliperos-theme` do tema e adicione em Settings > Capabilities > Skills.
- Detalhes: https://github.com/juniorterin/fliperOS/wiki/Themes#with-claude

🇺🇸 **🤖 A Claude skill for making themes**

Every theme copy comes with the **`fliperos-theme` skill** for Claude: it teaches the docs, the rules of the tube (320x240, crisp motion, no internet) and a checklist. Just say what you want ("a list on the left like a VHS menu, green on black") and look at the result on the cabinet.

- **Claude Code**: open your theme's folder (the `themes` share) and ask; the skill is found by itself.
- **claude.ai** or the Claude app: zip the theme's `.claude/skills/fliperos-theme` folder and add it in Settings > Capabilities > Skills.
- Details: https://github.com/juniorterin/fliperOS/wiki/Themes#with-claude

---

🇧🇷 **E mais**

- **Sem imagem quebrada depois do scrape.** Para um jogo que não conhece (Planet Harriers do Odin, por exemplo), o Arcade Database respondia com a página do site, e o scrape a gravava como imagem. Isso acabou, e o update apaga as que já estavam gravadas: o próximo scrape busca essas imagens de novo.
- **Texto comprido corre em vez de ser cortado** no frontend clássico (ano, fabricante, título).
- **Matchmaker:** online só com rollback (com correção de dessincronia no GroovyMAME), o **radar online** (aviso das parties nos seus favoritos, até por cima do jogo: segure START para entrar), quem abre a party joga enquanto espera, e o relay quando não há caminho direto.

Quem já tem o FliperOS instalado recebe pela atualização do próprio Setup, sem ISO nova. O update baixa o Qt WebEngine, que desenha os temas.

🇺🇸 **And more**

- **No more broken pictures after a scrape.** For a game it does not know (Planet Harriers on Odin, for example), the Arcade Database answered with its web page, and the scrape saved it as a picture. Not anymore, and the update deletes the ones already saved: the next scrape looks for those pictures again.
- **Long text runs instead of being cut** in the classic frontend (year, maker, title).
- **Matchmaker:** online is rollback only (with a GroovyMAME desync fix), the **online radar** (notices of parties in your favourites, even over your game: hold START to join), the host plays while waiting, and the relay when there is no direct path.

Installed cabinets get it from the Setup's own update, no new ISO. The update downloads Qt WebEngine, which draws the themes.
