# pc.py - area de trabalho do mini PC ESP32
# Setas: escolher | A: abrir
# Cada aplicativo e um modulo separado, carregado so quando aberto
# e descarregado ao sair, para economizar memoria.
import time, sys, gc
import hw
from hw import pcs as s, rgb, btnA, btnU, btnD, btnL, btnR, beep, update_beep

APPS = (
    ("PYTHON", "app_term"),
    ("CALC", "app_calc"),
    ("JOGOS", "jogos"),
    ("INFO", "app_sys"),
    ("CLIMA", "app_clima"),
    ("NOTAS", "app_notas"),
    ("PIANO", "app_piano"),
    ("TIMER", "app_timer"),
    ("PASTAS", "app_pastas"),
    ("EMOJI", "app_emoji"),
)
COLS = 3
PER_PAGE = 6
CW, CH, CY = 53, 50, 11

def icon(name, x, y):
    # icones desenhados (24x20) com o canto superior esquerdo em (x, y)
    i = ("PYTHON", "CALC", "JOGOS", "INFO", "CLIMA").index(name) if name in (
        "PYTHON", "CALC", "JOGOS", "INFO", "CLIMA") else -1
    if name == "PASTAS":                         # pasta
        s.fill_rect(x + 2, y + 3, 9, 3, 1)
        s.rect(x + 2, y + 5, 22, 14, 1)
        s.fill_rect(x + 2, y + 5, 22, 3, 1)
    elif name == "EMOJI":                        # carinha
        s.ellipse(x + 13, y + 10, 10, 10, 1)
        s.fill_rect(x + 9, y + 6, 2, 3, 1)
        s.fill_rect(x + 16, y + 6, 2, 3, 1)
        s.line(x + 8, y + 13, x + 10, y + 15, 1)
        s.hline(x + 10, y + 15, 7, 1)
        s.line(x + 17, y + 15, x + 19, y + 13, 1)
    elif name == "NOTAS":                        # folha com dobra
        s.rect(x + 5, y, 16, 20, 1)
        s.fill_rect(x + 16, y, 5, 5, 0)
        s.line(x + 16, y, x + 20, y + 4, 1)
        s.vline(x + 16, y, 5, 1)
        s.hline(x + 16, y + 4, 5, 1)
        for k in range(4):
            s.hline(x + 8, y + 7 + k * 3, 10, 1)
    elif name == "PIANO":                        # teclado
        s.rect(x, y + 2, 26, 16, 1)
        for k in range(1, 6):
            s.vline(x + k * 26 // 6, y + 2, 16, 1)
        for k in (1, 2, 4):
            s.fill_rect(x + k * 26 // 6 - 1, y + 2, 3, 9, 1)
    elif name == "TIMER":                        # cronometro
        s.ellipse(x + 13, y + 11, 9, 9, 1)
        s.fill_rect(x + 11, y, 5, 2, 1)
        s.vline(x + 13, y + 5, 7, 1)
        s.line(x + 13, y + 11, x + 17, y + 14, 1)
    elif i == 0:                                 # terminal
        s.rect(x, y, 26, 18, 1)
        s.fill_rect(x, y, 26, 3, 1)
        s.text(">_", x + 4, y + 6, 1)
    elif i == 1:                                 # calculadora
        s.rect(x + 4, y, 18, 20, 1)
        s.fill_rect(x + 6, y + 2, 14, 4, 1)
        for r in range(3):
            for c in range(3):
                s.fill_rect(x + 7 + c * 4, y + 8 + r * 4, 2, 2, 1)
    elif i == 2:                                 # controle de jogo
        s.fill_rect(x + 4, y + 5, 18, 10, 1)
        s.ellipse(x + 5, y + 10, 4, 5, 1, True)
        s.ellipse(x + 21, y + 10, 4, 5, 1, True)
        s.fill_rect(x + 5, y + 9, 5, 2, 0)
        s.fill_rect(x + 6, y + 8, 2, 4, 0)
        s.fill_rect(x + 18, y + 7, 2, 2, 0)
        s.fill_rect(x + 21, y + 10, 2, 2, 0)
    elif i == 4:                                 # termometro
        s.ellipse(x + 13, y + 15, 4, 4, 1, True)
        s.rect(x + 11, y, 5, 13, 1)
        s.fill_rect(x + 12, y + 6, 3, 8, 1)
        for k in range(3):
            s.hline(x + 17, y + 2 + k * 4, 3, 1)
    elif i == 3:                                 # chip
        s.rect(x + 6, y + 3, 14, 14, 1)
        s.fill_rect(x + 9, y + 6, 8, 8, 1)
        for k in range(3):
            s.hline(x + 2, y + 6 + k * 4, 4, 1)
            s.hline(x + 20, y + 6 + k * 4, 4, 1)
            s.vline(x + 9 + k * 4, y, 3, 1)
            s.vline(x + 9 + k * 4, y + 17, 3, 1)

def draw(sel):
    s.fill(0)
    s.fill_rect(0, 0, 160, 9, 1)
    s.text("ESP32 PC", 2, 1, 0)
    up = time.ticks_ms() // 1000
    clock = "{:02d}:{:02d}".format(up // 3600, up // 60 % 60)
    s.text(clock, 160 - 8 * len(clock) - 2, 1, 0)
    c = hw.climate(10000)                       # le o sensor no maximo a cada 10 s
    if c:
        tt = "{:.0f}C".format(c[0])
        s.text(tt, 112 - 8 * len(tt), 1, 0)
    page = sel // PER_PAGE
    first = page * PER_PAGE
    for i in range(first, min(len(APPS), first + PER_PAGE)):
        name = APPS[i][0]
        j = i - first
        cx, cy = (j % COLS) * CW, CY + (j // COLS) * CH
        if i == sel:
            s.rect(cx + 1, cy + 1, CW - 2, CH - 3, 1)
            s.rect(cx + 2, cy + 2, CW - 4, CH - 5, 1)
        icon(name, cx + 14, cy + 8)
        s.text(name[:6], cx + (CW - 8 * len(name[:6])) // 2, cy + 34, 1)
    s.hline(0, 111, 160, 1)
    s.text("A:ABRIR", 2, 113, 1)
    pages = (len(APPS) + PER_PAGE - 1) // PER_PAGE
    if pages > 1:
        pg = "PAG {}/{}".format(page + 1, pages)
        s.text(pg, 158 - 8 * len(pg), 113, 1)
    s.show()
    return up // 60

def error_screen(name, e):
    s.set_color(rgb(255, 255, 255), bg=rgb(150, 0, 0))
    s.activate()
    s.fill(0)
    s.text("ERRO EM " + name[:12], 0, 0, 1)
    msg = type(e).__name__ + ": " + str(e)
    for i in range(10):
        s.text(msg[i * 20:(i + 1) * 20], 0, 14 + i * 9, 1)
    s.text("aperte A", 0, 110, 1)
    s.show()
    hw.wait_release()
    while not btnA.pressed():
        time.sleep_ms(10)

def launch(name, mod):
    beep(1200, 40)
    gc.collect()
    try:
        m = __import__(mod)
        m.run()
    except Exception as e:
        sys.print_exception(e)
        error_screen(name, e)
    # descarrega o aplicativo para liberar memoria
    if mod in sys.modules:
        del sys.modules[mod]
    gc.collect()

def main():
    sel = 0
    while True:
        s.set_color(rgb(255, 255, 255), bg=rgb(20, 50, 130))
        s.activate()
        hw.wait_release()
        minute = draw(sel)
        shown = time.ticks_ms()
        while True:
            n = len(APPS)
            moved = False
            if btnR.repeat():
                sel = (sel + 1) % n; moved = True
            if btnL.repeat():
                sel = (sel - 1) % n; moved = True
            if btnD.repeat():
                if sel + COLS < n:
                    sel += COLS
                elif sel // COLS < (n - 1) // COLS:
                    sel = n - 1                  # linha de baixo incompleta
                moved = True
            if btnU.repeat():
                if sel >= COLS:
                    sel -= COLS
                moved = True
            if moved:
                beep(900, 15)
                minute = draw(sel)
                shown = time.ticks_ms()
            if btnA.pressed():
                launch(*APPS[sel])
                break
            if time.ticks_ms() // 60000 != minute or time.ticks_diff(time.ticks_ms(), shown) >= 10000:
                minute = draw(sel)
                shown = time.ticks_ms()
            update_beep()
            time.sleep_ms(5)
