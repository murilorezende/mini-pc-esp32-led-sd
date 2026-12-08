# app_term.py - terminal Python na tela
# Digite um comando no teclado da tela e aperte a tecla enter (EN).
# MENU (toque): trocar teclado | MENU (segurar): voltar a area de trabalho
import time, sys, gc
import hw
from hw import pcs as s, rgb, btnM, update_beep
from kbd import Keyboard

COLS = 20
OUT_LINES = 7
lines = []
ns = {}

def add(text):
    for part in str(text).split("\n"):
        if not part:
            lines.append("")
        while part:
            lines.append(part[:COLS])
            part = part[COLS:]
    del lines[:-60]

def _print(*args, sep=" ", end="\n"):
    add(sep.join(str(a) for a in args) + ("" if end == "\n" else end))

def _cls():
    lines.clear()

def _mem():
    gc.collect()
    return "{} bytes livres".format(gc.mem_free())

def _ajuda():
    for t in ("Exemplos:", "2**10", "x = 5", "x * 3 + 1",
              "[i*i for i in range(5)]", "import math",
              "math.sqrt(2)", "mem()   cls()",
              "MENU: muda teclado", "seg. MENU: sair"):
        add(t)

def execute(src):
    add(">" + src)
    try:
        try:
            v = eval(src, ns)
            if v is not None:
                add(repr(v))
                ns["_"] = v
        except SyntaxError:
            exec(src, ns)
    except Exception as e:
        add("Erro " + type(e).__name__)
        if str(e):
            add(str(e))

def draw(kb, line, blink):
    s.fill(0)
    s.fill_rect(0, 0, 160, 9, 1)
    s.text("TERMINAL", 2, 1, 0)
    s.text(kb.name(), 160 - 26, 1, 0)
    shown = lines[-OUT_LINES:]
    for i, t in enumerate(shown):
        s.text(t, 0, 11 + i * 8, 1)
    vis = (">" + line)[-(COLS - 1):]
    s.text(vis, 0, 69, 1)
    if blink:
        s.fill_rect(len(vis) * 8, 69, 7, 8, 1)
    s.hline(0, 78, 160, 1)
    kb.draw()
    s.show()

def run():
    global ns
    s.set_color(rgb(80, 255, 120), bg=rgb(0, 20, 0))
    s.activate()
    ns = {"__name__": "terminal", "print": _print, "cls": _cls,
          "mem": _mem, "ajuda": _ajuda}
    if not lines:
        add("MicroPython " + ".".join(str(v) for v in sys.implementation.version[:3]))
        add("ajuda() para dicas")
    kb = Keyboard(s, 80)
    line = ""
    hw.wait_release()
    dirty = True
    blink_t = time.ticks_ms()
    blink = True
    while True:
        ev = kb.poll()
        if ev is not None:
            dirty = True
            if ev == "enter":
                if line.strip():
                    execute(line)
                line = ""
            elif ev == "bs":
                line = line[:-1]
            elif isinstance(ev, tuple):
                if len(line) < 200:
                    line += ev[1]
        m = btnM.tap_hold()
        if m == "tap":
            kb.next_layer()
            dirty = True
        elif m == "hold":
            break
        now = time.ticks_ms()
        if time.ticks_diff(now, blink_t) >= 450:
            blink_t = now
            blink = not blink
            dirty = True
        if dirty:
            draw(kb, line, blink)
            dirty = False
        update_beep()
        time.sleep_ms(5)
    hw.wait_release()
