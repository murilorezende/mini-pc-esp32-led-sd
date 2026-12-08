# app_emoji.py - emojis no painel de LED WS2812B 8x8 (IN no GPIO 2)
# Setas: escolher (o emoji aparece na hora no painel)
# MENU (toque): muda o brilho | A: opcoes (brilho, girar, ziguezague, apagar)
# B ou MENU (segurar): voltar - o emoji continua aceso no painel
import time
import hw
from hw import (pcs as s, rgb, Pin, btnA, btnB, btnU, btnD, btnL, btnR, btnM,
                beep, update_beep)

# cores em brilho maximo; o brilho escolhido e aplicado depois
PAL = {
    "Y": (255, 190, 0), "R": (255, 0, 0), "O": (255, 90, 0), "G": (0, 200, 0),
    "B": (0, 50, 255), "C": (0, 190, 200), "W": (255, 255, 255),
    "P": (255, 50, 140), "V": (150, 0, 255), "N": (110, 50, 5),
}
SMILE = ("Y.YYYY.Y", "YY....YY", ".YYYYYY.", "..YYYY..")
EMOJIS = (
    ("SORRISO", ("..YYYY..", ".YYYYYY.", "YY.YY.YY", "YYYYYYYY") + SMILE),
    ("TRISTE", ("..YYYY..", ".YYYYYY.", "YY.YY.YY", "YYYYYYYY",
                "YY....YY", "Y.YYYY.Y", ".YYYYYY.", "..YYYY..")),
    ("PISCADA", ("..YYYY..", ".YYYYYY.", "YY.Y..YY", "YYYYYYYY") + SMILE),
    ("SURPRESO", ("..YYYY..", ".YYYYYY.", "YY.YY.YY", "YYYYYYYY",
                  "YYY..YYY", "YYY..YYY", ".YYYYYY.", "..YYYY..")),
    ("BRAVO", ("..RRRR..", ".R.RR.R.", "RR.RR.RR", "RRRRRRRR",
               "RRRRRRRR", "RR....RR", ".R.RR.R.", "..RRRR..")),
    ("APAIXONADO", ("..YYYY..", ".YYYYYY.", "YRRYYRRY", "YRRYYRRY") + SMILE),
    ("CORACAO", (".RR..RR.", "RRRRRRRR", "RRRRRRRR", "RRRRRRRR",
                 ".RRRRRR.", "..RRRR..", "...RR...", "........")),
    ("ESTRELA", ("...YY...", "...YY...", "YYYYYYYY", ".YYYYYY.",
                 "..YYYY..", ".YYYYYY.", ".YY..YY.", "YY....YY")),
    ("SOL", ("Y..YY..Y", ".Y....Y.", "..OOOO..", "YOOOOOOY",
             "YOOOOOOY", "..OOOO..", ".Y....Y.", "Y..YY..Y")),
    ("LUA", ("..YYY...", ".YY.....", "YY......", "YY......",
             "YY......", "YY......", ".YY.....", "..YYY...")),
    ("CHUVA", ("...WW...", ".WWWWWW.", "WWWWWWWW", ".WWWWWW.",
               "........", ".B..B..B", "B..B..B.", "........")),
    ("RAIO", ("....YY..", "...YY...", "..YY....", ".YYYYYY.",
              "....YY..", "...YY...", "..YY....", ".Y......")),
    ("FLOR", ("..PPPP..", ".PPYYPP.", ".PPYYPP.", "..PPPP..",
              "...GG...", ".G.GG...", "..GGG...", "...GG...")),
    ("ARVORE", ("...GG...", "..GGGG..", ".GGGGGG.", "..GGGG..",
                ".GGGGGG.", "GGGGGGGG", "...NN...", "...NN...")),
    ("GATO", ("O......O", "OO....OO", "OOOOOOOO", "OGOOOOGO",
              "OOOOOOOO", "OOOPPOOO", ".OOOOOO.", "..OOOO..")),
    ("FANTASMA", ("..WWWW..", ".WWWWWW.", "WW.WW.WW", "WWWWWWWW",
                  "WWW..WWW", "WWWWWWWW", "WWWWWWWW", "W.WW.WW.")),
    ("ALIEN", ("..GGGG..", ".GGGGGG.", "G..GG..G", "G..GG..G",
               "GGGGGGGG", ".GGGGGG.", "..GGGG..", "...GG...")),
    ("MUSICA", ("........", "..CCCCC.", "..C...C.", "..C...C.",
                "..C...C.", "CCC.CCC.", "CCC.CCC.", "........")),
    ("CERTO", ("........", ".......G", "......GG", ".....GG.",
               "G...GG..", "GG.GG...", ".GGG....", "..G.....")),
    ("ERRADO", ("RR....RR", "RRR..RRR", ".RRRRRR.", "..RRRR..",
                "..RRRR..", ".RRRRRR.", "RRR..RRR", "RR....RR")),
    ("SETA", ("...CC...", "..CCCC..", ".CCCCCC.", "CCCCCCCC",
              "...CC...", "...CC...", "...CC...", "...CC...")),
    ("CASA", ("...RR...", "..RRRR..", ".RRRRRR.", "RRRRRRRR",
              ".WWWWWW.", ".WBWWNW.", ".WWWWNW.", ".WWWWNW.")),
    ("SORVETE", ("..PPPP..", ".PPPPPP.", ".PPPPPP.", "..OOOO..",
                 "..OOOO..", "...OO...", "...OO...", "........")),
    ("OCULOS", ("..YYYY..", ".YYYYYY.", "BBBBBBBB", "YBBYYBBY") + SMILE),
)
LEVELS = (2, 5, 10, 20, 35)          # brilho em %; acima disso use fonte 5V externa
CFG = "led.txt"
GCOLS, CW, CH, GX, GY = 6, 26, 24, 2, 10

class Panel:
    def __init__(self):
        import neopixel
        self.np = neopixel.NeoPixel(Pin(hw.LED_PIN), 64)
        c = hw.load_int(CFG, 0)
        # config salva como numero: sel*1000 + nivel*100 + giro*10 + ziguezague
        self.sel = c // 1000 % len(EMOJIS)
        self.level = min(len(LEVELS) - 1, c // 100 % 10) if c else 2
        self.rot = c // 10 % 4
        self.zig = c % 10 == 1

    def save(self):
        hw.save_int(CFG, self.sel * 1000 + self.level * 100 + self.rot * 10 + int(self.zig))

    def index(self, x, y):
        for _ in range(self.rot):
            x, y = 7 - y, x
        if self.zig and y % 2:
            x = 7 - x
        return y * 8 + x

    def show(self, rows):
        pct = LEVELS[self.level]
        for y in range(8):
            for x in range(8):
                ch = rows[y][x]
                if ch in PAL:
                    r, g, b = PAL[ch]
                    self.np[self.index(x, y)] = (r * pct // 100, g * pct // 100, b * pct // 100)
                else:
                    self.np[self.index(x, y)] = (0, 0, 0)
        self.np.write()

    def clear(self):
        for i in range(64):
            self.np[i] = (0, 0, 0)
        self.np.write()

def preview(rows, x0, y0, k=2):
    for y in range(8):
        r = rows[y]
        for x in range(8):
            if r[x] != ".":
                s.fill_rect(x0 + x * k, y0 + y * k, k, k, 1)

def draw(p, lit):
    s.fill(0)
    s.fill_rect(0, 0, 160, 9, 1)
    s.text("EMOJI", 2, 1, 0)
    lv = "LUZ {}%".format(LEVELS[p.level])
    s.text(lv, 158 - 8 * len(lv), 1, 0)
    for i, (name, rows) in enumerate(EMOJIS):
        cx, cy = GX + (i % GCOLS) * CW, GY + (i // GCOLS) * CH
        if i == p.sel:
            s.rect(cx, cy, CW - 1, CH - 1, 1)
            s.rect(cx + 1, cy + 1, CW - 3, CH - 3, 1)
        preview(rows, cx + 5, cy + 4)
    s.hline(0, 107, 160, 1)
    s.text(EMOJIS[p.sel][0] if lit else "(apagado)", 2, 111, 1)
    s.text("A:opcoes", 94, 111, 1)
    s.show()

def options(p):
    opts = ["BRILHO +", "BRILHO -", "GIRAR ({} graus)".format(p.rot * 90),
            "ZIGUEZAGUE: " + ("SIM" if p.zig else "NAO"), "APAGAR PAINEL", "VOLTAR"]
    sel = 0
    hw.wait_release()
    redraw = True
    while True:
        if redraw:
            s.fill_rect(10, 18, 140, 86, 0)
            s.rect(10, 18, 140, 86, 1)
            for i, o in enumerate(opts):
                y = 23 + i * 13
                if i == sel:
                    s.fill_rect(14, y - 2, 132, 12, 1)
                    s.text(o, 18, y, 0)
                else:
                    s.text(o, 18, y, 1)
            s.show()
            redraw = False
        if btnU.repeat():
            sel = (sel - 1) % len(opts); redraw = True; beep(900, 10)
        if btnD.repeat():
            sel = (sel + 1) % len(opts); redraw = True; beep(900, 10)
        if btnA.pressed():
            break
        if btnB.pressed() or btnM.pressed():
            sel = 5
            break
        update_beep()
        time.sleep_ms(5)
    hw.wait_release()
    return sel

def run():
    s.set_color(rgb(255, 230, 120), bg=rgb(30, 30, 30))
    s.activate()
    try:
        p = Panel()
    except Exception as e:
        raise OSError("painel de LED: " + str(e))
    lit = True
    p.show(EMOJIS[p.sel][1])
    hw.wait_release()
    draw(p, lit)
    while True:
        old = p.sel
        n = len(EMOJIS)
        if btnR.repeat():
            p.sel = (p.sel + 1) % n
        if btnL.repeat():
            p.sel = (p.sel - 1) % n
        if btnD.repeat():
            p.sel = (p.sel + GCOLS) % n
        if btnU.repeat():
            p.sel = (p.sel - GCOLS) % n
        changed = p.sel != old
        m = btnM.tap_hold()
        if m == "hold" or btnB.pressed():
            break
        if m == "tap":
            p.level = (p.level + 1) % len(LEVELS)
            changed = True
        if btnA.pressed():
            o = options(p)
            if o == 0:
                p.level = min(len(LEVELS) - 1, p.level + 1)
            elif o == 1:
                p.level = max(0, p.level - 1)
            elif o == 2:
                p.rot = (p.rot + 1) % 4
            elif o == 3:
                p.zig = not p.zig
            elif o == 4:
                p.clear()
                lit = False
                p.save()
                draw(p, lit)
                continue
            changed = True
        if changed:
            beep(1000, 10)
            lit = True
            p.show(EMOJIS[p.sel][1])
            p.save()
            draw(p, lit)
        update_beep()
        time.sleep_ms(5)
    hw.wait_release()
