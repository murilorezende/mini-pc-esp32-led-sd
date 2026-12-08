# app_timer.py - cronometro e contagem regressiva
# MENU (toque): troca entre CRONOMETRO e TIMER | MENU (segurar): sair
# Cronometro: A inicia/pausa | B marca volta (rodando) ou zera (pausado)
# Timer: esquerda/direita escolhem minutos/segundos, cima/baixo ajustam,
#        A inicia/pausa, B zera. No fim toca um alarme (qualquer botao para).
import time
import hw
from hw import (pcs as s, rgb, btnA, btnB, btnU, btnD, btnL, btnR, btnM,
                beep, update_beep, BUTTONS)

def mmss(ms, tenths=False):
    ms = max(0, ms)
    sec = ms // 1000
    t = "{:02d}:{:02d}".format(sec // 60 % 100, sec % 60)
    if tenths:
        t += ".{}".format(ms // 100 % 10)
    return t

def run():
    s.set_color(rgb(255, 200, 90), bg=rgb(35, 18, 0))
    s.activate()
    mode = 0                       # 0 = cronometro, 1 = timer
    sw_run, sw_acc, sw_t0, laps = False, 0, 0, []
    t_set = hw.load_int("timer.txt", 60)          # segundos (lembra o ultimo)
    t_left = t_set * 1000
    t_run, t_end, field = False, 0, 0
    alarm, alarm_t, alarm_k = False, 0, 0
    hw.wait_release()
    last_draw = None
    while True:
        now = time.ticks_ms()
        m = btnM.tap_hold()
        if m == "hold":
            break
        if alarm:
            # alarme tocando: qualquer botao para
            if any(b.held() for b in BUTTONS[:6]) or m == "tap":
                alarm = False
                t_left = t_set * 1000          # pronto para comecar de novo
                hw.buzzer.duty_u16(0)
                hw.wait_release()
                last_draw = None
            elif time.ticks_diff(now, alarm_t) >= 0:
                alarm_k += 1
                alarm_t = time.ticks_add(now, 180)
                if alarm_k % 4 == 3:
                    hw.buzzer.duty_u16(0)
                else:
                    beep(1800 if alarm_k % 2 else 1300, 170)
        elif m == "tap":
            mode ^= 1
            beep(1000, 20)
            last_draw = None
        elif mode == 0:
            if btnA.pressed():
                if sw_run:
                    sw_acc += time.ticks_diff(now, sw_t0)
                else:
                    sw_t0 = now
                sw_run = not sw_run
                beep(1400, 20)
            if btnB.pressed():
                if sw_run:
                    laps.insert(0, sw_acc + time.ticks_diff(now, sw_t0))
                    del laps[4:]
                    beep(1700, 20)
                else:
                    sw_acc, laps = 0, []
                    beep(700, 30)
        else:
            if t_run:
                if btnA.pressed():
                    t_left = time.ticks_diff(t_end, now)
                    t_run = False
                    beep(1400, 20)
                elif time.ticks_diff(t_end, now) <= 0:
                    t_run, t_left = False, 0
                    alarm, alarm_t, alarm_k = True, now, 0
            else:
                if btnL.pressed():
                    field = 0
                if btnR.pressed():
                    field = 1
                step = 60 if field == 0 else 1
                if btnU.repeat(400, 80):
                    t_set = min(99 * 60 + 59, t_set + step)
                    t_left = t_set * 1000
                    beep(1100, 8)
                if btnD.repeat(400, 80):
                    t_set = max(0, t_set - step)
                    t_left = t_set * 1000
                    beep(900, 8)
                if btnA.pressed() and t_left > 0:
                    hw.save_int("timer.txt", t_set)
                    t_end = time.ticks_add(now, t_left)
                    t_run = True
                    beep(1400, 20)
                if btnB.pressed():
                    t_left = t_set * 1000
                    beep(700, 30)

        # ---- desenho (no maximo a cada 100 ms) ----
        if mode == 0:
            cur = sw_acc + (time.ticks_diff(now, sw_t0) if sw_run else 0)
        else:
            cur = time.ticks_diff(t_end, now) if t_run else t_left
        key = (mode, cur // 100, sw_run, t_run, field, alarm and (now // 300) % 2, len(laps))
        if key != last_draw:
            last_draw = key
            s.fill(0)
            inv = alarm and (now // 300) % 2
            s.fill_rect(0, 0, 160, 9, 1)
            s.text("CRONOMETRO" if mode == 0 else "TIMER", 2, 1, 0)
            s.text("MENU", 126, 1, 0)
            if mode == 0:
                t = mmss(cur, True)
                s.textbig(t[:5], 4, 18, 3)
                s.text2x(t[5:], 126, 26)
                s.text("RODANDO" if sw_run else ("PAUSADO" if cur else "PARADO"), 52, 46, 1)
                for i, lp in enumerate(laps):
                    s.text("VOLTA {}  {}".format(len(laps) - i, mmss(lp, True)), 4, 58 + i * 9, 1)
                s.hline(0, 95, 160, 1)
                s.text("A:iniciar/pausar", 2, 99, 1)
                s.text("B:" + ("marcar volta" if sw_run else "zerar"), 2, 110, 1)
            else:
                t = mmss(cur + (999 if t_run else 0))
                s.textbig(t, 20, 18, 3)
                if not t_run and not alarm:
                    s.fill_rect(20 + field * 72, 45, 48, 3, 1)
                if alarm:
                    s.text("TEMPO ESGOTADO!", 20, 54, 1)
                else:
                    s.text("RODANDO" if t_run else "PAUSADO", 52, 54, 1)
                total = max(1, t_set * 1000)
                s.rect(0, 66, 160, 8, 1)
                s.fill_rect(1, 67, int(158 * min(cur, total) / total), 6, 1)
                s.hline(0, 84, 160, 1)
                s.text("setas: ajustar", 2, 88, 1)
                s.text("A:iniciar/pausar", 2, 99, 1)
                s.text("B:zerar", 2, 110, 1)
            if inv:
                for p in range(len(s.buf)):
                    s.buf[p] ^= 0xFF
            s.show()
        update_beep()
        time.sleep_ms(5)
    hw.buzzer.duty_u16(0)
    hw.wait_release()
