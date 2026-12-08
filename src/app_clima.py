# app_clima.py - temperatura e umidade (sensor DHT11/DHT22 no GPIO 18)
# A: alterna o grafico entre temperatura e umidade
# B ou MENU (segurar): voltar
import time
import hw
from hw import pcs as s, rgb, btnA, btnB, btnM, beep, update_beep

N = 160                     # pontos no grafico (1 leitura a cada 2 s = 5 min)
GY, GH = 52, 56             # area do grafico

def graph(data, unit):
    s.rect(0, GY - 1, 160, GH + 2, 1)
    if len(data) < 2:
        s.text("coletando...", 32, GY + GH // 2 - 4, 1)
        return
    lo, hi = min(data), max(data)
    if hi - lo < 2:                      # escala minima de 2 unidades
        m = (hi + lo) / 2
        lo, hi = m - 1, m + 1
    span = hi - lo
    prev = None
    x0 = 160 - len(data)
    for i, v in enumerate(data):
        y = GY + GH - 1 - int((v - lo) * (GH - 1) / span)
        if prev is not None:
            s.line(x0 + i - 1, prev, x0 + i, y, 1)
        prev = y
    s.fill_rect(1, GY, 40, 9, 0)
    s.text("{:.0f}{}".format(hi, unit), 2, GY + 1, 1)
    s.fill_rect(1, GY + GH - 9, 40, 9, 0)
    s.text("{:.0f}{}".format(lo, unit), 2, GY + GH - 8, 1)

def run():
    s.set_color(rgb(140, 220, 255), bg=rgb(0, 25, 45))
    s.activate()
    hw.wait_release()
    temps, hums = [], []
    tmin = tmax = None
    val = None
    show_hum = False
    last = None
    dirty = True
    while True:
        if btnM.tap_hold() == "hold" or btnB.pressed():
            break
        if btnA.pressed():
            show_hum = not show_hum
            beep(1000, 20)
            dirty = True
        now = time.ticks_ms()
        if last is None or time.ticks_diff(now, last) >= 2000:
            last = now
            val = hw.climate(0)
            if val:
                t, h, _ = val
                temps.append(t)
                hums.append(h)
                del temps[:-N]
                del hums[:-N]
                tmin = t if tmin is None else min(tmin, t)
                tmax = t if tmax is None else max(tmax, t)
            dirty = True
        if dirty:
            dirty = False
            s.fill(0)
            s.fill_rect(0, 0, 160, 9, 1)
            s.text("CLIMA", 2, 1, 0)
            if val:
                s.text(val[2], 160 - 42, 1, 0)
                t, h, _ = val
                s.text("TEMPERATURA", 0, 12, 1)
                s.text("UMIDADE", 104, 12, 1)
                s.text2x("{:.1f}C".format(t), 0, 22, 1)
                s.text2x("{:.0f}%".format(h), 104, 22, 1)
                s.text("MIN {:.1f}  MAX {:.1f}".format(tmin, tmax), 0, 41, 1)
                if show_hum:
                    graph(hums, "%")
                else:
                    graph(temps, "C")
                s.text("A:" + ("TEMPERATURA" if show_hum else "UMIDADE"), 0, 112, 1)
            else:
                s.text("SENSOR NAO RESPONDE", 0, 20, 1)
                s.text("Confira a ligacao:", 0, 40, 1)
                s.text(" VCC -> 3V3", 0, 52, 1)
                s.text(" DAT -> GPIO {}".format(hw.DHT_PIN), 0, 62, 1)
                s.text(" GND -> GND", 0, 72, 1)
                s.text("tentando de novo...", 0, 92, 1)
            s.show()
        update_beep()
        time.sleep_ms(10)
    hw.wait_release()
