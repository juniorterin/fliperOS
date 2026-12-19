# Catalogo das telas

Cada tela do frontend, do Matchmaker e do Setup, desenhada pelos programas de verdade com dados de mentira, em cada condicao de tela. Gerado por `sh tools/screens/render.sh`: uma tela, um dialogo ou um componente novo entra no gerador do programa e o catalogo e refeito no mesmo commit (o teste `ScreenCatalogTests` confere).

Condicoes: Tubo (320x240), Tubo em pe (240x320), TV 720p / 4K (426x240), TV 1080p (480x270), Ultrawide 21:9 (640x270). A tela logica de uma TV vem do theme.set_screen (pixel quadrado, escala inteira); o tubo fica sempre em 320x240.

- [Frontend](frontend.md): 44 estados
- [Matchmaker](matchmaker.md): 89 estados
- [Setup: demonstracoes](setup.md): 72 estados
- [Setup: telas de verdade](setup-real.md): 322 estados
