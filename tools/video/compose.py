"""Monta o video de apresentacao do FliperOS (1920x1080, 30 fps, sem som):
os cartoes, as cenas no CRT, o painel web no tablet ao lado do tubo de
verdade, e a legenda dupla (PT em cima, EN embaixo), mais os .srt. O
roteiro (a ordem, os cartoes e as legendas) e o script.py; o visual, o
brand.py (o mesmo da serie do YouTube).

    python3 /t/compose.py          (tools/video/render.sh compose)
    ONLY=s3 python3 /t/compose.py  (so um trecho, para conferir)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brand import *  # noqa: E402,F401,F403
from brand import OUT, V, run  # noqa: E402,F401

os.makedirs(OUT, exist_ok=True)

exec(open("/t/script.py", encoding="utf-8").read())
