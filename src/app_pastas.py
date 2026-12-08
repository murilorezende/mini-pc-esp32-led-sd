# app_pastas.py - gerenciador de arquivos (memoria interna e cartao SD)
# Cima/baixo: escolher | A: abrir pasta ou ver arquivo
# MENU (toque): opcoes do item (copiar para o outro local, apagar)
# B: voltar uma pasta | MENU (segurar): sair
import time, os, gc
import hw
from hw import pcs as s, rgb, btnA, btnB, btnU, btnD, btnL, btnR, btnM, beep, update_beep

ROWS = 10
PROTECT = ("main.py",)            # arquivos do sistema na raiz da memoria

def is_dir(path):
    try:
        return os.stat(path)[0] & 0x4000 != 0
    except OSError:
        return False

def size(path):
    try:
        return os.stat(path)[6]
    except OSError:
        return 0

def join(a, b):
    return (a.rstrip("/") + "/" + b) if a != "/" else "/" + b

def parent(p):
    p = p.rstrip("/")
    i = p.rfind("/")
    return p[:i] if i > 0 else "/"

def storage(p):
    return "sd" if p == "/sd" or p.startswith("/sd/") else "mem"

def protected(path):
    name = path.rsplit("/", 1)[-1]
    return storage(path) == "mem" and parent(path) == "/" and (
        name in PROTECT or name.endswith(".mpy"))

def listing(path):
    out = []
    for name in os.listdir(path):
        if path == "/" and name == "sd":
            continue                     # o cartao aparece como local proprio
        full = join(path, name)
        out.append((not is_dir(full), name.lower(), name))
    out.sort()
    return [(n, not f) for f, _, n in out]

def message(text, wait=True):
    s.fill_rect(8, 44, 144, 30, 0)
    s.rect(8, 44, 144, 30, 1)
    s.text(text[:17], 80 - 4 * len(text[:17]), 51, 1)
    if wait:
        s.text("(aperte A)", 40, 62, 1)
    s.show()
    if wait:
        hw.wait_release()
        while not (btnA.pressed() or btnB.pressed()):
            update_beep()
            time.sleep_ms(10)
        hw.wait_release()

def menu(title, opts):
    sel = 0
    hw.wait_release()
    redraw = True
    h = 16 + len(opts) * 13
    y0 = 60 - h // 2
    while True:
        if redraw:
            s.fill_rect(10, y0, 140, h, 0)
            s.rect(10, y0, 140, h, 1)
            s.text(title[:16], 16, y0 + 4, 1)
            for i, o in enumerate(opts):
                y = y0 + 16 + i * 13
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
            sel = None
            break
        update_beep()
        time.sleep_ms(5)
    hw.wait_release()
    return None if sel is None else opts[sel]

def copy(src, dst_dir):
    name = src.rsplit("/", 1)[-1]
    dst = join(dst_dir, name)
    try:
        os.stat(dst)
        if not hw.ask(s, "SUBSTITUIR?"):
            return
    except OSError:
        pass
    total = max(1, size(src))
    done = 0
    buf = bytearray(1024)
    mv = memoryview(buf)
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        while True:
            n = fi.readinto(buf)
            if not n:
                break
            fo.write(mv[:n])
            done += n
            message("COPIANDO {}%".format(done * 100 // total), False)
    beep(1500, 60)
    message("COPIADO!")

def viewer(path):
    try:
        with open(path, "rb") as f:
            data = f.read(16384)
        text = data.decode()
        if "\x00" in text:
            raise UnicodeError
    except (UnicodeError, ValueError):
        message("ARQUIVO BINARIO")
        return
    except OSError as e:
        message("ERRO AO LER")
        return
    lines = []
    for para in text.split("\n"):
        para = para.replace("\r", "").replace("\t", "  ")
        while len(para) > 20:
            lines.append(para[:20])
            para = para[20:]
        lines.append(para)
    del text, data
    gc.collect()
    page = 13
    top = 0
    name = path.rsplit("/", 1)[-1]
    hw.wait_release()
    redraw = True
    while True:
        if redraw:
            s.fill(0)
            s.fill_rect(0, 0, 160, 9, 1)
            s.text(name[:13], 2, 1, 0)
            pos = "{}/{}".format(min(top + page, len(lines)), len(lines))
            s.text(pos[-6:], 158 - 8 * len(pos[-6:]), 1, 0)
            for i, t in enumerate(lines[top:top + page]):
                s.text(t, 0, 11 + i * 8, 1)
            s.show()
            redraw = False
        last = max(0, len(lines) - page)
        if btnD.repeat(300, 60) and top < last:
            top += 1; redraw = True
        if btnU.repeat(300, 60) and top > 0:
            top -= 1; redraw = True
        if btnR.repeat() and top < last:
            top = min(last, top + page); redraw = True
        if btnL.repeat() and top > 0:
            top = max(0, top - page); redraw = True
        if btnB.pressed() or btnA.pressed() or btnM.tap_hold():
            break
        update_beep()
        time.sleep_ms(5)
    hw.wait_release()

def places():
    # tela inicial: escolher memoria interna ou cartao
    opts = ["MEMORIA INTERNA", "CARTAO SD"]
    sel = 0
    hw.wait_release()
    redraw = True
    while True:
        if redraw:
            s.fill(0)
            s.fill_rect(0, 0, 160, 9, 1)
            s.text("PASTAS", 2, 1, 0)
            st = os.statvfs("/")
            info = ["{} livre".format(hw.human(st[0] * st[3])), ""]
            sd = hw.sd_free()
            info[1] = "{} livre".format(hw.human(sd[0])) if sd else "sem cartao"
            for i, o in enumerate(opts):
                y = 20 + i * 34
                if i == sel:
                    s.fill_rect(0, y - 3, 160, 30, 1)
                c = 0 if i == sel else 1
                s.text(o, 8, y, c)
                s.text(info[i], 8, y + 12, c)
            s.hline(0, 106, 160, 1)
            s.text("A:abrir B:sair", 2, 110, 1)
            s.show()
            redraw = False
        if btnU.pressed() or btnD.pressed():
            sel ^= 1; redraw = True; beep(900, 10)
        if btnA.pressed():
            if sel == 1 and not hw.sd_mount():
                message("CARTAO NAO LIDO")
                redraw = True
                continue
            hw.wait_release()
            return "/" if sel == 0 else "/sd"
        if btnB.pressed() or btnM.tap_hold() == "hold":
            return None
        update_beep()
        time.sleep_ms(5)

def browse(root):
    path = root
    sel = 0
    hw.wait_release()
    while True:
        try:
            items = listing(path)
        except OSError:
            message("ERRO NA PASTA")
            return
        n = len(items)
        sel = min(sel, max(0, n - 1))
        redraw = True
        action = None
        while action is None:
            if redraw:
                s.fill(0)
                s.fill_rect(0, 0, 160, 9, 1)
                where = ("SD" if storage(path) == "sd" else "MEM") + ":" + (path[3:] if storage(path) == "sd" else path)
                s.text(where[-19:], 2, 1, 0)
                if not items:
                    s.text("(pasta vazia)", 24, 50, 1)
                top = max(0, sel - ROWS + 1)
                for i in range(top, min(n, top + ROWS)):
                    name, d = items[i]
                    y = 11 + (i - top) * 9
                    right = "/" if d else hw.human(size(join(path, name)))
                    lab = name[:19 - len(right)]
                    if i == sel:
                        s.fill_rect(0, y - 1, 160, 9, 1)
                    c = 0 if i == sel else 1
                    s.text(lab, 1, y, c)
                    s.text(right, 159 - 8 * len(right), y, c)
                s.hline(0, 103, 160, 1)
                s.text("A:abrir MENU:opcoes", 2, 106, 1)
                s.text("B:voltar", 2, 114, 1)
                s.show()
                redraw = False
            if n and btnD.repeat():
                sel = (sel + 1) % n; redraw = True
            if n and btnU.repeat():
                sel = (sel - 1) % n; redraw = True
            if btnA.pressed() and n:
                action = "open"
            if btnB.pressed():
                action = "back"
            m = btnM.tap_hold()
            if m == "hold":
                return "exit"
            if m == "tap" and n:
                action = "menu"
            update_beep()
            time.sleep_ms(5)
        if action == "back":
            if path == root:
                return None
            child = path.rsplit("/", 1)[-1]
            path = parent(path)
            names = [x[0] for x in listing(path)]
            sel = names.index(child) if child in names else 0
            continue
        name, d = items[sel]
        full = join(path, name)
        if action == "open":
            if d:
                path, sel = full, 0
            else:
                viewer(full)
            continue
        # opcoes do item
        other = "/sd" if storage(full) == "mem" else "/"
        opts = []
        if not d:
            opts.append("COPIAR P/ " + ("CARTAO" if other == "/sd" else "MEMORIA"))
        opts += ["APAGAR", "CANCELAR"]
        o = menu(name, opts)
        try:
            if o and o.startswith("COPIAR"):
                if other == "/sd" and not hw.sd_mount():
                    message("CARTAO NAO LIDO")
                else:
                    copy(full, other)
            elif o == "APAGAR":
                if protected(full):
                    message("ARQUIVO DO SISTEMA")
                elif hw.ask(s, "APAGAR?"):
                    if d:
                        os.rmdir(full)
                    else:
                        os.remove(full)
                    beep(400, 80)
        except OSError as e:
            message("PASTA NAO VAZIA" if d and o == "APAGAR" else "ERRO: " + str(e))
        gc.collect()

def run():
    s.set_color(rgb(220, 255, 220), bg=rgb(10, 45, 30))
    s.activate()
    while True:
        root = places()
        if root is None:
            break
        if browse(root) == "exit":
            break
    hw.wait_release()
