#!/usr/bin/env python3
"""The Esqueleto theme's sounds and music, in a 16-bit style (the FM of the
Mega Drive, the echo of the SNES): two-operator FM synthesis, drums
synthesised from noise and pitch sweeps, an echo with feedback. Everything is
made here, from nothing: no samples of anyone. 32 kHz, 16 bits.

    python3 tools/themes/esqueleto-audio.py

writes the six event sounds (move, enter, back, open, close, alert) to
fliperos-setup/gui/themes/esqueleto/sounds/ and the music loop to
music/esqueleto-loop.ogg (ffmpeg makes the OGG). Change an instrument, a
note or the melody below and run it again.
"""
import math
import os
import random
import struct
import subprocess
import wave

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fliperos-setup", "gui", "themes", "esqueleto")
RATE = 32000
TAU = 2 * math.pi
rng = random.Random(16)


def adsr(i, n, a=0.004, d=0.08, s=0.6, r=0.05):
    t = i / RATE
    total = n / RATE
    if t < a:
        level = t / a
    elif t < a + d:
        level = 1 - (1 - s) * (t - a) / d
    else:
        level = s
    left = total - t
    if left < r:
        level *= max(0.0, left / r)
    return level


def fm(f, secs, ratio=1.0, index=2.0, index_decay=6.0, vol=0.3, a=0.004, d=0.1, s=0.6, r=0.06, f_end=None,
       detune=0.0):
    """Two operators: the carrier at f, the modulator at f*ratio with its
    index falling (FM's metallic "attack" that softens)."""
    n = int(RATE * secs)
    out = []
    pc = pm = pd = 0.0
    for i in range(n):
        t = i / RATE
        ff = f if f_end is None else f * (f_end / f) ** (i / max(1, n - 1))
        pm += TAU * ff * ratio / RATE
        pc += TAU * ff / RATE
        idx = index * math.exp(-index_decay * t)
        v = math.sin(pc + idx * math.sin(pm))
        if detune:
            pd += TAU * ff * (1 + detune) / RATE
            v = 0.6 * v + 0.4 * math.sin(pd + idx * math.sin(pm))
        out.append(v * vol * adsr(i, n, a, d, s, r))
    return out


def noise(secs, vol=0.3, decay=20.0, lowpass=0.5, highpass=False):
    n = int(RATE * secs)
    out, last, prev = [], 0.0, 0.0
    for i in range(n):
        x = rng.uniform(-1, 1)
        last = last + lowpass * (x - last)          # a simple low-pass
        v = last - prev if highpass else last
        prev = last
        out.append(v * vol * math.exp(-decay * i / RATE))
    return out


def kick(vol=0.5):
    n = int(RATE * 0.16)
    out, p = [], 0.0
    for i in range(n):
        t = i / RATE
        f = 45 + 110 * math.exp(-28 * t)
        p += TAU * f / RATE
        out.append(math.sin(p) * vol * math.exp(-14 * t))
    return out


def snare(vol=0.35):
    body = fm(190, 0.12, ratio=1.0, index=0.5, vol=vol * 0.6, a=0.001, d=0.05, s=0.2, r=0.06)
    rattle = noise(0.14, vol, decay=22, lowpass=0.6)
    return mix_lists(body, rattle)


def hat(vol=0.12):
    return noise(0.035, vol, decay=90, lowpass=0.9, highpass=True)


def mix_lists(*lists):
    n = max(len(x) for x in lists)
    out = [0.0] * n
    for x in lists:
        for i, v in enumerate(x):
            out[i] += v
    return out


def echo(samples, delay=0.16, feedback=0.38, wet=0.32, tail=0.6):
    """The SNES echo: a delay with feedback, each round more muffled."""
    d = int(RATE * delay)
    out = samples + [0.0] * int(RATE * tail)
    buf = [0.0] * len(out)
    lp = 0.0
    for i in range(len(out)):
        back = buf[i - d] if i >= d else 0.0
        lp = lp + 0.45 * (back - lp)
        buf[i] = out[i] + lp * feedback
        out[i] = out[i] + lp * wet
    return out


def save(path, samples, peak=0.85):
    top = max(abs(s) for s in samples) or 1.0
    k = peak / top if top > peak else 1.0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s * k)) * 32767)) for s in samples))


def cat(*parts):
    out = []
    for p in parts:
        out += p
    return out


snd = os.path.join(ROOT, "sounds")
NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)
# Move: a short FM bell "tick".
save(os.path.join(snd, "move.wav"), fm(NOTE(96), 0.05, ratio=3.5, index=2.5, index_decay=60, vol=0.35, d=0.02, s=0.0, r=0.02))
# Enter: two rising bells, with echo.
save(os.path.join(snd, "enter.wav"), echo(cat(fm(NOTE(84), 0.06, 3.5, 2.2, 40, 0.35, d=0.04, s=0.2, r=0.02),
                                              fm(NOTE(91), 0.12, 3.5, 2.2, 30, 0.35, d=0.06, s=0.3, r=0.06)),
                                          delay=0.09, feedback=0.25, wet=0.25, tail=0.25))
# Back: two falling tones, an FM "pluck".
save(os.path.join(snd, "back.wav"), echo(cat(fm(NOTE(86), 0.05, 1.0, 3.0, 35, 0.32, d=0.04, s=0.2, r=0.02),
                                             fm(NOTE(79), 0.1, 1.0, 3.0, 25, 0.32, d=0.06, s=0.2, r=0.05)),
                                         delay=0.08, feedback=0.2, wet=0.2, tail=0.2))
# Open the game: the rising FM sweep, the cymbal at the end and the long echo.
sweep = fm(NOTE(48), 0.36, ratio=2.0, index=4.0, index_decay=3, vol=0.3, a=0.01, d=0.2, s=0.8, r=0.05, f_end=NOTE(84))
crash = noise(0.5, 0.22, decay=6, lowpass=0.8, highpass=True)
save(os.path.join(snd, "open.wav"), echo(cat(sweep, mix_lists(crash, fm(NOTE(84), 0.5, 3.0, 3.0, 8, 0.25, s=0.3, r=0.3))),
                                         delay=0.14, feedback=0.35, wet=0.3, tail=0.6))
# Close the game (back to the frontend): a falling bell arpeggio.
save(os.path.join(snd, "close.wav"), echo(cat(*[fm(NOTE(n), 0.08, 3.5, 2.0, 30, 0.3, d=0.05, s=0.2, r=0.03)
                                                for n in (91, 88, 84, 79)]), delay=0.12, feedback=0.3, wet=0.3, tail=0.5))
# Alert: two alternating "metallic" FM tones.
save(os.path.join(snd, "alert.wav"), echo(cat(fm(NOTE(81), 0.09, 1.41, 3.0, 8, 0.3, s=0.8, r=0.02),
                                              fm(NOTE(76), 0.09, 1.41, 3.0, 8, 0.3, s=0.8, r=0.02),
                                              fm(NOTE(81), 0.09, 1.41, 3.0, 8, 0.3, s=0.8, r=0.02),
                                              fm(NOTE(76), 0.14, 1.41, 3.0, 8, 0.3, s=0.8, r=0.06)),
                                          delay=0.1, feedback=0.2, wet=0.2, tail=0.25))

# ── The music: 16 bars at 112 bpm (Am, F, C, G), looping ──
BPM = 112
STEP = 60 / BPM / 4
chords = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]
phrase_a = [76, None, 76, 79, 81, None, 79, 76, 74, None, 72, 74, 76, None, None, None]
phrase_b = [72, None, 72, 74, 76, None, 74, 72, 71, None, 69, 71, 72, None, 74, None]
phrase_c = [79, None, 81, 79, 76, None, 74, 76, 79, None, 83, 81, 79, None, None, None]
phrase_d = [74, None, 72, 71, 72, None, 74, 76, 74, None, None, 72, 71, None, None, None]
melody = phrase_a + phrase_b + phrase_c + phrase_d
bars = 16
total = int(RATE * STEP * 16 * bars)
dry = [0.0] * total
wetbus = [0.0] * total


def place(bus, start, samples):
    i0 = int(start * RATE)
    for i, v in enumerate(samples):
        if i0 + i < total:
            bus[i0 + i] += v


for bar in range(bars):
    root, chord = chords[bar % 4]
    t0 = bar * 16 * STEP
    # Pad (soft FM, detuned: the "chorus"): the whole chord, the whole bar.
    for n in chord:
        place(wetbus, t0, fm(NOTE(n), STEP * 16, ratio=1.0, index=0.8, index_decay=0.5, vol=0.045, a=0.25, d=0.5,
                             s=0.8, r=0.3, detune=0.004))
    # FM "slap" bass: the walking rhythm (1, and, 2-and, 3, 4).
    for k, n in ((0, root), (3, root), (6, root + 12), (8, root), (11, root + 7), (14, root + 12)):
        place(dry, t0 + k * STEP, fm(NOTE(n - 24), STEP * 1.8, ratio=1.0, index=3.5, index_decay=18, vol=0.28,
                                     d=0.08, s=0.4, r=0.04))
    # Melody (metallic FM lead) from bar 5; a bell arpeggio before it.
    if bar >= 4:
        line = melody[((bar - 4) % 4) * 16:((bar - 4) % 4) * 16 + 16]
        for k, n in enumerate(line):
            if n:
                length = 1
                while k + length < 16 and line[k + length] is None and length < 3:
                    length += 1
                place(wetbus, t0 + k * STEP, fm(NOTE(n), STEP * length * 0.95, ratio=2.0, index=2.2, index_decay=5,
                                                vol=0.12, a=0.006, d=0.12, s=0.55, r=0.06))
    else:
        for k in range(0, 16, 2):
            n = chord[(k // 2) % 3] + 24
            place(wetbus, t0 + k * STEP, fm(NOTE(n), STEP * 1.5, ratio=3.5, index=1.6, index_decay=25, vol=0.07,
                                            d=0.05, s=0.1, r=0.05))
    # Drums.
    for k in range(16):
        if k in (0, 7, 8, 10):
            place(dry, t0 + k * STEP, kick(0.42))
        if k in (4, 12):
            place(dry, t0 + k * STEP, snare(0.3))
        if k % 2 == 0:
            place(dry, t0 + k * STEP, hat(0.07 if k % 4 else 0.1))

mix = [a + b for a, b in zip(dry, echo(wetbus, delay=STEP * 3, feedback=0.4, wet=0.35, tail=0)[:total])]
tmp = os.path.join(os.environ.get("TEMP", "."), "esqueleto-loop16.wav")
save(tmp, mix, peak=0.8)
out = os.path.join(ROOT, "music", "esqueleto-loop.ogg")
os.makedirs(os.path.dirname(out), exist_ok=True)
subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis", "-q:a", "4", out],
               check=True)
os.remove(tmp)
print(sorted(os.listdir(snd)), os.path.getsize(out), "bytes,", round(total / RATE, 1), "s")
