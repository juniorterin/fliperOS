🇧🇷 **Update 175 também corrige a tela preta ao abrir alguns jogos** 🛠️

No frontend padrão, o PLAY de um jogo que precisa de um preparo antes de abrir deixava a tela preta, com a música e os sons do frontend tocando. Acontecia com um jogo do Neo Geo Launcher que ainda não foi recompilado, um emulador ou core que falta instalar, o Wine de um jogo do Windows e o disco da Chihiro. A animação da TV desligando ficava por cima da barra de progresso até o jogo abrir.

Com o update 175, a barra aparece ("RECOMPILING THE GAME", "DOWNLOADING WINE"...), e a pergunta "INSTALL THE EMULATOR?" também. Quem faz tema próprio recebe agora o evento `launch` com `opened: false` quando o jogo não abre na hora.

🇺🇸 **Update 175 also fixes the black screen when opening some games** 🛠️

In the default frontend, PLAY on a game that needs something prepared before it opens left the screen black, with the frontend music and sounds still playing. It happened with a Neo Geo Launcher game not recompiled yet, an emulator or core still to install, a Windows game's Wine and the Chihiro disc. The TV switching off animation stayed over the progress bar until the game opened.

With update 175 the bar shows ("RECOMPILING THE GAME", "DOWNLOADING WINE"...), and so does the "INSTALL THE EMULATOR?" question. Your own theme now gets the `launch` event with `opened: false` when the game does not open at once.
