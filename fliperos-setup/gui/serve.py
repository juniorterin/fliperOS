# O servidor da interface grafica: desenha as telas que o fliperos-setup
# pede (lib/ui.sh) e devolve a resposta.
#
# O Setup e Bash: cada ui_menu, ui_yesno etc. escreve um pedido em PASTA/req
# e le a resposta em PASTA/resp (dois FIFOs). Um pedido sao campos separados
# por \x1f e terminados por \x1e:
#
#     comando \x1f status \x1f versao \x1f argumento... \x1e
#
# e a resposta e "codigo \x1f texto \x1e" (o codigo e o status de saida da
# funcao do ui.sh: 0, 1 = Esc, 124 = o tempo acabou). Os itens de um menu vem
# como "valor \x1d rotulo \x1d dica".
#
# Entre um pedido e outro a ultima tela fica no video, com o fundo animado.
#
# Para os testes: FLIPEROS_GUI_HEADLESS=1 roda sem video, FLIPEROS_GUI_KEYS
# sao teclas apertadas em ordem e FLIPEROS_GUI_SHOTS e a pasta onde cada
# tela e gravada em PNG.

import errno
import json
import os
import re
import select
import signal
import time

FS, RS, GS = "\x1f", "\x1e", "\x1d"
# O menu do FliperOS (screens/main-menu.sh) no marquee: o item sob o cursor vai
# para o fliperos-marquee menu, que toca a animacao dele; os submenus nao
# mandam nada, entao entrar no item a mantem.
MENU_TITLE = "FliperOS"
# Os itens do menu principal que saem do Setup para abrir algo.
LAUNCH_VALUES = ("frontend", "desktop", "shell")
MENU_ITEMS = ("frontend", "matchmaker", "setup", "desktop", "shell", "power", "achievements")
PIXELCADE_TOOL = os.environ.get("FLIPEROS_PIXELCADE", "/opt/fliperos/bin/fliperos-marquee")
# Os itens que voltam um nivel (o "Return" e o "Cancel" dos menus): escolhe-los
# anima como o Esc, nao como entrar num item.
BACK_VALUES = ("return", "cancel", "back")
# Os itens que tocam o proprio som ao serem escolhidos (Audio > Menu sounds >
# um evento: "Play" e "Use the default" tocam o som do evento): o clique de
# entrar nao toca por cima, senao o exemplo sai misturado com o clique.
OWN_SOUND_VALUES = ("snd-play", "snd-default")
SGR = re.compile(r"\x1b\[([0-9;]*)m")
# Um rotulo com a explicacao entre parenteses no fim.
NOTE = re.compile(r"^(.*\S) \(([^()]+)\)$")


def plain(s):
    return SGR.sub("", s)


class Server:
    def __init__(self, app, directory):
        import theme as T
        import widgets

        self.app, self.W, self.T = app, widgets, T
        self.dir = directory
        self.req = os.open(os.path.join(directory, "req"), os.O_RDWR | os.O_NONBLOCK)
        self.buf = b""
        self.ctx = {"status": "", "version": ""}
        self.screen = None      # a tela que esta no video
        # Como a ultima tela perguntada foi deixada (navfx.IN ao escolher um
        # item, navfx.OUT no Esc ou num Return), a camada dela no ultimo
        # quadro e qual tela era: a proxima pergunta anima a passagem.
        self.went = None
        self.snapshot = None
        self.shown = None
        self.parent = os.getppid()  # o Setup: sem ele, o servidor sai
        self.replied = time.monotonic()  # a ultima resposta (a ampulheta)
        self.shots = os.environ.get("FLIPEROS_GUI_SHOTS", "")
        self.count = 0
        # As cores do ui_c (lib/ui.sh): 30 + indice ate 7, 82 + indice depois.
        self.colors = {31: T.RED, 32: T.GREEN, 33: T.YELLOW, 34: T.PURPLE, 35: T.PINK, 36: T.CYAN,
                       90: T.COMMENT, 93: T.ORANGE}

    def lines(self, args):
        """Os textos de uma tela como linhas (texto, cor): cada linha fica
        com a cor do primeiro trecho colorido dela."""
        out = []
        for arg in args:
            for line in arg.split("\n"):
                found = SGR.search(line)
                code = int(found.group(1) or 0) if found and found.group(1).isdigit() else 0
                out.append((plain(line), self.colors.get(code, self.T.FG)))
        return out

    def entries(self, args, notes=True):
        """Os itens de um menu: (valor, rotulo, dica, instalado, bloqueado). Um rotulo sem
        dica que termina com um parentese ("Pixelcade (LED/LCD marquee)") vira
        o nome e a dica: o nome cabe grande no carrossel. "(installed)" no fim
        tambem marca o item: o Menu desenha um check verde nele. "(not supported)"
        o marca como bloqueado: um X vermelho no icone (o frontend que a placa
        nao roda)."""
        out = []
        for arg in args:
            value, label, hint = (plain(arg).split(GS) + ["", ""])[:3]
            # Cada parentese do fim vira uma frase da dica, na ordem:
            # "Hypseus Singe (Laserdisc) (installed)" -> "Laserdisc. Installed".
            found_notes = []
            found = NOTE.match(label) if notes else None
            while found:
                found_notes.insert(0, found.group(2)[:1].upper() + found.group(2)[1:])
                label = found.group(1)
                found = NOTE.match(label)
            if found_notes:
                hint = ". ".join(found_notes + ([hint] if hint else []))
            out.append((value, label, hint, "Installed" in found_notes, "Not supported" in found_notes))
        return out

    @staticmethod
    def tile(kind, data):
        """O dado de um azulejo do ui_board, do texto do pedido para o que o
        mini() de widgets.py desenha."""
        def flags(s):
            return [x == "1" for x in s.split(",")]

        if kind in ("people", "dots"):
            n, _, top = data.partition(",")
            return (int(n) if n.isdigit() else 0, int(top) if top.isdigit() else 8)
        if kind == "switch":
            on, _, label = data.partition(",")
            return (on == "1", label)
        if kind == "blocks":
            marks, _, label = data.partition(";")
            return (flags(marks), label)
        if kind == "lamps":
            return int(data) if data.isdigit() else 0
        if kind == "screens":
            return tuple((flags(data) + [False, False])[:2])
        if kind == "games":
            # "jogos,novos[,icone]": o desenho que a pessoa escolheu para o grupo.
            n, _, rest = data.partition(",")
            new, _, icon = rest.partition(",")
            return (int(n) if n.isdigit() else 0, int(new) if new.isdigit() else 0, icon.strip())
        if kind == "image":
            path, _, label = data.rpartition(";")
            return (path, label.upper())
        return data.upper()

    def download(self, title, pct, step, msgs):
        """A tela do download do Downloader a partir da linha de status do
        fliperos-downloader ("ROMs 3.5 GB of 9.6 GB, 18 peers; CHDs ...;
        2.4 MB/s, 3 h left"): uma barra por torrent, a velocidade e o tempo."""
        units = {"B": 1, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}

        def size(s):
            found = re.match(r"([\d.]+)\s*([KMGT]?)", s.replace(",", "."))
            return float(found.group(1)) * units[found.group(2) or "B"] if found else 0

        parts, speed, left = [], "-", "-"
        for line in [step] + msgs:
            found = re.match(r"^(\S+) (.+?) of (.+?)(?:, (\d+) peers)?(?: \((.+)\))?$", line)
            rate = re.match(r"^(.+)/s, (.+) left$", line)
            if rate:
                speed, left = rate.group(1) + "/s", rate.group(2)
            elif found:
                total = size(found.group(3))
                frac = size(found.group(2)) / total if total else 0
                parts.append((found.group(1).upper(), found.group(2), found.group(3), int(found.group(4) or 0),
                              min(1, frac)))
            elif line.strip():
                name, _, state = line.partition(" ")
                parts.append((name.upper(), state.upper(), "", 0, 1 if state == "done" else 0))
        return self.W.Download(title, parts[:2], pct, speed, left)

    # O laco -----------------------------------------------------------

    def menu_item(self, screen):
        """O item do menu do FliperOS sob o cursor, ou None em qualquer outra tela.
        O menu e o de titulo FliperOS com algum item conhecido: um item que entrou
        depois (o RetroAchievements) nao pode calar o marquee no menu todo (antes,
        com um item fora de MENU_ITEMS, nenhum mandava nada ao andar o cursor)."""
        if not isinstance(screen, self.W.Menu) or screen.mode != "menu" or screen.title != MENU_TITLE:
            return None
        values = [e[0] for e in screen.entries]
        if not values or not set(values) & set(MENU_ITEMS):
            return None
        return values[screen.cursor]

    def marquee(self, screen):
        """Manda ao marquee o item do menu sob o cursor quando ele muda (em
        segundo plano; sem o programa, ou nos prints, nada)."""
        if isinstance(screen, self.W.MarqueePicker):
            # O tema (ou a cor) sob o cursor tambem no ZeDMD (sem a abertura 3D:
            # troca rapido).
            args = screen.preview_args()
            if args != getattr(self, "marquee_theme", None) and not self.shots:
                self.marquee_theme = args
                self.tool("bg", "preview", *args)
            return
        self.marquee_theme = None
        item = self.menu_item(screen)
        if item == getattr(self, "marquee_item", None) or self.shots:
            return
        self.marquee_item = item
        if item is None:
            return
        self.tool("bg", "menu", item)

    @staticmethod
    def tool(*args):
        """O config/fliperos-marquee em segundo plano (sem ele, nada)."""
        try:
            import subprocess
            subprocess.Popen([PIXELCADE_TOOL] + list(args), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            pass

    def shot(self, name):
        if self.shots:
            self.count += 1
            self.app.fixed_time = 3.0
            self.app.save(self.screen, self.ctx, os.path.join(self.shots, "%03d-%s" % (self.count, name)))

    @staticmethod
    def which(screen):
        """Qual tela e: a classe e o titulo (o mesmo menu aberto de novo, depois
        de ligar um item, e a mesma tela)."""
        return type(screen).__name__, getattr(screen, "title", "")

    def opens_something(self, screen, value):
        """O item escolhido do menu principal sai do Setup para abrir o
        frontend, o desktop ou o shell (screens/main-menu.sh)?"""
        return (isinstance(screen, self.W.Menu) and screen.mode == "menu" and screen.title == MENU_TITLE
                and value in LAUNCH_VALUES)

    def answered(self, screen, result):
        """Guarda como a tela foi deixada, para a animacao da proxima."""
        import navfx
        action, value = (tuple(result) + (None,))[:2]
        if action == "back" or (action == "select" and value in BACK_VALUES):
            self.went = navfx.OUT
            self.app.play("back")
        elif action == "select":
            self.went = navfx.IN
            # Abrir o frontend, o desktop ou o shell: quem toca e o "Open game"
            # (o fliperos-tty1, ao abrir), nao o Enter por cima dele. Ouvir um
            # som do menu (OWN_SOUND_VALUES): quem toca e o Setup, so o do evento.
            if not self.opens_something(screen, value) and value not in OWN_SOUND_VALUES:
                self.app.play("enter")
        else:
            self.went = None
        self.shown = self.which(screen)
        self.snapshot = self.app.ui.copy() if self.went else None
        return result

    def leaving(self, screen):
        """(camada da tela que saiu, navfx.IN ou navfx.OUT) quando a passagem
        para screen se anima: a tela de antes ficou no video, foi deixada
        entrando ou voltando e esta e outra tela. Senao None: ligar um item e
        reabrir o mesmo menu, o primeiro menu, os prints."""
        went, snapshot, shown = self.went, self.snapshot, self.shown
        self.went = self.snapshot = None
        if not went or snapshot is None or self.shots or self.app.window is None:
            return None
        if shown == self.which(screen):
            return None
        return snapshot, went

    def ask(self, screen, name):
        """Mostra a tela e espera a resposta dela."""
        app = self.app
        leaving = self.leaving(screen)
        self.screen = screen
        app.flush()
        self.shot(name)
        self.marquee(screen)
        # Um aviso ou uma pergunta que abre: o som de alerta (Audio > Menu sounds).
        if isinstance(screen, (self.W.Message, self.W.YesNo, self.W.PackageBox)):
            app.play("alert")
        if leaving:
            app.swap(leaving[0], screen, self.ctx, leaving[1])
        redraw = True
        while True:
            # O Setup morto com a tela aberta (o painel web fechando o menu
            # para abrir um jogo, um SIGKILL): sem sair daqui, o servidor
            # ficava orfao e dono da placa, e nem o X do jogo nem a proxima
            # interface abriam.
            if os.getppid() != self.parent:
                raise SystemExit(0)
            for key in app.keys():
                if key == "quit":
                    return self.answered(screen, ("back", None))
                app.beep(key)
                result = screen.key(key)
                redraw = True
                if result:
                    return self.answered(screen, result)
                if key == "enter":
                    app.play("enter")      # um Enter que ficou na tela (um campo, um liga e desliga)
                self.marquee(screen)
            tick = getattr(screen, "tick", None)
            result = tick() if tick else None
            if result == "redraw":
                redraw = True
            elif result:
                return self.answered(screen, result)
            app.show(screen, self.ctx, redraw)
            redraw = False
            app.tick()

    def busy(self):
        """A ampulheta: num aviso de "aguarde" ou no progresso, e quando a
        tela respondida fica parada mais de 0,3 s (o Setup esta trabalhando
        antes da proxima)."""
        if isinstance(self.screen, self.W.Live) or (isinstance(self.screen, self.W.Message)
                                                   and not self.screen.wait):
            return True
        return self.screen is not None and time.monotonic() - self.replied > 0.3

    def put(self, screen, name):
        """Mostra a tela e volta na hora (um aviso, o progresso)."""
        self.screen = screen
        # O que estava no video saiu: a proxima pergunta nao anima a partir dele.
        self.went = self.snapshot = None
        self.shot(name)
        self.app.show(screen, self.ctx)

    def request(self):
        """O proximo pedido; enquanto ele nao chega, o fundo segue animado."""
        redraw = True
        while RS.encode() not in self.buf:
            if os.getppid() != self.parent:
                raise SystemExit(0)     # o Setup morreu
            ready, _, _ = select.select([self.req], [], [], 0)
            if ready:
                try:
                    self.buf += os.read(self.req, 65536)
                except BlockingIOError:
                    pass
                continue
            if self.app.window is not None:
                if getattr(self.screen, "cancelable", False):
                    # A captura do Button mapping: o Setup espera o controle,
                    # e o Esc do teclado vira o arquivo que a faz parar
                    # (fliperos-buttons capture --cancel).
                    if "esc" in self.app.keys():
                        open(os.path.join(self.dir, "cancel"), "w").close()
                else:
                    self.app.pygame.event.pump()
                # Uma tela que muda sozinha (o tempo do Button mapping).
                tick = getattr(self.screen, "tick", None)
                if tick and tick() == "redraw":
                    redraw = True
                self.app.show(self.screen, self.ctx, redraw, self.busy())
                redraw = False
            self.app.tick()
        record, self.buf = self.buf.split(RS.encode(), 1)
        return record.decode("utf-8", "replace").lstrip("\n").split(FS)

    def reply(self, rc, value=""):
        self.replied = time.monotonic()
        data = ("%d%s%s%s" % (rc, FS, value, RS)).encode()
        path = os.path.join(self.dir, "resp")
        deadline = time.monotonic() + 10
        while True:
            try:
                fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
                break
            except OSError as error:
                # Ainda ninguem lendo: o Setup abre o FIFO logo depois de pedir.
                if error.errno != errno.ENXIO or time.monotonic() > deadline:
                    return
                time.sleep(0.005)
        try:
            os.set_blocking(fd, True)
            os.write(fd, data)
        except OSError:
            pass
        finally:
            os.close(fd)

    # Os pedidos -------------------------------------------------------

    def handle(self, cmd, a):
        W = self.W
        if cmd in ("menu", "radio", "check"):
            title, text, current, style = plain(a[0]), plain(a[1]), a[2], a[3]
            # No seletor de pastas (browse) o nome fica inteiro: "Game (USA).zip"
            # e um arquivo, nao um nome com dica.
            entries = self.entries(a[4:], notes=style != "browse")
            if not entries:
                return 1, ""
            marked = current.split(",") if cmd == "check" else [current] if cmd == "radio" else []
            tiles, icons = {}, {}
            if style == "layout":
                # Buttons layout: "3-button games   [ ][ ][ ] / [1][2][3]" vira
                # o nome e o icone do painel com os botoes nas posicoes.
                fixed = []
                for value, label, hint, installed, blocked in entries:
                    cells = re.findall(r"\[(.)\]", label)
                    if len(cells) == 6:
                        tiles[value] = W.layout_tile([cells.index(str(n)) + 1 for n in range(1, 7) if str(n) in cells])
                        label = label.split("  ")[0].strip()
                    fixed.append((value, label, hint, installed, blocked))
                entries = fixed
            elif style == "panel":
                # Button mapping: quantos botoes tem o painel, cada numero com
                # o painel desenhado.
                tiles = {e[0]: W.panel_tile(int(e[0])) for e in entries if e[0].isdigit()}
            elif style == "visual":
                # Visual layout: cada formato de painel com o painel desenhado e cada
                # joypad com os botoes do videogame ("arcade4", "pad:xbox").
                for e in entries:
                    if e[0] in W.SHAPE_LAYOUT:
                        tiles[e[0]] = W.shape_tile(e[0])
                    elif e[0].startswith("pad:"):
                        tiles[e[0]] = W.pad_tile(e[0][4:])
            elif style == "type":
                # Type: o painel de arcade ou o joypad, cada um com a ilustracao dele.
                tiles = {"arcade": W.panel_tile(6), "pad": W.joypad_tile()}
            elif style == "controllers":
                # Controllers / Arcade panel: a lista dos controles ("P1 nome", "-- BT
                # nome", "P1+2 KB nome"); o "BT" vira o icone do sem fio, o "KB" o do
                # teclado e os outros o do fio.
                fixed = []
                for value, label, hint, installed, blocked in entries:
                    found = re.match(r"^(P\d+(?:\+\d+)?|--)( BT| KB)? (.*)$", label) if value.isdigit() else None
                    if found:
                        icons[value] = {" BT": "wireless", " KB": "keyboard"}.get(found.group(2), "wired")
                        label = "%s %s" % (found.group(1), found.group(3))
                    fixed.append((value, label, hint, installed, blocked))
                entries = fixed
            options = [(e[0], e[1]) for e in entries]
            if cmd == "radio" and style in ("people", "dots") and all(e[0].isdigit() for e in entries):
                # Ate quantos: as figuras acesas ate o valor.
                screen = W.Stepper(title, text, options, current if current in dict(options) else options[0][0], style)
            elif cmd == "check" and style == "controls":
                screen = W.ToggleGrid(title, text, [(v, label, "") for v, label in options], marked, 5, W.control_art)
            elif cmd == "check" and style == "years":
                screen = W.ToggleGrid(title, text, [(v, label, label[2:]) for v, label in options], marked, 6)
            elif cmd == "menu" and style == "slots":
                # Map controllers: as vagas de player em cartoes, duas por linha.
                screen = W.SlotGrid(title, entries, current)
                screen.watch = W.joystick_signature
            elif cmd == "radio" and (style == "marquee" or style.startswith("marquee-")):
                # Setup > Marquee > Game name (marquee) e as cores (marquee-mode,
                # -mono, -fit, -logo, -sat_method): a previa do painel de LED.
                screen = W.MarqueePicker(title, entries, current, text, style[8:] or "theme")
            elif cmd == "menu" and style in ("visual", "layout", "type"):
                # Type, Visual layout e Buttons layout: um seletor < desenho > (esquerda e
                # direita trocam o tipo, o painel, o joypad ou o layout dos botoes).
                screen = W.Picker(title, entries, current, text, tiles, wide=style == "visual")
            else:
                screen = W.Menu(title, entries, current, text, cmd, marked, tiles,
                                vertical=style in ("list", "controllers", "browse"), row_icons=icons,
                                fixed=style == "browse")
                if style == "controllers":
                    # Um controle ligado ou tirado: o Setup refaz a lista (124).
                    screen.watch = W.joystick_signature
            action, value = self.ask(screen, cmd)
            if action == "refresh":
                return 124, value
            if action != "select":
                return 1, ""
            if cmd == "check":
                return 0, ",".join(e[0] for e in entries if e[0] in value)
            return 0, value
        if cmd == "gallery":
            # titulo, texto, atual, os temas (o JSON do fliperos-theme list
            # --gallery) e os botoes ("valor GS rotulo GS icone GS dica").
            try:
                themes = [t for t in json.loads(a[3] or "[]") if isinstance(t, dict) and t.get("id")]
            except ValueError:
                themes = []
            buttons = [tuple((plain(arg).split(GS) + [""] * 3)[:4]) for arg in a[4:]]
            if not themes and not buttons:
                return 1, ""
            action, value = self.ask(W.ThemeGallery(plain(a[0]), themes, a[2], plain(a[1]), buttons), cmd)
            return (0, value) if action == "select" else (1, "")
        if cmd == "board":
            items = []
            for arg in a[4:]:
                key, name, kind, data, about = (plain(arg).split(GS) + [""] * 4)[:5]
                items.append((key, name, kind, self.tile(kind, data), about))
            if not items:
                return 1, ""
            cursor = max(0, [i[0] for i in items].index(a[2]) if a[2] in [i[0] for i in items] else 0)
            # a[3]: o arquivo do placar, que a contagem do Setup escreve
            # depois, e (depois do \x1c) o que o Enter faz (UI_BOARD_ENTER).
            score, _, enter = a[3].partition("\x1c")
            action, value = self.ask(W.FilterBoard(plain(a[0]), items, cursor, note=plain(a[1]), score=score,
                                                   enter=enter), cmd)
            return (0, value) if action == "select" else (1, "")
        if cmd == "grid":
            # titulo, texto, colunas ("valor|rotulo" separados por GS), opcoes
            # ("ask=valor;cursor=chave"), linhas ("chave GS rotulo GS coluna
            # marcada GS ajuda GS valores permitidos")... Status 2: a linha
            # foi marcada na coluna do ask (a chave e as marcas, numa linha
            # cada).
            columns = [tuple(c.split("|", 1)) for c in plain(a[2]).split(GS) if "|" in c]
            opts = dict(o.split("=", 1) for o in plain(a[3]).split(";") if "=" in o)
            rows = [tuple((plain(r).split(GS) + [""] * 5)[:6]) for r in a[4:]]
            if not columns or not rows:
                return 1, ""
            grid = W.Grid(plain(a[0]), plain(a[1]), columns, rows, ask=opts.get("ask", ""),
                          cursor=opts.get("cursor", ""), live=opts.get("live", "0") == "1",
                          levels=opts.get("levels", ""), enter=opts.get("enter", ""))
            action, value = self.ask(grid, cmd)
            if action == "ask":
                return 2, value
            if action == "enter":
                return 3, value
            return (0, value) if action == "select" else (1, "")
        if cmd == "yesno":
            screen = W.YesNo(plain(a[0]), self.lines(a[4:]), a[1], plain(a[2]).upper(), plain(a[3]).upper())
            action, value = self.ask(screen, cmd)
            return (0 if action == "select" and value == "yes" else 1), ""
        if cmd == "wizard":
            # titulo, icone, passo, posicao, texto, explicacao, quantos passos,
            # os passos ("id|rotulo|icone|estado") e os botoes ("valor|rotulo").
            n = int(a[6])
            steps = [tuple((plain(s).split("|") + [""] * 3)[:4]) for s in a[7:7 + n]]
            buttons = [tuple(plain(b).split("|", 1)) for b in a[7 + n:]]
            screen = W.WizardStep(plain(a[0]), a[1], a[2], plain(a[3]), self.lines([a[4]]), plain(a[5]), steps, buttons)
            action, value = self.ask(screen, cmd)
            return (0, value) if action == "select" else (1, "")
        if cmd == "package":
            # titulo e os campos "chave=valor" do card (ui_package).
            fields = [tuple(plain(arg).split("=", 1)) for arg in a[1:] if "=" in arg]
            action, value = self.ask(self.W.PackageBox(plain(a[0]), fields), cmd)
            return (0 if action == "select" and value == "yes" else 1), ""
        if cmd in ("msg", "info"):
            lines = self.lines(a[1:])
            kind = "error" if any(color == self.T.RED for _, color in lines) else "info"
            screen = W.Message(plain(a[0]), lines, kind, wait=cmd == "msg")
            if cmd == "msg":
                self.ask(screen, cmd)
            else:
                self.put(screen, cmd)
            return 0, ""
        if cmd == "input":
            # Com botoes (a partir de a[4], pares rotulo e explicacao): status
            # 3 para o primeiro, 4 para o segundo...
            buttons = [(" button%d" % i, plain(a[j]).upper(), plain(a[j + 1]))
                       for i, j in enumerate(range(4, len(a) - 1, 2)) if a[j]]
            # Todo campo com o teclado na tela, para o controle: aberto num
            # campo sem botoes, e pelo Enter no campo num com botoes.
            screen = W.Input(plain(a[0]), self.lines([a[1]]), a[2], a[3] == "password", action=buttons,
                             keyboard=True)
            action, value = self.ask(screen, cmd)
            for i, b in enumerate(buttons):
                if action == "select" and value == b[0]:
                    return 3 + i, ""
            return (0, value) if action == "select" else (1, "")
        if cmd == "timed":
            screen = W.Timed(plain(a[0]), self.lines(a[3:]), plain(a[2]), int(a[1]))
            action, _ = self.ask(screen, cmd)
            return {"select": 0, "timeout": 124}.get(action, 1), ""
        if cmd == "wait":
            # titulo, segundos (o intervalo da pergunta, nao um prazo), linhas.
            # Uma linha "@bar PCT" e a barra (a primeira sincronizacao da nuvem).
            pct, rest = None, []
            for arg in a[2:]:
                found = re.fullmatch(r"@bar (\d{1,3})", arg)
                if found:
                    pct = int(found.group(1))
                else:
                    rest.append(arg)
            screen = W.Waiting(plain(a[0]), self.lines(rest), int(a[1]), pct)
            action, _ = self.ask(screen, cmd)
            return {"select": 0, "timeout": 124}.get(action, 1), ""
        if cmd == "qr":
            # titulo, segundos, codigo, linhas de texto ate "--", e a matriz do QR.
            rest = a[3:]
            cut = rest.index("--") if "--" in rest else len(rest)
            screen = W.QrWait(plain(a[0]), self.lines(rest[:cut]), plain(a[2]), rest[cut + 1:], int(a[1]))
            action, _ = self.ask(screen, cmd)
            return {"select": 0, "timeout": 124}.get(action, 1), ""
        if cmd == "pager":
            self.ask(W.Pager(plain(a[0]), plain(a[1]), a[2] == "inicio", rpg=a[3:4] == ["rpg"]), cmd)
            return 0, ""
        if cmd == "progress":
            # titulo, alvo, porcento, etapa, rodape, estilo, mensagens...
            pct = int(a[2]) if a[2].isdigit() else 0
            msgs = [plain(m) for m in a[6:]]
            if a[5] == "download":
                self.put(self.download(plain(a[0]), pct, plain(a[3]), msgs), cmd)
            else:
                self.put(W.Live(plain(a[0]), plain(a[1]), pct, plain(a[3]), plain(a[4]), msgs), cmd)
            return 0, ""
        if cmd == "capture":
            # titulo, jogador, comando, numero, total, segundos, botoes do
            # painel, ja apertados...
            buttons = int(a[6]) if len(a) > 6 and a[6].isdigit() else 6
            self.put(W.Capture(plain(a[0]), int(a[1]), a[2], a[7:], int(a[3]), int(a[4]), int(a[5]), int(a[5]),
                               buttons), cmd)
            return 0, ""
        if cmd == "confirmcapture":
            # titulo, jogador, accept|cancel, segundos
            seconds = int(a[3]) if len(a) > 3 and a[3].isdigit() else 10
            self.put(W.ConfirmCapture(plain(a[0]), int(a[1]), a[2], seconds), cmd)
            return 0, ""
        if cmd == "padcapture":
            # titulo, jogador, comando, numero, tipo, nome do controle,
            # "comando=elemento" dos feitos...
            done = dict(d.split("=", 1) for d in a[6:] if "=" in d)
            self.put(W.PadCapture(plain(a[0]), int(a[1]), a[2], int(a[3]), a[4], plain(a[5]), done), cmd)
            return 0, ""
        if cmd == "layout":
            # titulo, botoes do jogo, padrao (1 = oferecer), posicoes ja postas...
            order = [int(p) for p in a[3:] if p.isdigit()]
            action, value = self.ask(W.LayoutEdit(plain(a[0]), int(a[1]), order, a[2] == "1"), cmd)
            return (0, str(value)) if action == "select" else (1, "")
        if cmd == "keywait":
            deadline = time.monotonic() + float(a[0])
            while time.monotonic() < deadline:
                if self.app.keys():
                    return 0, ""
                self.app.show(self.screen, self.ctx, False)
                self.app.tick()
            return 1, ""
        if cmd == "suspend":
            self.went = self.snapshot = None
            self.app.close()
            return 0, ""
        if cmd == "resume":
            self.went = self.snapshot = None
            if self.app.window is None:
                self.app.open()
            self.app.show(self.screen, self.ctx)
            return 0, ""
        if cmd == "orient":
            # A orientacao do monitor mudou em Video Setup: a imagem gira ja
            # (e a camada guardada seria de outro tamanho).
            self.went = self.snapshot = None
            self.app.set_orientation(a[0])
            self.app.show(self.screen, self.ctx)
            return 0, ""
        if cmd == "ping":
            return 0, ""
        if cmd == "sounds":
            # Audio > Menu sounds mudou: o arquivo e o volume dos eventos sao lidos de novo.
            if not self.app.headless:
                self.app.load_sounds()
            return 0, ""
        return 2, ""

    def run(self):
        while True:
            fields = self.request()
            if len(fields) < 3:
                continue
            cmd, self.ctx["status"], self.ctx["version"] = fields[0], fields[1], fields[2]
            if cmd == "quit":
                self.reply(0)
                return
            try:
                rc, value = self.handle(cmd, fields[3:])
            except (IndexError, ValueError):
                rc, value = 2, ""
            self.reply(rc, value)


def main(App, args):
    def stop(*_):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    headless = os.environ.get("FLIPEROS_GUI_HEADLESS") == "1"
    app = App(False, headless, args.bg, os.environ.get("FLIPEROS_GUI_KEYS", "").split())
    # Um fundo por abertura do menu, nunca o mesmo da vez anterior: o ultimo
    # fica ao lado da pasta do servidor (que o Setup refaz a cada abertura).
    import background

    last = os.path.join(os.path.dirname(os.path.abspath(args.serve)), "gui-background")
    try:
        with open(last) as f:
            previous = f.read().strip()
    except OSError:
        previous = None
    # gui-background-next: um fundo pedido para a proxima abertura (stars,
    # snow, water, fire ou smoke), usado uma vez.
    try:
        with open(last + "-next") as f:
            wanted = f.read().strip()
        os.remove(last + "-next")
    except OSError:
        wanted = ""
    if not args.bg:
        if wanted in background.BACKGROUNDS:
            app.bg = background.pick(wanted, seed=os.getpid())
        else:
            app.bg = background.pick(exclude=previous)
    try:
        with open(last, "w") as f:
            f.write(getattr(app.bg, "name", ""))
    except OSError:
        pass
    try:
        if not headless:
            app.load_sounds()
        server = Server(app, args.serve)
        # O Setup espera este arquivo para comecar a pedir telas.
        open(os.path.join(args.serve, "ready"), "w").close()
        server.run()
    finally:
        app.close()
        app.pygame.quit()
    return 0
