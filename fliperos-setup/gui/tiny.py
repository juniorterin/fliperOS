# Uma fonte de pixel de 3x5 (4x6 com o espaco) para legendas pequenas na tela
# de 320x240, onde a Press Start 2P (8x8) e grande demais. Maiusculas,
# algarismos e alguns sinais; o que ela nao tem sai como "?".
#
# O nome do produto se escreve FliperOS (nunca em caixa alta), com o OS em outra cor:
# e a unica palavra com minusculas (l, i, p, e, r, la embaixo na tabela); o resto
# do texto vai em maiusculas, e o upper() de fora nao passa por cima do nome.

import re

BRAND = "FliperOS"
BRAND_OS = (0xBD, 0x93, 0xF9)      # o roxo do theme.PURPLE (esta fonte nao importa o theme)
# fliperos.local, \\fliperos\roms, NAME.fliperos-theme.zip: nao e o nome
_BRAND_UPPER = re.compile(r"(?<!\.)\bFLIPEROS\b(?![\\/@]|\.\w)")


def upper(s):
    """s em maiusculas, menos o nome: FliperOS fica FliperOS."""
    return _BRAND_UPPER.sub(BRAND, s.upper())


GLYPHS = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
    "E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "H": "101101111101101",
    "I": "111010010010111", "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111101101101", "N": "110101101101101", "O": "010101101101010", "P": "110101110100100",
    "Q": "010101101111011", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
    "U": "101101101101111", "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111",
    "0": "111101101101111", "1": "010110010010111", "2": "110001010100111", "3": "110001010001110",
    "4": "101101111001001", "5": "111100110001110", "6": "011100111101111", "7": "111001010010010",
    "8": "111101111101111", "9": "111101111001110",
    " ": "000000000000000", "-": "000000111000000", "/": "001001010100100", ":": "000010000010000",
    ".": "000000000000010", ",": "000000000010100", "+": "000010111010000", "<": "001010100010001",
    ">": "100010001010100", "!": "010010010000010", "?": "110001010000010", "'": "010010000000000",
    "&": "010101010101011", "(": "001010010010001", ")": "100010010010100", "*": "000101010101000",
    "#": "101111101111101", "_": "000000000000111", "=": "000111000111000", "%": "101001010100101",
    # As teclas do teclado da OSD (Controller configuration).
    "[": "110100100100110", "]": "011001001001011", "\\": "100100010001001", ";": "000010000010100",
    "`": "100010000000000",
    # As minusculas do nome FliperOS (altura de x 4, o l sobe ate o topo e o i tem o ponto).
    "l": "110010010010011", "i": "010000010010010", "p": "000110101110100",
    "e": "000011111100011", "r": "000110100100100",
}


def width(s):
    return max(0, len(s) * 4 - 1)


def text(surf, s, color, x, y, right=False):
    """Escreve s (em maiusculas) em (x, y); devolve a largura. O OS de FliperOS sai
    em outra cor."""
    s = upper(s)
    if right:
        x -= width(s)
    os_chars = {k for m in re.finditer(BRAND, s) for k in (m.end() - 2, m.end() - 1)}
    os_color = BRAND_OS if tuple(color)[:3] != BRAND_OS else (0xFF, 0x79, 0xC6)
    for i, ch in enumerate(s):
        bits = GLYPHS.get(ch, GLYPHS["?"])
        paint = os_color if i in os_chars else color
        for r in range(5):
            for c in range(3):
                if bits[r * 3 + c] == "1":
                    surf.fill(paint, (x + i * 4 + c, y + r, 1, 1))
    return width(s)


def centered(surf, s, color, cx, y):
    text(surf, s, color, cx - width(s) // 2, y)


def fit(s, w):
    """s cortado para caber em w pixels."""
    s = upper(s)
    if width(s) <= w:
        return s
    while s and width(s + "..") > w:
        s = s[:-1]
    return s + ".."
