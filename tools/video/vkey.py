#!/usr/bin/env python3
"""Um teclado virtual (uinput) para gravar o Setup no tubo do gabinete: as
telas aceitam teclado como o controle, e as que so aceitam teclado (a grade
da Geometry, do Switchres) tambem. Roda no gabinete, como root, sem
dependencias. Le o roteiro no stdin, uma linha por passo:

    key NOME [SEGUNDOS]     aperta e solta (NOME: up down left right enter
                            esc pageup pagedown delete; no frontend: tab,
                            f = favorito, v = Start, troca a vista; pause
                            abre o menu OSD sobre o jogo)
    sleep SEGUNDOS          espera
    mark TEXTO              escreve "mark SEGUNDOS TEXTO" no stdout (o tempo
                            desde o comeco, para cortar o video depois)
    waitproc NOME [MAX]     espera um processo NOME abrir (a grade da
                            Geometry demora: antes dela, as teclas vao ao tty)
    waitgone NOME [MAX]     espera o processo NOME fechar

    python3 vkey.py < roteiro.txt
"""
import fcntl
import os
import struct
import sys
import time

EV_SYN, EV_KEY = 0x00, 0x01
KEYS = {"esc": 1, "enter": 28, "up": 103, "pageup": 104, "left": 105, "right": 106, "down": 108,
        "pagedown": 109, "delete": 111, "tab": 15, "f": 33, "v": 47, "pause": 119}
EVENT = struct.Struct("llHHi")
UI_DEV_CREATE, UI_DEV_DESTROY = (ord("U") << 8) | 1, (ord("U") << 8) | 2
UI_SET_EVBIT = (1 << 30) | (4 << 16) | (ord("U") << 8) | 100
UI_SET_KEYBIT = (1 << 30) | (4 << 16) | (ord("U") << 8) | 101


def running(name):
    for pid in os.listdir("/proc"):
        try:
            with open("/proc/%s/comm" % pid) as f:
                if f.read().strip() == name:
                    return True
        except OSError:
            pass
    return False


def wait_for(name, present, limit):
    end = time.time() + limit
    while running(name) != present and time.time() < end:
        time.sleep(0.1)


def main():
    fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
    fcntl.ioctl(fd, UI_SET_EVBIT, EV_KEY)
    for code in KEYS.values():
        fcntl.ioctl(fd, UI_SET_KEYBIT, code)
    os.write(fd, struct.pack("80sHHHHi", b"FliperOS video keyboard", 0x03, 0x1209, 0x0001, 1, 0) + bytes(4 * 64 * 4))
    fcntl.ioctl(fd, UI_DEV_CREATE)
    time.sleep(1.0)            # o aparelho novo chega ao SDL/libinput

    def send(kind, code, value):
        now = time.time()
        os.write(fd, EVENT.pack(int(now), int((now % 1) * 1e6), kind, code, value))
        os.write(fd, EVENT.pack(int(now), int((now % 1) * 1e6), EV_SYN, 0, 0))

    start = time.time()
    try:
        for line in sys.stdin:
            word = line.split()
            if not word or word[0].startswith("#"):
                continue
            if word[0] == "key" and len(word) >= 2 and word[1] in KEYS:
                send(EV_KEY, KEYS[word[1]], 1)
                time.sleep(float(word[2]) if len(word) > 2 else 0.08)
                send(EV_KEY, KEYS[word[1]], 0)
            elif word[0] == "sleep" and len(word) == 2:
                time.sleep(float(word[1]))
            elif word[0] in ("waitproc", "waitgone") and len(word) >= 2:
                wait_for(word[1], word[0] == "waitproc", float(word[2]) if len(word) > 2 else 20)
            elif word[0] == "mark":
                print("mark %.2f %s" % (time.time() - start, " ".join(word[1:])), flush=True)
    finally:
        fcntl.ioctl(fd, UI_DEV_DESTROY)
        os.close(fd)


if __name__ == "__main__":
    main()
