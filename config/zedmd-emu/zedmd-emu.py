#!/usr/bin/env python3
"""zedmd-emu: o ZeDMD do gabinete emulado, para ver o marquee sem a placa.

Emula a placa que esta no gabinete (ESP32 comum + CH340, firmware ZeDMD 5.1.8,
painel 128x32, pacote USB de 32 bytes, brilho 2), com os valores que ela mesma
respondeu no handshake. O dmdserver de verdade (o ~/zedmd do Setup > Extras,
libzedmd 0.10) fala com o emulador por um pty, byte a byte, como falaria com
/dev/zedmd: nada do caminho do FliperOS muda (fliperos-marquee -> fliperos-dmd
-> TCP 6789 -> dmdserver -> serial).

O que e emulado, portado do firmware (PPUC/ZeDMD v5.1.8, src/main.cpp):
  - Task_ReadSerial: espera "FRAME" byte a byte, le pacotes de 32 bytes,
    responde "ZeDMDA" a cada um (o host so manda o proximo depois do ACK),
    "ZeDMDF" com payload > 1152, buffer de RX de 160 bytes (o que passa cai),
    vTaskDelay(1) de 1 ms quando nao ha dados;
  - HandleData: o mesmo automato (ZeDMD + comando + tamanho + compressao),
    handshake de 64 bytes, brilho, ordem RGB, keep alive, salvar, reset...;
  - 12 buffers em anel (AcquireNextBuffer bloqueia a serial quando o desenho
    atrasa), descompressao miniz/zlib com limite de 2048 bytes, zonas de 8x4
    em RGB565 desenhadas direto no painel (ESP32 sem PSRAM: um so buffer de
    desenho, o RenderFrame nao sincroniza nada, da para ver a zona chegando);
  - sem dados por 5 s: o protetor de tela do firmware (tela preta e o
    "throbber" vermelho girando no canto);
  - o painel HUB75 (ESP32-HUB75-MatrixPanel-DMA): RGB565 -> 888, a tabela
    CIE 1931 da biblioteca (os tons mais escuros apagam), 8 bits por cor.
O link (UART a 921600 + a latencia USB do CH340) foi calibrado pela placa do
gabinete com o tools/zedmd-emu/bench.py: mesmos quadros, mesmos tempos.

Instalado em /usr/local/lib/fliperos/zedmd-emu; o painel web o abre e fecha
(Setup > Marquee > ZeDMD emulator), pelo fliperos-zedmd-emu.service, que para
o fliperos-zedmd da placa enquanto o emulador esta aberto. A mao (com a placa
desligada ou o fliperos-zedmd parado):
  python3 zedmd-emu.py              abre o emulador e o servico do marquee
  python3 zedmd-emu.py --no-daemon  so o emulador; mostra o pty para outro uso
Pagina: http://fliperos.local/zedmd (pelo painel) ou http://IP-DO-GABINETE:8789/
O tools/zedmd-emu/bench.py mede o link, na placa e aqui.
"""
import argparse
import base64
import collections
import http.server
import json
import os
import pty
import signal
import socket
import subprocess
import sys
import threading
import time
import tty
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))

# -- A placa do gabinete (handshake lido dela em 2026-12-11) ----------------
W, H = 128, 32
FW = (5, 1, 8)
USB_PACKAGE_SIZE = 32          # usbPackageSizeMultiplier 1
BRIGHTNESS = 2                 # 0..15 (lumval)
RGB_MODE = 0
Y_OFFSET = 0
PANEL_CLKPHASE = 0
PANEL_DRIVER = 0
PANEL_I2SSPEED = 8
PANEL_LATCH_BLANKING = 2
PANEL_MIN_REFRESH = 30
UDP_DELAY = 5
SHORT_ID = 23343
DEVICE_TYPE = 0                # ESP32

ZONE_W, ZONE_H = W // 16, H // 8
ZONES_PER_ROW = W // ZONE_W
NUM_BUFFERS = 12               # ESP32 sem PSRAM
BUFFER_SIZE = 1152
UNCOMPRESS_MAX = 2048
RX_BUFFER = USB_PACKAGE_SIZE + 128
SERIAL_TIMEOUT = 0.008
CONNECTION_TIMEOUT = 5.0
LUMVAL = (0, 2, 4, 7, 11, 18, 30, 40, 50, 65, 80, 100, 125, 160, 200, 255)

CTRL = b'ZeDMD'
FRAME = b'FRAME'
ACK = CTRL + b'A'
NACK = CTRL + b'F'

# -- O link: UART 921600 8N1 e o CH340 na USB ------------------------------
BAUD = 921600
BYTE_T = 10.0 / BAUD
# Latencia USB de ida (host -> CH340 -> UART) e de volta (UART -> CH340 ->
# host). Calibradas pelo bench.py contra a placa real (ver --calibrate).
USB_OUT = float(os.environ.get('ZEDMD_EMU_USB_OUT_MS', '0.6')) / 1000
USB_IN = float(os.environ.get('ZEDMD_EMU_USB_IN_MS', '1.5')) / 1000
# Custo do desenho no ESP32 (descompressao + drawPixel da DMA).
RENDER_ZONE = 0.000025
RENDER_BUF = 0.00015

mono = time.monotonic


def tick_wait(t0):
    """vTaskDelay(1): ate o proximo tick de 1 ms do FreeRTOS."""
    now = mono()
    nxt = t0 + (int((now - t0) / 0.001) + 1) * 0.001
    time.sleep(max(0.0, nxt - now))


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.c = collections.Counter()
        self.busy = 0.0          # segundos com pacote em transito
        self.start = mono()

    def add(self, k, n=1):
        with self.lock:
            self.c[k] += n


class Link:
    """O pty visto do lado do ESP32: bytes chegam no ritmo da UART."""

    def __init__(self, master, stats):
        self.master = master
        self.stats = stats
        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)
        self.pending = collections.deque()   # (t_inicio, bytes) ainda no fio
        self.rx = bytearray()                # Serial RX buffer do ESP32
        self.wire_free = 0.0
        self.tx_free = 0.0
        self.out = []                        # (t, bytes) para o host
        self.out_cond = threading.Condition()
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._writer, daemon=True).start()

    def _reader(self):
        while True:
            try:
                data = os.read(self.master, 4096)
            except OSError:
                time.sleep(0.05)
                continue
            if not data:
                time.sleep(0.01)
                continue
            now = mono()
            with self.cond:
                start = max(now + USB_OUT, self.wire_free)
                self.wire_free = start + len(data) * BYTE_T
                self.pending.append([start, bytes(data)])
                self.stats.add('bytes_in', len(data))
                self.cond.notify_all()

    def _pull(self):
        """Passa ao RX os bytes que ja atravessaram o fio; o que nao cabe cai."""
        now = mono()
        while self.pending:
            start, data = self.pending[0]
            n = min(len(data), int((now - start) / BYTE_T))
            if n <= 0:
                break
            room = RX_BUFFER - len(self.rx)
            if room < n:
                self.stats.add('rx_overflow', n - max(room, 0))
            self.rx += data[:max(0, min(n, room))]
            if n == len(data):
                self.pending.popleft()
            else:
                self.pending[0] = [start + n * BYTE_T, data[n:]]
                break

    def available(self):
        with self.lock:
            self._pull()
            return len(self.rx)

    def read(self, n):
        with self.lock:
            self._pull()
            d = bytes(self.rx[:n])
            del self.rx[:n]
            return d

    def wait_bytes(self, n, timeout):
        """Serial.readBytes: espera ate n bytes ou o timeout."""
        end = mono() + timeout
        while self.available() < n and mono() < end:
            time.sleep(0.0002)
        return self.read(n)

    def clear_rx(self):
        with self.lock:
            self._pull()
            self.rx.clear()

    def write(self, data):
        """Serial.write + Serial.flush: o ESP32 espera o fio esvaziar."""
        now = mono()
        start = max(now, self.tx_free)
        done = start + len(data) * BYTE_T
        self.tx_free = done
        with self.out_cond:
            self.out.append((done + USB_IN, bytes(data)))
            self.out_cond.notify()
        time.sleep(max(0.0, done - mono()))

    def _writer(self):
        while True:
            with self.out_cond:
                while not self.out:
                    self.out_cond.wait()
                t, data = self.out[0]
                dt = t - mono()
                if dt > 0:
                    self.out_cond.wait(dt)
                    continue
                self.out.pop(0)
            try:
                os.write(self.master, data)
                self.stats.add('bytes_out', len(data))
            except OSError:
                pass


class Panel:
    """O framebuffer do painel HUB75 (o que a DMA esta acendendo)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.fb = bytearray(W * H * 3)
        self.version = 0
        self.brightness = BRIGHTNESS
        self.rgb_mode = RGB_MODE
        # RGB565 -> 888 como a biblioteca (color565to888).
        lut = []
        for v in range(65536):
            r = ((((v >> 11) & 0x1F) * 527) + 23) >> 6
            g = ((((v >> 5) & 0x3F) * 259) + 33) >> 6
            b = (((v & 0x1F) * 527) + 23) >> 6
            lut.append(bytes((r, g, b)))
        self.lut565 = lut

    def zone565(self, idx, data):
        if idx >= (W // ZONE_W) * (H // ZONE_H):
            return
        y0 = (idx // ZONES_PER_ROW) * ZONE_H + Y_OFFSET
        x0 = (idx % ZONES_PER_ROW) * ZONE_W
        lut = self.lut565
        with self.lock:
            for y in range(ZONE_H):
                row = data[y * ZONE_W * 2:(y + 1) * ZONE_W * 2]
                px = b''.join(lut[row[i] | (row[i + 1] << 8)] for i in range(0, len(row) - 1, 2))
                o = ((y0 + y) * W + x0) * 3
                self.fb[o:o + len(px)] = px
            self.version += 1

    def clear_zone(self, idx):
        y0 = (idx // ZONES_PER_ROW) * ZONE_H + Y_OFFSET
        x0 = (idx % ZONES_PER_ROW) * ZONE_W
        with self.lock:
            for y in range(ZONE_H):
                o = ((y0 + y) * W + x0) * 3
                self.fb[o:o + ZONE_W * 3] = bytes(ZONE_W * 3)
            self.version += 1

    def clear(self):
        with self.lock:
            self.fb[:] = bytes(len(self.fb))
            self.version += 1

    def fill(self, rgb):
        with self.lock:
            self.fb[:] = bytes(rgb) * (W * H)
            self.version += 1

    def pixel(self, x, y, rgb):
        with self.lock:
            o = (y * W + x) * 3
            self.fb[o:o + 3] = bytes(rgb)
            self.version += 1

    def snapshot(self):
        with self.lock:
            return self.version, bytes(self.fb)


class ZeDMD:
    """O firmware 5.1.8 no ESP32 (USB UART, sem PSRAM)."""

    def __init__(self, link, panel, stats):
        self.link, self.panel, self.stats = link, panel, stats
        self.t0 = mono()
        self.lock = threading.Lock()
        self.buffers = [b''] * NUM_BUFFERS
        self.sizes = [0] * NUM_BUFFERS
        self.compressed = [False] * NUM_BUFFERS
        self.current = NUM_BUFFERS - 1
        self.last = NUM_BUFFERS - 1
        self.processing = NUM_BUFFERS - 1
        self.transport_active = False
        self.logo_active = True
        self.logo_wait = 0
        self.last_data = 0.0
        self.throbber = [0] * 6
        self.throbber_step = 0
        self.debug = 0
        self.restarting = 0.0
        # Estado do HandleData.
        self.num_ctrl = 0
        self.header = 0
        self.command = 0
        self.payload_size = 0
        self.payload_missing = 0
        self.payload_compressed = False
        self.cur_buf = bytearray()
        self.settings = dict(usb_package=USB_PACKAGE_SIZE, brightness=BRIGHTNESS, rgb_mode=RGB_MODE,
                             y_offset=Y_OFFSET, clkphase=PANEL_CLKPHASE, driver=PANEL_DRIVER,
                             i2sspeed=PANEL_I2SSPEED, latch=PANEL_LATCH_BLANKING,
                             min_refresh=PANEL_MIN_REFRESH, udp_delay=UDP_DELAY, transport=0)
        threading.Thread(target=self.task_read_serial, daemon=True).start()
        threading.Thread(target=self.loop, daemon=True).start()

    # -- buffers em anel (AcquireNextBuffer & cia.) --
    def acquire_next_buffer(self):
        t = mono()
        while True:
            with self.lock:
                if self.current == self.last and (self.current + 1) % NUM_BUFFERS != self.processing:
                    self.current = (self.current + 1) % NUM_BUFFERS
                    if mono() - t > 0.0005:
                        self.stats.add('ring_wait_ms', int((mono() - t) * 1000))
                    return
            time.sleep(0.001)

    def mark_done(self, data, size, compressed):
        with self.lock:
            self.buffers[self.current] = bytes(data)
            self.sizes[self.current] = size
            self.compressed[self.current] = compressed
            self.last = self.current

    def acquire_processing(self):
        with self.lock:
            if self.processing != self.current and (
                    (self.processing + 1) % NUM_BUFFERS != self.current or self.current == self.last):
                self.processing = (self.processing + 1) % NUM_BUFFERS
                return True
            return False

    def queued(self):
        with self.lock:
            return (self.last - self.processing) % NUM_BUFFERS

    # -- HandleData --
    def handshake(self):
        r = bytearray(64 - 6)
        r[0:4] = CTRL[:4]
        r[4], r[5] = W & 0xff, W >> 8
        r[6], r[7] = H & 0xff, H >> 8
        r[8], r[9], r[10] = FW
        pkg = self.settings['usb_package']
        r[11], r[12] = pkg & 0xff, (pkg >> 8) & 0xff
        r[13] = self.settings['brightness']
        r[14] = self.settings['rgb_mode']
        r[15] = self.settings['y_offset']
        r[16] = self.settings['clkphase']
        r[17] = self.settings['driver']
        r[18] = self.settings['i2sspeed']
        r[19] = self.settings['latch']
        r[20] = self.settings['min_refresh']
        r[21] = self.settings['udp_delay']
        r[22] = 0
        r[23], r[24] = SHORT_ID & 0xff, SHORT_ID >> 8
        r[25] = DEVICE_TYPE
        r[57] = ord('R')
        self.link.write(r)
        self.stats.add('handshakes')

    def handle_data(self, p, n):
        """Devolve 0 (ACK e continua), 1 (ACK e espera FRAME), 2 (erro), 3 (ja respondeu)."""
        pos = 0
        completed = False
        no_more = (5, 22, 23, 27, 28, 29, 40, 41, 42, 43, 44, 45, 46, 47, 48)

        def byte(i):
            return p[i] if i < len(p) else 0

        while pos < n or (completed and self.command not in no_more):
            completed = False
            if self.num_ctrl < 5:
                if byte(pos) == CTRL[self.num_ctrl]:
                    self.num_ctrl += 1
                else:
                    self.num_ctrl = 0
                pos += 1
                continue
            if self.header == 0:
                self.command = byte(pos); pos += 1; self.header = 1; continue
            if self.header == 1:
                self.payload_size = byte(pos) << 8; pos += 1; self.header = 2; continue
            if self.header == 2:
                self.payload_size |= byte(pos); pos += 1
                self.payload_missing = self.payload_size; self.header = 3; continue
            if self.header == 3:
                self.payload_compressed = bool(byte(pos)); pos += 1; self.header = 4
                completed = True
                continue
            # header == 4: o comando
            if self.payload_size > BUFFER_SIZE:
                self.header = self.num_ctrl = 0
                self.stats.add('payload_too_big')
                return 2
            c = self.command
            self.stats.add('cmd_%02x' % c)

            def done():
                self.header = 0
                self.num_ctrl = 0

            if c == 0x0c:
                done(); self.handshake(); return 1
            if c == 22:
                self.settings['brightness'] = byte(pos); pos += 1
                self.panel.brightness = self.settings['brightness']; done(); return 1
            if c == 23:
                self.settings['rgb_mode'] = byte(pos); pos += 1
                self.panel.rgb_mode = self.settings['rgb_mode']; done(); return 1
            if c in (27, 28, 29):
                take = min(self.payload_missing, n - pos)
                pos += take
                self.payload_missing -= take
                if self.payload_missing > 0:
                    break
                done(); return 1
            if c == 30:
                self.link.write(ACK); done(); self.stats.add('save_settings'); return 3
            if c == 31:
                self.link.write(ACK); done(); self.restart(); return 3
            if c in (40, 41, 42, 43, 44, 45, 46, 47, 48):
                key = {40: 'clkphase', 41: 'i2sspeed', 42: 'latch', 43: 'min_refresh', 44: 'driver',
                       45: 'transport', 46: 'udp_delay', 47: 'usb_package', 48: 'y_offset'}[c]
                v = byte(pos); pos += 1
                self.settings[key] = v * 32 if key == 'usb_package' else v
                done(); return 1
            if c == 16:
                self.link.write(ACK); done()
                threading.Thread(target=self.led_test, daemon=True).start()
                return 3
            if c == 10:
                self.acquire_next_buffer(); self.mark_done(b'\0\0', 2, False); done(); return 1
            if c == 11:
                self.last_data = mono(); done(); return 1
            if c in (98, 99):
                self.debug = c - 98; done(); return 1
            if c == 5:
                if self.payload_missing == self.payload_size:
                    self.acquire_next_buffer()
                    self.cur_buf = bytearray()
                take = min(self.payload_missing, n - pos)
                self.cur_buf += p[pos:pos + take]
                pos += take
                self.payload_missing -= take
                if self.payload_missing > 0:
                    break
                self.mark_done(self.cur_buf, self.payload_size, self.payload_compressed)
                self.stats.add('zone_payloads')
                done()
                continue
            if c == 6:
                self.last_data = mono(); self.stats.add('render_frames'); done(); return 1
            done(); return 1
        return 0

    def task_read_serial(self):
        link = self.link
        connected = False
        while True:
            no_data = 0
            nf = 0
            while nf < 5:
                if self.restarting > mono():
                    link.clear_rx(); time.sleep(0.01); continue
                if link.available():
                    b = link.read(1)[0]
                    nf = nf + 1 if b == FRAME[nf] else 0
                else:
                    no_data += 1
                    if no_data > 5000:
                        self.transport_active = False
                        no_data = 0
                    tick_wait(self.t0)
            expected = self.settings['usb_package'] - 5
            self.transport_active = True
            no_data = 0
            while True:
                avail = link.available()
                if avail >= expected or (not connected and avail >= 9):
                    t_pkg = mono()
                    data = link.wait_bytes(expected, SERIAL_TIMEOUT)
                    pkg = self.settings['usb_package']
                    padded = data + bytes(max(0, pkg - len(data)))
                    result = self.handle_data(padded, len(data))
                    expected = pkg
                    self.stats.add('packages')
                    if result == 2:
                        link.write(NACK)
                        self.stats.add('nacks')
                        time.sleep(0.004)
                        link.clear_rx()
                        break
                    connected = True
                    if result == 3:
                        break
                    link.write(ACK)
                    self.stats.add('acks')
                    with self.stats.lock:
                        self.stats.busy += mono() - t_pkg
                    if result == 1:
                        break
                    no_data = 0
                else:
                    no_data += 1
                    if no_data > 5000:
                        self.transport_active = False
                        break
                    tick_wait(self.t0)

    def restart(self):
        """Restart(): o ESP32 reinicia (~1,5 s sem responder) e volta ao logo."""
        self.stats.add('restarts')
        self.restarting = mono() + 1.5
        self.panel.clear()
        with self.lock:
            self.current = self.last = self.processing = NUM_BUFFERS - 1
        self.header = self.num_ctrl = 0
        self.transport_active = False
        self.logo_active = True
        self.logo_wait = 0
        self.last_data = 0.0

    def led_test(self):
        for rgb in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
            self.panel.fill(rgb)
            time.sleep(1.0)
        self.panel.clear()
        self.restart()

    def render_buffer(self, i):
        size, data, comp = self.sizes[i], self.buffers[i], self.compressed[i]
        if size == 2 and data[:2] == b'\xff\xff':
            return
        if size == 2 and data[:2] == b'\0\0':
            self.panel.clear()
            return
        if comp:
            try:
                d = zlib.decompressobj()
                buf = d.decompress(data[:size], UNCOMPRESS_MAX)
                if d.unconsumed_tail:
                    self.stats.add('miniz_errors')
                    return
            except zlib.error:
                self.stats.add('miniz_errors')
                return
        else:
            buf = data[:size]
        t = mono()
        pos = 0
        zones = 0
        zsize = ZONE_W * ZONE_H * 2
        while pos < len(buf):
            idx = buf[pos]
            pos += 1
            if idx >= 128:
                self.panel.clear_zone(idx - 128)
            else:
                self.panel.zone565(idx, buf[pos:pos + zsize])
                pos += zsize
            zones += 1
        self.stats.add('zones', zones)
        spent = mono() - t
        cost = RENDER_BUF + zones * RENDER_ZONE
        if cost > spent:
            time.sleep(cost - spent)

    def loop(self):
        while True:
            if self.restarting > mono():
                time.sleep(0.05)
                continue
            if not self.transport_active:
                if not self.logo_active:
                    self.logo_active = True
                    self.logo_wait = 199
                if self.logo_wait < 201:
                    self.logo_wait += 1
                if self.logo_wait == 200:
                    # ScreenSaver(): tela preta e o throbber vermelho.
                    self.panel.clear()
                    self.throbber = [48, 0, 0, 0, 0, 0]
                self.draw_throbber()
                time.sleep(0.2)
                continue
            if self.last_data > 0 and mono() - self.last_data > CONNECTION_TIMEOUT:
                self.transport_active = False
                continue
            if self.logo_active:
                self.panel.clear()
                self.logo_active = False
            if self.acquire_processing():
                self.render_buffer(self.processing)
            else:
                tick_wait(self.t0)

    def draw_throbber(self):
        a, b = tuple(self.throbber[0:3]), tuple(self.throbber[3:6])
        x, y = W - 3, H - 3
        self.panel.pixel(x, y, a)
        ring = [(W - 4, H - 4), (W - 3, H - 4), (W - 2, H - 4), (W - 2, H - 3), (W - 2, H - 2),
                (W - 3, H - 2), (W - 4, H - 2), (W - 4, H - 3)]
        s = self.throbber_step
        self.panel.pixel(*ring[s], b)
        self.panel.pixel(*ring[(s + 1) % 8], a)
        self.throbber_step = (s + 1) % 8


# -- A pagina --------------------------------------------------------------
PAGE = open(os.path.join(HERE, 'viewer.html'), encoding='utf-8').read() if os.path.exists(
    os.path.join(HERE, 'viewer.html')) else '<p>viewer.html missing</p>'


def make_handler(panel, emu, stats, info):
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path in ('/', '/index.html'):
                body = PAGE.encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == '/stream':
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Cache-Control', 'no-cache')
                self.end_headers()
                last = -1
                last_stats = 0.0
                prev_c = collections.Counter()
                prev_t = mono()
                try:
                    while True:
                        v, fb = panel.snapshot()
                        if v != last:
                            last = v
                            msg = 'event: fb\ndata: %s\n\n' % base64.b64encode(fb).decode()
                            self.wfile.write(msg.encode())
                            self.wfile.flush()
                        now = mono()
                        if now - last_stats > 0.5:
                            with stats.lock:
                                c = collections.Counter(stats.c)
                                busy = stats.busy
                                stats.busy = 0.0
                            dt = now - prev_t
                            rate = {k: round((c[k] - prev_c[k]) / dt, 1) for k in
                                    ('render_frames', 'packages', 'bytes_in', 'zones', 'acks')}
                            prev_c, prev_t, last_stats = c, now, now
                            s = dict(info, rate=rate, total=dict(c), link_busy=round(min(1.0, busy / dt), 3),
                                     queued=emu.queued(), active=emu.transport_active,
                                     settings=emu.settings, brightness=panel.brightness,
                                     rgb_mode=panel.rgb_mode, lumval=LUMVAL[panel.brightness & 15],
                                     uptime=round(now - stats.start))
                            self.wfile.write(('event: stats\ndata: %s\n\n' % json.dumps(s)).encode())
                            self.wfile.flush()
                        time.sleep(1 / 60)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    return
            self.send_response(404)
            self.send_header('Content-Length', '0')
            self.end_headers()
    return H


def build_shim():
    src = os.path.join(HERE, 'shim.c')
    cache = os.path.join(os.path.expanduser('~'), '.cache', 'zedmd-emu')
    os.makedirs(cache, exist_ok=True)
    so = os.path.join(cache, 'shim.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        subprocess.check_call(['gcc', '-shared', '-fPIC', '-O2', '-o', so, src, '-ldl'])
    return so


def port_busy(port):
    s = socket.socket()
    try:
        s.settimeout(0.3)
        return s.connect_ex(('127.0.0.1', port)) == 0
    finally:
        s.close()


def main():
    ap = argparse.ArgumentParser(description='ZeDMD 5.1.8 (ESP32 128x32) emulado, com a pagina dos LEDs')
    ap.add_argument('--http', type=int, default=8789, help='porta da pagina (8789)')
    ap.add_argument('--no-daemon', action='store_true', help='nao abrir o fliperos-marquee zedmd-daemon')
    ap.add_argument('--pty-link', help='criar um link para o pty neste caminho (ex.: /tmp/zedmd-emu)')
    args = ap.parse_args()

    # O dmdserver da placa acabou de parar (o servico do painel o para antes):
    # a porta pode levar um instante para soltar.
    for _ in range(25):
        if args.no_daemon or not port_busy(6789):
            break
        time.sleep(0.2)
    if not args.no_daemon and port_busy(6789):
        sys.exit('zedmd-emu: a porta 6789 ja tem um dmdserver (o fliperos-zedmd com a placa?).\n'
                 '  Desligue a placa ou: sudo systemctl stop fliperos-zedmd')

    shim = build_shim()
    master, slave = pty.openpty()
    tty.setraw(slave)
    dev = os.ttyname(slave)
    if args.pty_link:
        try:
            os.unlink(args.pty_link)
        except FileNotFoundError:
            pass
        os.symlink(dev, args.pty_link)

    stats = Stats()
    link = Link(master, stats)
    panel = Panel()
    emu = ZeDMD(link, panel, stats)
    info = {'device': dev, 'firmware': '%d.%d.%d' % FW, 'width': W, 'height': H,
            'usb_out_ms': USB_OUT * 1000, 'usb_in_ms': USB_IN * 1000}

    srv = http.server.ThreadingHTTPServer(('0.0.0.0', args.http), make_handler(panel, emu, stats, info))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    try:
        ip = subprocess.run(['hostname', '-I'], capture_output=True, text=True).stdout.split()[0]
    except Exception:
        ip = 'IP-DO-GABINETE'
    print('zedmd-emu: ZeDMD %s %dx%d em %s' % (info['firmware'], W, H, dev), flush=True)
    print('zedmd-emu: LD_PRELOAD=%s' % shim, flush=True)
    print('zedmd-emu: pagina http://%s:%d/' % (ip, args.http), flush=True)

    child = None
    if not args.no_daemon:
        env = dict(os.environ, ZEDMD_DEVICE=dev, LD_PRELOAD=shim)
        child = subprocess.Popen(['/opt/fliperos/bin/fliperos-marquee', 'zedmd-daemon'], env=env,
                                 start_new_session=True)
        print('zedmd-emu: fliperos-marquee zedmd-daemon (pid %d) com Device=%s' % (child.pid, dev), flush=True)

    def stop(*_):
        if child and child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(5)
            except Exception:
                pass
        if args.pty_link:
            try:
                os.unlink(args.pty_link)
            except OSError:
                pass
        os._exit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while True:
        if child and child.poll() is not None:
            print('zedmd-emu: o dmdserver saiu (%s); o painel fica no protetor de tela' % child.returncode,
                  flush=True)
            child = None
        time.sleep(1)


if __name__ == '__main__':
    main()
