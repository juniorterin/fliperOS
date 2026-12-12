#!/usr/bin/env python3
# Banco de tempo do link do ZeDMD: manda os mesmos quadros pela libzedmd (a do
# dmdserver, em ~/zedmd) a um device (a placa real ou o emulador) e mede quanto
# cada padrao leva por quadro. Serve para calibrar o zedmd-emu (config/zedmd-emu) pela placa.
#   python3 bench.py /dev/zedmd            (a placa; pare o fliperos-zedmd antes)
#   LD_PRELOAD=.../shim.so python3 bench.py /dev/pts/N   (o emulador)
import ctypes
import json
import os
import random
import sys
import time

W, H = 128, 32
lib = ctypes.CDLL(os.path.join(os.environ.get('ZEDMD_DIR', '/home/fliperos/zedmd'), 'libzedmd.so.0.10.0'))
lib.ZeDMD_GetInstance.restype = ctypes.c_void_p
for name in ('ZeDMD_SetDevice', 'ZeDMD_Open', 'ZeDMD_SetFrameSize', 'ZeDMD_RenderRgb888', 'ZeDMD_Close',
             'ZeDMD_ClearScreen'):
    getattr(lib, name).argtypes = [ctypes.c_void_p] + {
        'ZeDMD_SetDevice': [ctypes.c_char_p], 'ZeDMD_SetFrameSize': [ctypes.c_uint16, ctypes.c_uint16],
        'ZeDMD_RenderRgb888': [ctypes.c_char_p]}.get(name, [])
lib.ZeDMD_Open.restype = ctypes.c_bool


def frame(px):
    b = bytearray(W * H * 3)
    for (x, y), c in px.items():
        if 0 <= x < W and 0 <= y < H:
            b[(y * W + x) * 3:(y * W + x) * 3 + 3] = bytes(c)
    return bytes(b)


def text_block(dx):
    # Um "logo": blocos de 3x5 como letras, ~1700 pixels acesos.
    rnd = random.Random(7)
    px = {}
    for gx in range(18):
        for gy in range(4):
            if rnd.random() < 0.75:
                for x in range(5):
                    for y in range(6):
                        if rnd.random() < 0.8:
                            px[(gx * 7 + x + dx, gy * 8 + y + 1)] = (255, 160, 0)
    return frame(px)


def patterns():
    rnd = random.Random(1)
    base = text_block(0)
    yield 'igual', [base] * 30
    yield 'slide1px', [text_block(i % 2) for i in range(30)]
    yield 'ruido', [bytes(rnd.randrange(256) for _ in range(W * H * 3)) for _ in range(20)]
    yield 'linha', [frame({(i * 4 + 0, y): (255, 255, 255) for y in range(H)}) for i in range(30)]
    sweep = []
    for i in range(30):
        px = {}
        for y in range(H):
            for x in range(10):
                px[((i * 4 + x) % W, y)] = (0, 200, 255)
        sweep.append(frame(px))
    yield 'faixa10', sweep


def changed(a, b):
    return sum(1 for i in range(0, len(a), 3) if a[i:i + 3] != b[i:i + 3])


def main():
    dev = sys.argv[1].encode()
    z = lib.ZeDMD_GetInstance()
    lib.ZeDMD_SetDevice(z, dev)
    if not lib.ZeDMD_Open(z):
        print('open failed')
        return 1
    lib.ZeDMD_SetFrameSize(z, W, H)
    out = {}
    black = bytes(W * H * 3)
    for name, frames in patterns():
        lib.ZeDMD_RenderRgb888(z, black)
        time.sleep(1.0)
        prev = black
        calls, px = [], []
        t0 = time.monotonic()
        for f in frames:
            t = time.monotonic()
            lib.ZeDMD_RenderRgb888(z, f)
            calls.append(time.monotonic() - t)
            px.append(changed(prev, f))
            prev = f
        total = time.monotonic() - t0
        # Os 8 primeiros entram na fila sem esperar: o ritmo do link e o resto.
        tail = calls[8:]
        out[name] = {'frames': len(frames), 'px_mean': round(sum(px[1:]) / max(1, len(px) - 1)),
                     'total_s': round(total, 3), 'ms_per_frame_tail': round(1000 * sum(tail) / max(1, len(tail)), 2)}
        print(name, out[name], flush=True)
        time.sleep(2.0)
    lib.ZeDMD_Close(z)
    print('JSON', json.dumps(out))
    return 0


sys.exit(main())
