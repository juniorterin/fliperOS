# colorsim.py: a calibracao de cor que a captura nao ve. O calibrador do
# Setup (gui/color-calibrate.py) manda a tabela de gama para a placa
# (fliperos-color x11), depois do quadro: o kmsgrab grava o quadro de antes da
# tabela, e o tubo mostra o de depois. Este refaz nos quadros de um clipe a
# conta do config/fliperos-color.c (curve, temperature_rgb), com os valores de
# cada instante tirados das marcas "set CHAVE VALOR" do roteiro (tube/*.txt).
# Saturacao e matiz nao entram: com color_ctm=sw sao da camada em software
# (config/fliperos-deflicker.c) e ja saem na captura.
#
#   python3 colorsim.py ENTRADA.mp4 MARCAS.txt SAIDA.mkv [--offset 0.7]
#   python3 colorsim.py --lut N CHAVE=VALOR...   (a tabela, como
#                                                 "fliperos-color lut N")
#
# MARCAS: a saida do vkey.py ("mark SEGUNDOS set CHAVE VALOR"). --offset: o
# atraso da captura sobre a marca (medido na troca de padrao: 0,7 s). A saida
# ja vem normalizada como os clipes da serie (30 fps, ffv1, pcm), no tamanho
# da entrada.

import argparse
import math
import subprocess
import sys

import numpy as np

DEFAULTS = {"brightness": 0, "contrast": 100, "gamma": 100, "temperature": 6500,
            "red_gain": 100, "green_gain": 100, "blue_gain": 100,
            "red_offset": 0, "green_offset": 0, "blue_offset": 0,
            "red_gamma": 100, "green_gamma": 100, "blue_gamma": 100}
CHANNELS = ("red", "green", "blue")


def blackbody(kelvin):
    t = kelvin / 100.0
    rgb = [255.0 if t <= 66 else 329.698727446 * (t - 60) ** -0.1332047592,
           99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * (t - 60) ** -0.0755148492,
           255.0 if t >= 66 else 0.0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307]
    return [0.0 if v < 0 else 1.0 if v > 255 else v / 255.0 for v in rgb]


def temperature_rgb(kelvin):
    ref, want = blackbody(6500), blackbody(kelvin)
    out = [w / r if r > 0 else 1.0 for w, r in zip(want, ref)]
    top = max(out)
    return [v / top for v in out]


def lut(p, n=256):
    """As tres curvas (0..65535), como o build_lut do fliperos-color."""
    temp = temperature_rgb(p["temperature"])
    x = np.linspace(0.0, 1.0, n) if n > 1 else np.zeros(1)
    out = []
    for c, name in enumerate(CHANNELS):
        v = x ** (1.0 / ((p["gamma"] / 100.0) * (p[name + "_gamma"] / 100.0)))
        v = (v - 0.5) * (p["contrast"] / 100.0) + 0.5 + p["brightness"] / 100.0
        v = v * (p[name + "_gain"] / 100.0) * temp[c] + p[name + "_offset"] / 100.0
        out.append(np.round(np.clip(v, 0.0, 1.0) * 65535.0).astype(np.int64))
    return out


def lut8(p):
    """A tabela de 8 bits por canal, para os quadros: [3][256]."""
    return np.stack([np.round(c / 257.0).astype(np.uint8) for c in lut(p, 256)])


def read_marks(path, offset):
    events = []
    with open(path) as f:
        for line in f:
            w = line.split()
            if len(w) == 5 and w[0] == "mark" and w[2] == "set" and w[3] in DEFAULTS:
                events.append((float(w[1]) + offset, w[3], int(w[4])))
    return sorted(events)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    w, h = out.strip().split(",")[:2]
    return int(w), int(h)


def simulate(src, marks, dst, offset):
    w, h = probe(src)
    events = read_marks(marks, offset)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", "setpts=PTS-STARTPTS,fps=30",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", "%dx%d" % (w, h), "-r", "30", "-i", "-", "-i", src,
                            "-map", "0:v", "-map", "1:a?", "-af", "asetpts=PTS-STARTPTS",
                            "-c:v", "ffv1", "-c:a", "pcm_s16le", "-shortest", dst], stdin=subprocess.PIPE)
    params, cache, k, n = dict(DEFAULTS), {}, 0, 0
    size = w * h * 3
    while True:
        buf = dec.stdout.read(size)
        if len(buf) < size:
            break
        t = n / 30.0
        while k < len(events) and events[k][0] <= t:
            params[events[k][1]] = events[k][2]
            k += 1
        frame = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
        key = tuple(sorted(params.items()))
        if key != tuple(sorted(DEFAULTS.items())):
            if key not in cache:
                cache[key] = lut8(params)
            table = cache[key]
            frame = np.stack([table[c][frame[:, :, c]] for c in range(3)], axis=2)
        enc.stdin.write(np.ascontiguousarray(frame).tobytes())
        n += 1
    enc.stdin.close()
    dec.wait()
    if enc.wait() != 0:
        sys.exit("colorsim: ffmpeg failed")
    print("colorsim: %d frames, %d changes, %d tables" % (n, len(events), len(cache)))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--lut":
        n = int(sys.argv[2])
        p = dict(DEFAULTS)
        for kv in sys.argv[3:]:
            key, value = kv.split("=", 1)
            p[key] = int(value)
        for name, curve in zip(CHANNELS, lut(p, n)):
            print(name, " ".join(str(v) for v in curve))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("marks")
    ap.add_argument("dst")
    ap.add_argument("--offset", type=float, default=0.7)
    a = ap.parse_args()
    simulate(a.src, a.marks, a.dst, a.offset)


if __name__ == "__main__":
    main()
