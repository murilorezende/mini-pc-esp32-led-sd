# app_sys.py - informacoes do sistema e teste dos 7 botoes
# MENU (segurar): sair
import time, gc, os, sys, machine
import hw
from hw import pcs as s, rgb, btnM, update_beep, BUTTONS

NAMES = ("CIMA", "BAIXO", "ESQ", "DIR", "A", "B", "MENU")
PINS = (hw.BTN_UP, hw.BTN_DOWN, hw.BTN_LEFT, hw.BTN_RIGHT, hw.BTN_A, hw.BTN_B, hw.BTN_MENU)

def run():
    s.set_color(rgb(255, 220, 120), bg=rgb(40, 20, 0))
    s.activate()
    sd = hw.sd_free()                     # le o cartao uma vez ao abrir
    sd_txt = "Cartao {} livre".format(hw.human(sd[0])) if sd else "Cartao: ausente"
    hw.wait_release()
    last = None
    while True:
        if btnM.tap_hold() == "hold":
            break
        gc.collect()
        up = time.ticks_ms() // 1000
        held = tuple(b.held() for b in BUTTONS)
        state = (up, held)
        if state != last:
            last = state
            s.fill(0)
            s.fill_rect(0, 0, 160, 9, 1)
            s.text("SISTEMA", 2, 1, 0)
            s.text("MENU:sair", 86, 1, 0)
            v = ".".join(str(x) for x in sys.implementation.version[:3])
            try:
                st = os.statvfs("/")
                disk = st[0] * st[3]
            except Exception:
                disk = 0
            info = ("MicroPython " + v,
                    "CPU  {} MHz".format(machine.freq() // 1000000),
                    "RAM  {} KB livre".format(gc.mem_free() // 1024),
                    "Disco {} livre".format(hw.human(disk)),
                    sd_txt[:20],
                    "Ligado {:02d}:{:02d}:{:02d}".format(up // 3600, up // 60 % 60, up % 60))
            for i, t in enumerate(info):
                s.text(t, 0, 11 + i * 9, 1)
            s.hline(0, 65, 160, 1)
            s.text("TESTE DOS BOTOES:", 0, 68, 1)
            for i, n in enumerate(NAMES):
                x, y = (i % 4) * 40, 78 + (i // 4) * 21
                if held[i]:
                    s.fill_rect(x, y, 39, 18, 1)
                else:
                    s.rect(x, y, 39, 18, 1)
                col = 0 if held[i] else 1
                s.text(n, x + (39 - 8 * len(n)) // 2, y + 2, col)
                gp = str(PINS[i])
                s.text(gp, x + (39 - 8 * len(gp)) // 2, y + 10, col)
            s.show()
        update_beep()
        time.sleep_ms(30)
    hw.wait_release()
