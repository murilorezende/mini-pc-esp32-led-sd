# app_notas.py - bloco de notas
# Lista:  cima/baixo escolhem | A abre | MENU (toque) apaga | B volta
# Editor: teclado na tela (setas escolhem a tecla, A digita, B apaga,
#         tecla enter = nova linha) | MENU (toque) troca o teclado |
#         MENU (segurar) salva e volta para a lista
import time, os, gc
import hw
from hw import pcs as s, rgb, btnA, btnB, btnU, btnD, btnM, beep, update_beep
from kbd import Keyboard

DIR = "notas"
MAX = 4000                  # tamanho maximo de cada nota
COLS, ROWS = 20, 8          # area de texto no editor
LIST_ROWS = 9

def ensure_dir():
    try:
        os.mkdir(DIR)
    except OSError:
        pass

def notes():
    out = []
    for f in os.listdir(DIR):
        if f.startswith("n") and f.endswith(".txt"):
            try:
                out.append(int(f[1:-4]))
            except ValueError:
                pass
    out.sort()
    return ["n{}.txt".format(n) for n in out]

def path(fn):
    return DIR + "/" + fn

def read(fn):
    try:
        with open(path(fn)) as f:
            return f.read()
    except OSError:
        return ""

def title(fn):
    t = read(fn)[:60].split("\n")[0].strip()
    return t if t else "(vazia)"

def new_name():
    ns = notes()
    last = int(ns[-1][1:-4]) if ns else 0
    return "n{}.txt".format(last + 1)

def wrap(text):
    # quebra o texto em linhas de COLS colunas; a ultima linha tem o cursor
    lines = []
    for para in text.split("\n"):
        while len(para) >= COLS:
            lines.append(para[:COLS])
            para = para[COLS:]
        lines.append(para)
    return lines

def editor(fn):
    text = read(fn)
    saved = text
    kb = Keyboard(s, 80)
    hw.wait_release()
    dirty = True
    blink, blink_t = True, time.ticks_ms()
    while True:
        ev = kb.poll()
        if ev is not None:
            dirty = True
            if ev == "enter":
                if len(text) < MAX:
                    text += "\n"
            elif ev == "bs":
                text = text[:-1]
            elif isinstance(ev, tuple) and len(text) < MAX:
                text += ev[1]
        m = btnM.tap_hold()
        if m == "tap":
            kb.next_layer()
            dirty = True
        elif m == "hold":
            break
        now = time.ticks_ms()
        if time.ticks_diff(now, blink_t) >= 450:
            blink_t, blink, dirty = now, not blink, True
        if dirty:
            dirty = False
            s.fill(0)
            s.fill_rect(0, 0, 160, 9, 1)
            s.text("NOTA " + fn[1:-4] + ("*" if text != saved else ""), 2, 1, 0)
            s.text(kb.name(), 160 - 26, 1, 0)
            lines = wrap(text)
            shown = lines[-ROWS:]
            for i, t in enumerate(shown):
                s.text(t, 0, 11 + i * 8, 1)
            if blink:
                s.fill_rect(len(shown[-1]) * 8, 11 + (len(shown) - 1) * 8, 7, 8, 1)
            s.hline(0, 78, 160, 1)
            kb.draw()
            s.show()
        update_beep()
        time.sleep_ms(5)
    if text != saved:
        with open(path(fn), "w") as f:
            f.write(text)
        beep(1500, 60)
    hw.wait_release()

def run():
    s.set_color(rgb(255, 250, 200), bg=rgb(60, 50, 10))
    s.activate()
    ensure_dir()
    sel = 0
    hw.wait_release()
    while True:
        files = notes()
        titles = [title(f) for f in files]
        n = len(files) + 1                        # +1 = "nova nota"
        sel = min(sel, n - 1)
        redraw = True
        action = None
        while action is None:
            if redraw:
                redraw = False
                s.fill(0)
                s.fill_rect(0, 0, 160, 9, 1)
                s.text("NOTAS", 2, 1, 0)
                cnt = str(len(files))
                s.text(cnt, 158 - 8 * len(cnt), 1, 0)
                top = max(0, sel - LIST_ROWS + 1)
                for i in range(top, min(n, top + LIST_ROWS)):
                    y = 12 + (i - top) * 10
                    lab = "+ NOVA NOTA" if i == 0 else titles[i - 1][:19]
                    if i == sel:
                        s.fill_rect(0, y - 1, 160, 10, 1)
                        s.text(lab, 4, y, 0)
                    else:
                        s.text(lab, 4, y, 1)
                s.hline(0, 106, 160, 1)
                s.text("A:abrir MENU:apagar", 2, 110, 1)
                s.show()
            if btnU.repeat():
                sel = (sel - 1) % n; redraw = True; beep(900, 10)
            if btnD.repeat():
                sel = (sel + 1) % n; redraw = True; beep(900, 10)
            if btnA.pressed():
                action = "open"
            if btnB.pressed():
                action = "exit"
            m = btnM.tap_hold()
            if m == "hold":
                action = "exit"
            elif m == "tap" and sel > 0:
                if hw.ask(s, "APAGAR NOTA?"):
                    os.remove(path(files[sel - 1]))
                    beep(400, 80)
                    action = "reload"
                else:
                    redraw = True
            update_beep()
            time.sleep_ms(5)
        if action == "exit":
            break
        if action == "open":
            beep(1200, 30)
            fn = new_name() if sel == 0 else files[sel - 1]
            editor(fn)
            if sel == 0 and read(fn):
                sel = len(notes())               # vai para a nota criada
            gc.collect()
    hw.wait_release()
