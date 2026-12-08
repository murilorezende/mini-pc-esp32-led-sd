# app_calc.py - calculadora
# Setas: escolher tecla | A: apertar | B: apagar | MENU (segurar): sair
import time, math
import hw
from hw import pcs as s, rgb, btnA, btnB, btnU, btnD, btnL, btnR, btnM, beep, update_beep

# (rotulo, texto mostrado, texto avaliado)
KEYS = (
    (("C", None, None), ("(", "(", "("), (")", ")", ")"), ("^", "^", "**"), ("/", "/", "/")),
    (("7", "7", "7"), ("8", "8", "8"), ("9", "9", "9"), ("sqr", "sqr(", "sqrt("), ("*", "*", "*")),
    (("4", "4", "4"), ("5", "5", "5"), ("6", "6", "6"), ("pi", "pi", "pi"), ("-", "-", "-")),
    (("1", "1", "1"), ("2", "2", "2"), ("3", "3", "3"), ("ans", "ans", "ans"), ("+", "+", "+")),
    (("0", "0", "0"), (".", ".", "."), ("del", None, None), ("%", "%", "/100"), ("=", None, None)),
)
KW, KH, KY = 32, 15, 43

def fmt(v):
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e12:
            return str(int(v))
        return "{:.8g}".format(v)
    return str(v)

def run():
    s.set_color(rgb(255, 255, 255), bg=rgb(35, 35, 50))
    s.activate()
    toks = []                 # lista de (mostrado, avaliado)
    result = "0"
    ans = 0
    just = False              # acabou de calcular?
    r, c = 4, 4               # comeca no "="
    hw.wait_release()
    dirty = True
    while True:
        moved = False
        if btnU.repeat():
            r = (r - 1) % 5; moved = True
        if btnD.repeat():
            r = (r + 1) % 5; moved = True
        if btnL.repeat():
            c = (c - 1) % 5; moved = True
        if btnR.repeat():
            c = (c + 1) % 5; moved = True
        if moved:
            dirty = True
        press = None
        if btnA.repeat(500, 150):
            press = KEYS[r][c]
        if btnB.repeat(450, 90):
            press = KEYS[4][2]          # del
        if btnM.tap_hold() == "hold":
            break
        if press:
            dirty = True
            label, show, ev = press
            beep(1400, 12)
            if label == "C":
                toks, result, just = [], "0", False
            elif label == "del":
                if toks:
                    toks.pop()
                just = False
            elif label == "=":
                expr = "".join(t[1] for t in toks)
                if expr:
                    try:
                        v = eval(expr, {"sqrt": math.sqrt, "pi": math.pi, "ans": ans})
                        ans = v
                        result = fmt(v)
                        beep(1800, 40)
                    except Exception:
                        result = "Erro"
                        beep(200, 120)
                    just = True
            else:
                if just:
                    # numero novo comeca outra conta; operador continua com ans
                    toks = [] if label[0].isdigit() or label in ("(", ".", "pi", "sqr") else [("ans", "ans")]
                    just = False
                toks.append((show, ev))
        if dirty:
            s.fill(0)
            s.fill_rect(0, 0, 160, 9, 1)
            s.text("CALCULADORA", 2, 1, 0)
            expr = "".join(t[0] for t in toks)
            vis = expr[-20:]
            s.text(vis, 160 - 8 * len(vis), 12, 1)
            res = result[-10:]
            s.text2x(res, 160 - 16 * len(res), 23, 1)
            for rr in range(5):
                for cc in range(5):
                    lab = KEYS[rr][cc][0]
                    x, y = cc * KW, KY + rr * KH
                    if rr == r and cc == c:
                        s.fill_rect(x, y, KW, KH, 1)
                        col = 0
                    else:
                        s.rect(x, y, KW + 1, KH + 1, 1)
                        col = 1
                    s.text(lab, x + (KW - 8 * len(lab)) // 2 + 1, y + 4, col)
            s.show()
            dirty = False
        update_beep()
        time.sleep_ms(5)
    hw.wait_release()
