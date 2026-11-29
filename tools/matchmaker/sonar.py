#!/usr/bin/env python3
"""The soft sonar ping of the Matchmaker's party room (the waiting screen):
a round tone in C6 with a quick attack and a long tail, and its echo coming
back twice, quieter. Mono, 22050 Hz, 16 bit, made with the stdlib only.

    python3 sonar.py [OUT.wav]      # default: fliperos-setup/gui/sounds/sonar.wav
"""
import math
import os
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 22050
LENGTH = 1.9                      # seconds
PEAK = 0.42                       # of full scale: soft
F0 = 1046.5                       # C6
PARTIALS = ((1.0, 1.0), (2.0, 0.12), (3.01, 0.04))     # (multiple, level): a glassy, round tone
ATTACK, DECAY = 0.008, 0.32       # seconds
ECHOES = ((0.0, 1.0, 1.0), (0.38, 0.28, 1.15), (0.76, 0.08, 1.3))   # (delay, level, decay stretch)


def ping(t, stretch):
    """One ping at time t (>= 0): the raised-cosine attack and the exponential tail."""
    if t < 0:
        return 0.0
    env = 0.5 - 0.5 * math.cos(math.pi * t / ATTACK) if t < ATTACK else 1.0
    env *= math.exp(-t / (DECAY * stretch))
    glide = 1 - 0.003 * t                     # a hair lower as it fades, like water
    return env * sum(level * math.sin(2 * math.pi * F0 * mult * glide * t) for mult, level in PARTIALS)


def samples():
    n = int(RATE * LENGTH)
    raw = []
    for i in range(n):
        t = i / RATE
        v = sum(level * ping(t - delay, stretch) for delay, level, stretch in ECHOES)
        tail = n - i
        if tail < RATE * 0.05:                # the last 50 ms down to silence
            v *= tail / (RATE * 0.05)
        raw.append(v)
    top = max(abs(v) for v in raw) or 1.0
    return [round(32767 * PEAK * v / top) for v in raw]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "fliperos-setup", "gui", "sounds",
                                                             "sonar.wav")
    data = samples()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(struct.pack("<%dh" % len(data), *data))
    print(os.path.normpath(out), len(data), "samples")


if __name__ == "__main__":
    main()
