# kbd.py - teclado na tela (4 linhas x 10 teclas) para o mini PC
# Setas: escolher tecla | A: digitar | B: apagar | MENU (toque): trocar teclado
import time
from hw import btnA, btnB, btnU, btnD, btnL, btnR, btnM, beep

SP, EN = "SP", "EN"           # teclas especiais: espaco e enter
_R3 = ("=", "+", "-", "*", "/", '"', "'", "_", SP, EN)
LAYERS = (
    ("abc", (tuple("abcdefghij"), tuple("klmnopqrst"), tuple("uvwxyz.,()"), _R3)),
    ("ABC", (tuple("ABCDEFGHIJ"), tuple("KLMNOPQRST"), tuple("UVWXYZ.,()"), _R3)),
    ("123", (tuple("1234567890"), tuple("+-*/=%<>!?"), tuple("()[]{}:;#@"),
             ("_", '"', "'", ",", ".", "&", "|", "^", SP, EN))),
)
KW, KH = 16, 10               # tamanho de cada tecla em pixels logicos

class Keyboard:
    def __init__(self, scr, y0):
        self.scr = scr
        self.y0 = y0
        self.layer = 0
        self.r = 0
        self.c = 0

    def name(self):
        return LAYERS[self.layer][0]

    def draw(self):
        s = self.scr
        rows = LAYERS[self.layer][1]
        s.fill_rect(0, self.y0, 160, KH * 4, 0)
        for r in range(4):
            for c in range(10):
                k = rows[r][c]
                x, y = c * KW, self.y0 + r * KH
                sel = r == self.r and c == self.c
                if sel:
                    s.fill_rect(x, y, KW, KH, 1)
                else:
                    s.rect(x, y, KW + 1, KH + 1, 1)
                col = 0 if sel else 1
                if k == SP:
                    s.hline(x + 4, y + 7, 8, col)
                    s.vline(x + 4, y + 5, 2, col)
                    s.vline(x + 11, y + 5, 2, col)
                elif k == EN:
                    s.hline(x + 4, y + 5, 8, col)
                    s.vline(x + 11, y + 2, 4, col)
                    s.line(x + 4, y + 5, x + 6, y + 3, col)
                    s.line(x + 4, y + 5, x + 6, y + 7, col)
                else:
                    s.text(k, x + 4, y + 1, col)

    def poll(self):
        # devolve None, ("ch", texto), "bs", "enter", "layer" ou "move"
        if btnU.repeat():
            self.r = (self.r - 1) % 4
            return "move"
        if btnD.repeat():
            self.r = (self.r + 1) % 4
            return "move"
        if btnL.repeat():
            self.c = (self.c - 1) % 10
            return "move"
        if btnR.repeat():
            self.c = (self.c + 1) % 10
            return "move"
        if btnA.repeat(500, 150):
            k = LAYERS[self.layer][1][self.r][self.c]
            beep(1400, 12)
            if k == EN:
                return "enter"
            return ("ch", " " if k == SP else k)
        if btnB.repeat(450, 90):
            beep(700, 12)
            return "bs"
        return None

    def next_layer(self):
        self.layer = (self.layer + 1) % len(LAYERS)
        beep(1000, 20)
