# app_piano.py - piano no buzzer
# Notas (segure para soar):  <  ^  >  v  A  B
#   banco 1:                 DO RE MI FA SOL LA
#   banco 2:                 SI DO RE MI FA SOL (uma oitava acima)
# MENU (toque): troca o banco | MENU (segurar): opcoes
#   (gravar, tocar a gravacao, mudar a oitava, sair)
import time
import hw
from hw import (pcs as s, rgb, btnA, btnB, btnU, btnD, btnL, btnR, btnM,
                buzzer, beep, update_beep)

WHITE = (0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19)   # semitons a partir do DO
NAMES = ("DO", "RE", "MI", "FA", "SOL", "LA", "SI")
KEYS = (btnL, btnU, btnR, btnD, btnA, btnB)
SYMS = ("<", "^", ">", "v", "A", "B")
KX, KY, KW, KH = 2, 40, 13, 58
FILE = "piano.txt"
MAXEV = 400

def freq(i, octave):
    return int(261.63 * 2 ** ((WHITE[i] + (octave - 4) * 12) / 12))

def sound(f):
    if f:
        buzzer.freq(f)
        buzzer.duty_u16(32768)
    else:
        buzzer.duty_u16(0)

def load():
    ev = []
    try:
        with open(FILE) as f:
            for line in f:
                t, n, o = line.split(",")
                ev.append((int(t), int(n), int(o)))
    except Exception:
        pass
    return ev

def save(ev):
    with open(FILE, "w") as f:
        for t, n, o in ev:
            f.write("{},{},{}\n".format(t, n, o))

def draw(note, octave, bank, rec, playing, has_rec):
    s.fill(0)
    s.fill_rect(0, 0, 160, 9, 1)
    s.text("PIANO", 2, 1, 0)
    s.text("OIT " + str(octave), 104, 1, 0)
    if note is not None:
        nm = NAMES[note % 7] + str(octave + (1 if note >= 7 else 0))
        s.text2x(nm, 4, 14)
    if rec:
        s.fill_rect(118, 14, 40, 11, 1)
        s.text("REC", 126, 16, 0)
    elif playing:
        s.text("TOCANDO", 104, 16, 1)
    s.text("BANCO " + str(bank + 1), 104, 28, 1)
    # teclas brancas
    for i in range(12):
        x = KX + i * KW
        if i == note:
            s.fill_rect(x, KY, KW + 1, KH, 1)
        else:
            s.rect(x, KY, KW + 1, KH, 1)
    # teclas pretas (enfeite): depois de DO, RE, FA, SOL e LA
    for i in range(11):
        if WHITE[i + 1] - WHITE[i] == 2:
            x = KX + (i + 1) * KW - 4
            s.fill_rect(x - 1, KY, 11, 36, 0)
            s.fill_rect(x, KY, 9, 35, 1)
    # botao de cada nota do banco atual
    for k in range(6):
        i = bank * 6 + k
        s.text(SYMS[k], KX + i * KW + 3, KY + KH + 2, 1)
    s.text("MENU:banco seg:menu", 2, 112, 1)
    s.show()

def menu(rec, has_rec, octave):
    opts = ["PARAR GRAVACAO" if rec else "GRAVAR",
            "TOCAR GRAVACAO" if has_rec else "(sem gravacao)",
            "OITAVA -", "OITAVA +", "SAIR"]
    sel = 0
    hw.wait_release()
    redraw = True
    while True:
        if redraw:
            s.fill_rect(14, 22, 132, 76, 0)
            s.rect(14, 22, 132, 76, 1)
            for i, o in enumerate(opts):
                y = 27 + i * 13
                if i == sel:
                    s.fill_rect(18, y - 2, 124, 12, 1)
                    s.text(o, 22, y, 0)
                else:
                    s.text(o, 22, y, 1)
            s.show()
            redraw = False
        if btnU.repeat():
            sel = (sel - 1) % len(opts); redraw = True; beep(900, 10)
        if btnD.repeat():
            sel = (sel + 1) % len(opts); redraw = True; beep(900, 10)
        if btnA.pressed():
            break
        if btnB.pressed() or btnM.pressed():
            sel = None
            break
        update_beep()
        time.sleep_ms(5)
    hw.wait_release()
    return sel

def run():
    s.set_color(rgb(255, 255, 255), bg=rgb(70, 20, 90))
    s.activate()
    octave, bank = 4, 0
    events = load()
    rec, rec_t0 = False, 0
    play_i, play_t0 = None, 0
    order = []
    note = None
    hw.wait_release()
    draw(note, octave, bank, rec, False, bool(events))
    while True:
        now = time.ticks_ms()
        m = btnM.tap_hold()
        if m == "tap":
            bank ^= 1
            beep(1000, 15)
        elif m == "hold":
            sound(0)
            note = None
            choice = menu(rec, bool(events), octave)
            if choice == 0:
                if rec:
                    rec = False
                    events.append((time.ticks_diff(now, rec_t0), -1, octave))
                    save(events)
                    beep(1500, 60)
                else:
                    rec, rec_t0, events = True, time.ticks_ms(), []
                    play_i = None
            elif choice == 1 and events and not rec:
                play_i, play_t0 = 0, time.ticks_ms()
            elif choice == 2:
                octave = max(2, octave - 1)
            elif choice == 3:
                octave = min(6, octave + 1)
            elif choice == 4:
                break
            order = []
            draw(note, octave, bank, rec, play_i is not None, bool(events))
            continue

        # tocando a gravacao: qualquer botao de nota interrompe
        if play_i is not None:
            if any(b.held() for b in KEYS):
                play_i = None
                sound(0)
                note = None
                hw.wait_release()
            else:
                t = time.ticks_diff(now, play_t0)
                changed = False
                while play_i < len(events) and events[play_i][0] <= t:
                    _, n, o = events[play_i]
                    note = None if n < 0 else n
                    sound(0 if n < 0 else freq(n, o))
                    play_i += 1
                    changed = True
                if play_i >= len(events):
                    play_i = None
                    sound(0)
                    note = None
                    changed = True
                if changed:
                    draw(note, octave, bank, rec, play_i is not None, bool(events))
            time.sleep_ms(2)
            continue

        # tocando ao vivo: vale o ultimo botao apertado que ainda esta segurado
        for k, b in enumerate(KEYS):
            if b.held():
                if k not in order:
                    order.append(k)
            elif k in order:
                order.remove(k)
        new = bank * 6 + order[-1] if order else None
        if new != note:
            note = new
            sound(freq(note, octave) if note is not None else 0)
            if rec and len(events) < MAXEV:
                events.append((time.ticks_diff(now, rec_t0),
                               -1 if note is None else note, octave))
            draw(note, octave, bank, rec, False, bool(events))
        update_beep()
        time.sleep_ms(2)
    sound(0)
    hw.wait_release()
