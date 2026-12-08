# jogos.py - os 7 jogos do console (tela 128x64 ampliada 2,5x)
# Aberto pelo icone JOGOS da area de trabalho; MENU volta para ela.
from machine import Pin
import framebuf, micropython, math, time, random
from array import array
from hw import (scr, rgb, btnA, btnB, btnU, btnD, btnL, btnR, btnM, beep, update_beep,
                beeping, pause, load_int, save_int, wait_release)

TM_CLK, TM_DIO = 18, 19      # placar opcional de 7 segmentos
PLACAR = False               # desligado: o GPIO 18 agora e do sensor de clima
W, H = 128, 64

# ================= TM1637 4-digit display driver =================
class TM1637:
    SEG = (0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F)

    def __init__(self, clk, dio, brightness=7):
        self.clk = Pin(clk, Pin.OUT, value=1)
        self.dio = Pin(dio, Pin.OUT, value=1)
        self.bri = brightness

    def _d(self):
        time.sleep_us(10)

    def _start(self):
        self.clk(1); self.dio(1); self._d()
        self.dio(0); self._d()
        self.clk(0); self._d()

    def _stop(self):
        self.clk(0); self.dio(0); self._d()
        self.clk(1); self._d()
        self.dio(1); self._d()

    def _byte(self, b):
        for i in range(8):
            self.dio((b >> i) & 1); self._d()
            self.clk(1); self._d()
            self.clk(0); self._d()
        self.clk(1); self._d()
        self.clk(0); self._d()

    def show(self, s):
        self._start(); self._byte(0x40); self._stop()
        self._start(); self._byte(0xC0)
        for ch in s:
            self._byte(self.SEG[int(ch)])
        self._stop()
        self._start(); self._byte(0x88 | self.bri); self._stop()

tm = TM1637(TM_CLK, TM_DIO, 7) if PLACAR else None

def show_tm(n):
    if tm:
        tm.show("{:04d}".format(n % 10000))

class Exit(Exception):
    # usada para sair dos jogos e voltar a area de trabalho
    pass

def confirm_exit():
    # janela "SAIR DO JOGO?": esquerda/direita escolhem, A confirma,
    # B ou MENU cancelam. Devolve True para sair.
    saved = bytes(scr.buf)
    sel = 1                                  # comeca no NAO
    wait_release()
    beep(600, 40)
    redraw = True
    while True:
        if redraw:
            scr.fill_rect(4, 14, 120, 38, 0)
            scr.rect(4, 14, 120, 38, 1)
            scr.rect(6, 16, 116, 34, 1)
            scr.text("SAIR DO JOGO?", 12, 21, 1)
            for i, lab in enumerate(("SIM", "NAO")):
                x = 26 + i * 48
                if i == sel:
                    scr.fill_rect(x - 4, 34, 32, 11, 1)
                    scr.text(lab, x, 36, 0)
                else:
                    scr.rect(x - 4, 34, 32, 11, 1)
                    scr.text(lab, x, 36, 1)
            scr.show()
            redraw = False
        if btnL.pressed() and sel != 0:
            sel = 0; redraw = True; beep(900, 15)
        if btnR.pressed() and sel != 1:
            sel = 1; redraw = True; beep(900, 15)
        if btnA.pressed():
            break
        if btnB.pressed() or btnM.pressed():
            sel = 1
            break
        update_beep()
        time.sleep_ms(5)
    if sel == 0:
        beep(400, 80)
        return True
    scr.buf[:] = saved                       # volta a tela como estava
    scr.show()
    wait_release()
    return False

def wait_buttons():
    # A = jogar, B = voltar, MENU = perguntar se quer sair
    # na pausa inicial A/B sao ignorados (evita toque acidental),
    # mas um toque em MENU ja vale
    menu = False
    btnM.sync()
    t = time.ticks_add(time.ticks_ms(), 400)
    while time.ticks_diff(t, time.ticks_ms()) > 0:
        if btnM.pressed():
            menu = True
        update_beep()
        time.sleep_ms(5)
    btnA.sync(); btnB.sync()
    while True:
        update_beep()
        if btnA.pressed():
            return "A"
        if btnB.pressed():
            return "B"
        if (menu or btnM.pressed()) and confirm_exit():
            raise Exit
        menu = False
        time.sleep_ms(5)

# ================= jogo 1: dino =================
class Dino:
    HS = "hs_dino.txt"
    COLOR = rgb(255, 190, 0)
    X, W_, H_, CW = 18, 12, 14, 8

    def title(self):
        scr.fill(0)
        scr.text("WELCOME TO", 24, 6, 1)
        scr.text("DINO!", 44, 20, 1)
        scr.text("A: JUMP", 36, 38, 1)
        scr.text("A:PLAY B:MENU", 12, 54, 1)
        scr.show()

    def start(self):
        self.y = 48
        self.vy = 0.0
        self.jump = False
        self.cx = 128
        self.ch = random.randint(12, 19)
        self.score = 0
        self.speed = 3
        self.last = time.ticks_ms()
        btnA.sync()
        show_tm(0)
        beep(1000, 80)

    def draw_dino(self, x, y):
        scr.fill_rect(x + 2, y + 4, 8, 8, 1)
        scr.fill_rect(x + 5, y, 7, 8, 1)
        scr.fill_rect(x + 11, y + 3, 3, 4, 1)
        scr.pixel(x + 10, y + 2, 0)
        scr.line(x + 2, y + 6, x - 2, y + 3, 1)
        scr.vline(x + 4, y + 12, 3, 1)
        scr.vline(x + 9, y + 12, 3, 1)

    def draw_cactus(self, x, y):
        scr.fill_rect(x + 3, y, 4, self.ch, 1)
        if self.ch > 13:
            scr.fill_rect(x, y + 5, 3, 4, 1)
            scr.fill_rect(x + 7, y + 3, 3, 4, 1)

    def step(self):
        now = time.ticks_ms()
        if time.ticks_diff(now, self.last) < 35:
            return True
        self.last = now

        if btnA.pressed() and not self.jump:
            self.vy = -9.0
            self.jump = True
            beep(1200, 50)

        self.vy += 0.6
        self.y = int(self.y + self.vy)
        if self.y >= 48:
            self.y = 48
            self.vy = 0.0
            self.jump = False

        self.cx -= self.speed
        if self.cx < -self.CW:
            self.cx = 128 + random.randint(15, 59)
            self.ch = random.randint(12, 19)
            self.score += 1
            show_tm(self.score)
            if self.score % 5 == 0:
                self.speed += 1
                beep(1500, 60)

        if (self.X + self.W_ > self.cx and self.X < self.cx + self.CW and
                self.y + self.H_ > H - self.ch):
            return False

        scr.fill(0)
        scr.hline(0, 62, 128, 1)
        self.draw_dino(self.X, self.y)
        self.draw_cactus(self.cx, H - self.ch)
        scr.text("S:" + str(self.score), 85, 2, 1)
        scr.show()
        return True

# ================= jogo 2: space invaders =================
ALIEN = (
    framebuf.FrameBuffer(bytearray((0x18, 0x3C, 0x7E, 0xDB, 0xFF, 0x5A)), 8, 6, framebuf.MONO_HLSB),
    framebuf.FrameBuffer(bytearray((0x18, 0x3C, 0x7E, 0xDB, 0xFF, 0xA5)), 8, 6, framebuf.MONO_HLSB),
)
ROWS, COLS = 3, 6

class Invaders:
    HS = "hs_inv.txt"
    COLOR = rgb(60, 255, 60)

    def title(self):
        scr.fill(0)
        scr.text("SPACE", 44, 2, 1)
        scr.text("INVADERS", 32, 14, 1)
        scr.blit(ALIEN[0], 60, 27, 0)
        scr.text("A:LEFT B:RIGHT", 8, 40, 1)
        scr.text("A:PLAY B:MENU", 12, 54, 1)
        scr.show()

    def start(self):
        self.score = 0
        self.lives = 3
        self.wave = 0
        self.px = 60
        self.bullet = None
        self.ab = []
        self.last = 0
        self.hit_until = time.ticks_ms()
        self.new_wave()
        show_tm(0)
        beep(1000, 80)

    def new_wave(self):
        self.alive = [[True] * COLS for _ in range(ROWS)]
        self.count = ROWS * COLS
        self.ox, self.oy = 10, 10
        self.dir = 1
        self.frame = 0
        self.bullet = None
        self.ab = []
        self.next_move = time.ticks_ms()

    def hit_alien(self, bx, by):
        for r in range(ROWS):
            ay = self.oy + r * 9
            if by >= ay + 6 or by + 3 <= ay:
                continue
            for c in range(COLS):
                ax = self.ox + c * 14
                if self.alive[r][c] and ax <= bx < ax + 8:
                    self.alive[r][c] = False
                    self.count -= 1
                    return (ROWS - r) * 10
        return 0

    def step(self):
        now = time.ticks_ms()
        if time.ticks_diff(now, self.last) < 30:
            return True
        self.last = now

        # nave
        if btnA.held():
            self.px = max(0, self.px - 2)
        if btnB.held():
            self.px = min(W - 9, self.px + 2)

        # tiro automatico
        if self.bullet is None:
            self.bullet = [self.px + 4, 54]
        else:
            self.bullet[1] -= 4
            if self.bullet[1] < 0:
                self.bullet = None

        if self.bullet:
            pts = self.hit_alien(self.bullet[0], self.bullet[1])
            if pts:
                self.bullet = None
                self.score += pts
                show_tm(self.score)
                beep(1500, 40)

        if self.count == 0:
            self.wave += 1
            self.new_wave()
            beep(1800, 120)
            return True

        # movimento dos aliens
        if time.ticks_diff(now, self.next_move) >= 0:
            delay = max(50, 30 + self.count * 18 - self.wave * 30)
            self.next_move = time.ticks_add(now, delay)
            self.frame ^= 1
            cols = [c for c in range(COLS) if any(self.alive[r][c] for r in range(ROWS))]
            left = self.ox + cols[0] * 14
            right = self.ox + cols[-1] * 14 + 8
            if (self.dir > 0 and right + 2 > W) or (self.dir < 0 and left - 2 < 0):
                self.dir = -self.dir
                self.oy += 4
            else:
                self.ox += self.dir * 2
            if not beeping():
                beep(110 if self.frame else 90, 30)

        # tiros dos aliens
        if len(self.ab) < 2 + min(self.wave, 2) and random.random() < 0.04 + 0.01 * self.wave:
            c = random.randint(0, COLS - 1)
            for r in range(ROWS - 1, -1, -1):
                if self.alive[r][c]:
                    self.ab.append([self.ox + c * 14 + 4, self.oy + r * 9 + 6])
                    break

        hit = False
        for b in self.ab:
            b[1] += 2
            if b[1] + 3 >= 57 and self.px <= b[0] < self.px + 9:
                hit = True
        self.ab = [b for b in self.ab if b[1] < H]

        if hit and time.ticks_diff(now, self.hit_until) >= 0:
            self.lives -= 1
            self.ab = []
            self.hit_until = time.ticks_add(now, 1000)
            beep(200, 200)
            if self.lives <= 0:
                return False

        # aliens chegaram embaixo
        for r in range(ROWS - 1, -1, -1):
            if any(self.alive[r]):
                if self.oy + r * 9 + 6 >= 56:
                    return False
                break

        # desenho
        scr.fill(0)
        for r in range(ROWS):
            for c in range(COLS):
                if self.alive[r][c]:
                    scr.blit(ALIEN[self.frame], self.ox + c * 14, self.oy + r * 9, 0)
        blink = time.ticks_diff(now, self.hit_until) < 0 and (now // 100) % 2
        if not blink:
            scr.fill_rect(self.px, 60, 9, 3, 1)
            scr.fill_rect(self.px + 4, 57, 1, 3, 1)
        if self.bullet:
            scr.vline(self.bullet[0], self.bullet[1], 3, 1)
        for b in self.ab:
            scr.vline(b[0], b[1], 3, 1)
        scr.text(str(self.score), 0, 0, 1)
        for i in range(self.lives):
            scr.fill_rect(122 - i * 7, 2, 5, 3, 1)
        scr.show()
        return True

# ================= jogo 3: cobrinha =================
class Snake:
    HS = "hs_snake.txt"
    COLOR = rgb(170, 255, 0)
    GW, GH = 32, 16          # grade de celulas de 4x4 px
    DIRS = ((1, 0), (0, 1), (-1, 0), (0, -1))   # direita, baixo, esquerda, cima

    def title(self):
        scr.fill(0)
        scr.text("SNAKE", 44, 2, 1)
        for i in range(6):
            scr.fill_rect(44 + i * 5, 16, 4, 4, 1)
        scr.rect(80, 16, 4, 4, 1)
        scr.text("A: TURN LEFT", 16, 28, 1)
        scr.text("B: TURN RIGHT", 12, 38, 1)
        scr.text("A:PLAY B:MENU", 12, 54, 1)
        scr.show()

    def start(self):
        self.body = [(8, 8), (7, 8), (6, 8)]
        self.d = 0
        self.turns = []
        self.score = 0
        self.delay = 150
        self.last = time.ticks_ms()
        btnA.sync(); btnB.sync()
        self.place_food()
        show_tm(0)
        beep(1000, 80)

    def place_food(self):
        while True:
            f = (random.randint(1, self.GW - 2), random.randint(1, self.GH - 2))
            if f not in self.body:
                self.food = f
                return

    def step(self):
        # le os botoes sempre (guarda ate 2 curvas)
        if btnA.pressed() and len(self.turns) < 2:
            self.turns.append(3)
        if btnB.pressed() and len(self.turns) < 2:
            self.turns.append(1)

        now = time.ticks_ms()
        if time.ticks_diff(now, self.last) < self.delay:
            return True
        self.last = now

        if self.turns:
            self.d = (self.d + self.turns.pop(0)) % 4
        dx, dy = self.DIRS[self.d]
        hx, hy = self.body[0]
        nh = (hx + dx, hy + dy)

        # bateu na parede
        if nh[0] <= 0 or nh[0] >= self.GW - 1 or nh[1] <= 0 or nh[1] >= self.GH - 1:
            return False

        grow = nh == self.food
        if not grow:
            self.body.pop()
        # bateu no proprio corpo
        if nh in self.body:
            return False
        self.body.insert(0, nh)

        if grow:
            self.score += 1
            show_tm(self.score)
            beep(1500, 40)
            self.delay = max(60, self.delay - 5)
            self.place_food()

        scr.fill(0)
        scr.rect(2, 2, 124, 60, 1)
        for x, y in self.body:
            scr.fill_rect(x * 4, y * 4, 3, 3, 1)
        scr.rect(self.food[0] * 4, self.food[1] * 4, 3, 3, 1)
        scr.show()
        return True

# ================= jogo 4: enduro =================
class Enduro:
    HS = "hs_enduro.txt"
    COLOR = rgb(0, 210, 255)
    HZ = 18   # linha do horizonte

    def title(self):
        scr.fill(0)
        scr.text("ENDURO", 40, 2, 1)
        self.draw_player(64, 32)
        scr.text("A:LEFT B:RIGHT", 8, 40, 1)
        scr.text("A:PLAY B:MENU", 12, 54, 1)
        scr.show()

    def draw_player(self, x, yb):
        scr.fill_rect(x - 5, yb - 6, 11, 5, 1)       # carroceria
        scr.fill_rect(x - 3, yb - 10, 7, 4, 1)       # cabine
        scr.fill_rect(x - 2, yb - 9, 5, 2, 0)        # vidro
        scr.fill_rect(x - 7, yb - 4, 2, 4, 1)        # rodas traseiras
        scr.fill_rect(x + 6, yb - 4, 2, 4, 1)
        scr.fill_rect(x - 6, yb - 10, 2, 3, 1)       # rodas dianteiras
        scr.fill_rect(x + 5, yb - 10, 2, 3, 1)

    def start(self):
        self.px = 0.0          # posicao lateral (-1..1 = dentro da pista)
        self.speed = 0.0
        self.curve = 0.0
        self.target = 0.0
        self.next_curve = time.ticks_add(time.ticks_ms(), 3000)
        self.dist = 0.0
        self.bg = 0.0
        self.cars = []         # [profundidade 0..1, faixa]
        self.score = 0
        self.last = time.ticks_ms()
        show_tm(0)
        beep(1000, 80)

    def geo(self, y):
        p = (y - self.HZ) / (63 - self.HZ)
        w = 3 + p * 58
        c = 64 + self.curve * (1 - p) * (1 - p) * 50 - self.px * w
        return p, w, c

    def step(self):
        now = time.ticks_ms()
        if time.ticks_diff(now, self.last) < 30:
            return True
        self.last = now

        # direcao + forca centrifuga nas curvas
        if btnA.held():
            self.px -= 0.05
        if btnB.held():
            self.px += 0.05
        self.px -= self.curve * self.speed * 0.012
        self.px = max(-1.6, min(1.6, self.px))

        # fora da pista = perde velocidade
        vmax = min(2.5, 1.0 + self.score * 0.03)
        if abs(self.px) > 1.0:
            self.speed = max(0.3, self.speed - 0.06)
            if not beeping():
                beep(80, 30)
        else:
            self.speed = min(vmax, self.speed + 0.02)

        # curvas aleatorias
        if time.ticks_diff(now, self.next_curve) >= 0:
            self.target = random.choice((-1.0, -0.5, 0.0, 0.0, 0.5, 1.0))
            self.next_curve = time.ticks_add(now, random.randint(2000, 5000))
        if self.curve < self.target:
            self.curve = min(self.target, self.curve + 0.02)
        elif self.curve > self.target:
            self.curve = max(self.target, self.curve - 0.02)
        self.dist += self.speed * 0.4
        self.bg -= self.curve * self.speed * 1.5

        # carros adversarios (andam a 0.6)
        rel = self.speed - 0.6
        kept = []
        for car in self.cars:
            car[0] += rel * 0.025 * (0.3 + car[0] * 1.5)
            if car[0] > 1.15:
                self.score += 1
                show_tm(self.score)
                beep(1300, 30)
            elif car[0] < 0:
                self.score = max(0, self.score - 1)
                show_tm(self.score)
            else:
                kept.append(car)
        self.cars = kept
        if (rel > 0 and len(self.cars) < 2 + min(self.score // 10, 2)
                and random.random() < 0.03
                and all(c[0] > 0.2 for c in self.cars)):
            self.cars.append([0.01, random.choice((-0.6, 0.0, 0.6))])

        # ---- desenho ----
        scr.fill(0)
        scr.text(str(int(self.speed * 80)) + "KM", 0, 0, 1)

        # montanhas
        for i in range(4):
            mx = (i * 40 + int(self.bg)) % 160 - 16
            h = 5 + (i % 2) * 3
            scr.line(mx, self.HZ, mx + 8, self.HZ - h, 1)
            scr.line(mx + 8, self.HZ - h, mx + 16, self.HZ, 1)
        scr.hline(0, self.HZ, 128, 1)

        # pista
        pl = pr = None
        for y in range(self.HZ + 1, 64, 2):
            p, w, c = self.geo(y)
            l, r = int(c - w), int(c + w)
            if pl is not None:
                scr.line(pl, y - 2, l, y, 1)
                scr.line(pr, y - 2, r, y, 1)
            pl, pr = l, r
            if p > 0.05 and int(6 / (p + 0.15) + self.dist) % 2 == 0:
                big = p > 0.5
                scr.hline(int(c) - (1 if big else 0), y, 2 if big else 1, 1)

        # carros (do mais longe pro mais perto)
        crash = False
        for p, lx in sorted(self.cars):
            yb = int(self.HZ + p * (63 - self.HZ))
            _, w, c = self.geo(yb)
            ex = int(c + lx * w)
            cw = int(3 + p * 12)
            ch = int(2 + p * 7)
            scr.fill_rect(ex - cw // 2, yb - ch, cw, ch, 1)
            if cw >= 8:
                scr.fill_rect(ex - cw // 4, yb - ch + 1, cw // 2, max(1, ch // 3), 0)
            if yb >= 52 and yb - ch <= 62 and abs(ex - 64) < cw // 2 + 7:
                crash = True

        self.draw_player(64, 62)
        scr.show()
        return not crash

# ================= jogo 5: bow & arrow =================
class BowArrow:
    HS = "hs_bow.txt"
    COLOR = rgb(255, 90, 170)
    AX = 6                       # x do arqueiro
    YMIN, YMAX = 15, 54          # faixa vertical do arqueiro

    def title(self):
        scr.fill(0)
        scr.text("BOW & ARROW", 20, 2, 1)
        self.draw_archer(40, 28, True)
        self.draw_balloon(88, 22)
        self.draw_balloon(100, 30)
        scr.text("A:SHOOT B:TURN", 8, 42, 1)
        scr.text("A:PLAY B:MENU", 12, 54, 1)
        scr.show()

    def draw_archer(self, x, y, loaded):
        scr.ellipse(x, y - 9, 2, 2, 1, True)            # cabeca
        scr.vline(x, y - 6, 9, 1)                       # corpo
        scr.line(x, y + 3, x - 3, y + 8, 1)             # pernas
        scr.line(x, y + 3, x + 3, y + 8, 1)
        scr.line(x, y - 4, x + 5, y - 2, 1)             # braco
        scr.ellipse(x + 5, y - 2, 3, 7, 1, False, 0b1001)   # arco
        scr.vline(x + 5, y - 9, 15, 1)                  # corda
        if loaded:
            self.draw_arrow(x + 3, y - 2)

    def draw_arrow(self, x, y):
        scr.hline(x, y, 9, 1)
        scr.pixel(x + 7, y - 1, 1)                      # ponta
        scr.pixel(x + 7, y + 1, 1)
        scr.pixel(x, y - 1, 1)                          # penas
        scr.pixel(x, y + 1, 1)

    def draw_balloon(self, x, y):
        scr.ellipse(x, y, 3, 4, 1, True)
        scr.pixel(x - 1, y - 2, 0)                      # brilho
        scr.line(x, y + 5, x + 1, y + 8, 1)             # cordinha

    def start(self):
        self.y = 35.0
        self.dir = 1
        self.arrows = 10         # flechas na aljava
        self.flying = []         # [x, y]
        self.balloons = []       # [x, y, velocidade]
        self.pops = []           # [x, y, quadros restantes]
        self.score = 0
        self.ready = time.ticks_ms()
        self.last = time.ticks_ms()
        btnA.sync(); btnB.sync()
        show_tm(0)
        beep(1000, 80)

    def step(self):
        now = time.ticks_ms()
        if time.ticks_diff(now, self.last) < 30:
            return True
        self.last = now

        # arqueiro sobe e desce sozinho; B inverte
        if btnB.pressed():
            self.dir = -self.dir
            beep(700, 15)
        self.y += self.dir * 1.3
        if self.y <= self.YMIN or self.y >= self.YMAX:
            self.y = max(self.YMIN, min(self.YMAX, self.y))
            self.dir = -self.dir
        ay = int(self.y) - 2
        loaded = self.arrows > 0 and time.ticks_diff(now, self.ready) >= 0

        # A atira
        if btnA.pressed() and loaded and len(self.flying) < 2:
            self.flying.append([self.AX + 3, ay])
            self.arrows -= 1
            self.ready = time.ticks_add(now, 250)
            beep(1600, 25)

        # baloes sobem
        vmax = 0.5 + min(self.score, 40) * 0.025
        if len(self.balloons) < 3 + min(self.score // 8, 3) and random.random() < 0.035:
            self.balloons.append([random.randint(44, 122), 70.0,
                                  vmax * (0.6 + random.random() * 0.4)])
        kept = []
        for b in self.balloons:
            b[1] -= b[2]
            if b[1] < -10:
                # balao fugiu: perde uma flecha
                self.arrows = max(0, self.arrows - 1)
                beep(150, 60)
            else:
                kept.append(b)
        self.balloons = kept

        # flechas voam e estouram baloes
        kept = []
        for a in self.flying:
            a[0] += 4
            tip = a[0] + 7
            hit = None
            for b in self.balloons:
                if abs(tip - b[0]) <= 3 and abs(a[1] - int(b[1])) <= 4:
                    hit = b
                    break
            if hit:
                self.balloons.remove(hit)
                self.pops.append([hit[0], int(hit[1]), 4])
                self.score += 1
                self.arrows += 1          # acerto devolve a flecha
                show_tm(self.score)
                beep(1400, 40)
            elif a[0] < W:
                kept.append(a)
        self.flying = kept

        if self.arrows == 0 and not self.flying:
            return False

        # desenho
        scr.fill(0)
        for b in self.balloons:
            self.draw_balloon(b[0], int(b[1]))
        for p in self.pops:
            x, y = p[0], p[1]
            scr.line(x - 4, y - 4, x - 2, y - 2, 1)
            scr.line(x + 4, y - 4, x + 2, y - 2, 1)
            scr.line(x - 4, y + 4, x - 2, y + 2, 1)
            scr.line(x + 4, y + 4, x + 2, y + 2, 1)
            p[2] -= 1
        self.pops = [p for p in self.pops if p[2] > 0]
        for a in self.flying:
            self.draw_arrow(a[0], a[1])
        self.draw_archer(self.AX, int(self.y), loaded)
        scr.fill_rect(0, 0, 128, 9, 0)
        self.draw_arrow(0, 3)
        scr.text("x" + str(self.arrows), 11, 0, 1)
        scr.text("S:" + str(self.score), 85, 0, 1)
        scr.show()
        return True

# ================= jogo 6: bang bang =================
class BangBang:
    HS = "hs_bang.txt"
    COLOR = rgb(255, 80, 40)
    G = 0.12                     # gravidade (px por quadro^2)

    def title(self):
        scr.fill(0)
        scr.text("BANG BANG", 28, 2, 1)
        scr.hline(0, 37, 128, 1)
        self.draw_cannon(22, 37, 45, 1)
        self.draw_cannon(106, 37, 45, -1)
        for i in range(2, 19):
            t = i / 20
            scr.pixel(int(28 + t * 72), int(31 - 70 * t * (1 - t)), 1)
        scr.text("A:SET  B:BACK", 12, 42, 1)
        scr.text("A:PLAY B:MENU", 12, 54, 1)
        scr.show()

    def draw_cannon(self, x, gy, ang, face):
        scr.fill_rect(x - 4, gy - 3, 9, 3, 1)               # base
        scr.ellipse(x, gy - 3, 3, 3, 1, True, 0b0011)       # torre
        a = ang * 0.017453
        ex = int(x + face * math.cos(a) * 7)
        ey = int(gy - 4 - math.sin(a) * 7)
        scr.line(x, gy - 4, ex, ey, 1)                      # cano
        scr.line(x, gy - 5, ex, ey - 1, 1)

    def start(self):
        self.score = 0
        self.last = time.ticks_ms()
        btnA.sync(); btnB.sync()
        self.new_round()
        show_tm(0)
        beep(1000, 80)

    def new_round(self):
        p1 = random.random() * 6.28
        p2 = random.random() * 6.28
        hill = random.randint(0, 20)
        h = []
        for x in range(W):
            y = 48 + 6 * math.sin(x * 0.05 + p1) + 3 * math.sin(x * 0.13 + p2)
            d = (x - 64) / 22
            y -= hill * math.exp(-d * d)
            h.append(int(max(22, min(58, y))))
        self.px = random.randint(8, 22)        # canhao do jogador
        self.cx = random.randint(105, 119)     # canhao do computador
        for c in (self.px, self.cx):           # base plana sob os canhoes
            g = h[c]
            for x in range(c - 5, c + 6):
                if 0 <= x < W:
                    h[x] = g
        self.h = h
        self.wind = (random.random() * 2 - 1) * 0.012
        self.ang, self.adir = 45.0, 1
        self.pow, self.pdir = 0.0, 1
        self.last_pow = None
        self.cpu_ang = 45
        self.cpu_err = max(4, 18 - 2 * self.score)
        self.shot = None
        self.trail = []
        self.boom = None
        self.msg = None
        self.state = "aim"

    # ---- fisica ----
    def launch(self, cx, ang, pw, face):
        a = ang * 0.017453
        gy = self.h[cx]
        v = 1.2 + pw * 0.034
        ca, sa = math.cos(a), math.sin(a)
        return [cx + face * ca * 7, gy - 4 - sa * 7, face * ca * v, -sa * v]

    def adv(self, s):
        # meio passo: 0 = voando, 1 = bateu, 2 = saiu pela lateral
        s[0] += s[2] * 0.5
        s[1] += s[3] * 0.5
        s[3] += self.G * 0.5
        s[2] += self.wind * 0.5
        x, y = int(s[0]), s[1]
        if x < 0 or x >= W:
            return 2
        for c in (self.px, self.cx):
            if abs(x - c) <= 4 and self.h[c] - 6 <= y <= self.h[c]:
                return 1
        if y >= self.h[x]:
            return 1
        return 0

    def near(self, x, y, c):
        dx, dy = x - c, y - (self.h[c] - 3)
        return dx * dx + dy * dy <= 49

    def fire(self, cx, ang, pw, face, who):
        self.shot = self.launch(cx, ang, pw, face)
        self.trail = []
        self.who = who
        self.state = "fly"
        beep(250, 60)

    def cpu_fire(self):
        ang = random.randint(30, 65)
        def miss(pw):
            s = self.launch(self.cx, ang, pw, -1)
            r, n = 0, 0
            while r == 0 and n < 500:
                r = self.adv(s)
                n += 1
            return abs(s[0] - self.px) if r == 1 else 999
        best, err = 50, 999
        for pw in range(0, 101, 5):
            e = miss(pw)
            if e < err:
                best, err = pw, e
        for pw in range(max(0, best - 4), min(100, best + 5)):
            e = miss(pw)
            if e < err:
                best, err = pw, e
        pw = best + (random.random() * 2 - 1) * self.cpu_err
        self.cpu_err = max(1.5, self.cpu_err * 0.6)
        self.cpu_ang = ang
        self.fire(self.cx, ang, max(0, min(100, pw)), -1, "cpu")

    def next_turn(self, now):
        if self.who == "you":
            self.state = "think"
            self.timer = time.ticks_add(now, 600)
        else:
            self.state = "aim"
            btnA.sync(); btnB.sync()

    def step(self):
        now = time.ticks_ms()
        if time.ticks_diff(now, self.last) < 30:
            return True
        self.last = now
        st = self.state
        a = btnA.pressed()
        b = btnB.pressed()

        if st == "aim":                       # angulo oscilando
            self.ang += self.adir * 1.5
            if self.ang >= 85 or self.ang <= 5:
                self.ang = max(5, min(85, self.ang))
                self.adir = -self.adir
            if b:
                self.adir = -self.adir
            if a:
                self.state = "power"
                self.pow, self.pdir = 0.0, 1
                beep(900, 30)
        elif st == "power":                   # forca oscilando
            self.pow += self.pdir * 2.5
            if self.pow >= 100 or self.pow <= 0:
                self.pow = max(0, min(100, self.pow))
                self.pdir = -self.pdir
            if b:
                self.state = "aim"
                beep(500, 30)
            elif a:
                self.last_pow = self.pow
                self.fire(self.px, self.ang, self.pow, 1, "you")
        elif st == "fly":
            r = 0
            for _ in range(2):
                r = self.adv(self.shot)
                if r:
                    break
            x, y = self.shot[0], self.shot[1]
            self.trail.append((int(x), int(y)))
            if len(self.trail) > 14:
                self.trail.pop(0)
            if r == 2:
                self.shot = None
                self.next_turn(now)
            elif r == 1:
                lose = self.near(x, y, self.px)
                win = self.near(x, y, self.cx)
                for dx in range(-5, 6):       # cratera
                    xx = int(x) + dx
                    if 0 <= xx < W:
                        d = int(math.sqrt(25 - dx * dx))
                        self.h[xx] = min(63, max(self.h[xx], int(y) + d))
                self.result = "lose" if lose else ("win" if win else None)
                self.boom = [int(x), int(y), 0]
                self.shot = None
                self.state = "boom"
                beep(120, 250)
        elif st == "boom":
            self.boom[2] += 1
            if self.boom[2] > 7:
                self.boom = None
                if self.result == "lose":
                    return False
                if self.result == "win":
                    self.score += 1
                    show_tm(self.score)
                    beep(1800, 150)
                    self.msg = "HIT!"
                    self.state = "pause"
                    self.timer = time.ticks_add(now, 1200)
                else:
                    self.next_turn(now)
        elif st == "think":                   # vez do computador
            if time.ticks_diff(now, self.timer) >= 0:
                self.cpu_fire()
        elif st == "pause":
            if time.ticks_diff(now, self.timer) >= 0:
                self.new_round()
                btnA.sync(); btnB.sync()

        # ---- desenho ----
        scr.fill(0)
        h = self.h
        prev = h[0]
        for x in range(W):                    # terreno listrado
            y = h[x]
            if x % 2 == 0:
                scr.vline(x, y, 64 - y, 1)
            top = min(y, prev)
            scr.vline(x, top, max(y, prev) - top + 1, 1)
            prev = y
        self.draw_cannon(self.px, h[self.px], self.ang, 1)
        self.draw_cannon(self.cx, h[self.cx], self.cpu_ang, -1)
        blink = (now // 200) % 2
        if not (self.state == "aim" and blink):
            scr.text(str(int(self.ang)), 0, 0, 1)
        scr.rect(22, 1, 42, 6, 1)
        scr.fill_rect(23, 2, int(self.pow * 0.4), 4, 1)
        if self.last_pow is not None:
            scr.vline(23 + int(self.last_pow * 0.4), 0, 8, 1)
        n = min(3, int(abs(self.wind) / 0.004 + 0.5))
        wtxt = ("<" if self.wind < 0 else ">") * n if n else "-"
        scr.text(wtxt, W - 8 * len(wtxt), 0, 1)
        for tx, ty in self.trail:
            scr.pixel(tx, ty, 1)
        if self.shot:
            scr.fill_rect(int(self.shot[0]) - 1, int(self.shot[1]) - 1, 2, 2, 1)
        if self.boom:
            bx, by, br = self.boom
            scr.ellipse(bx, by, br, br, 1)
            if br > 2:
                scr.ellipse(bx, by, br - 2, br - 2, 1)
        if self.state == "think":
            scr.text("CPU", 52, 12, 1)
        if self.state == "pause" and self.msg:
            scr.fill_rect(44, 12, 40, 10, 0)
            scr.text(self.msg, 48, 13, 1)
        scr.show()
        return True

# ================= jogo 7: dungeon 3d =================
# Tiro em primeira pessoa com raycasting (estilo anos 90, jogo original).
# Coordenadas em ponto fixo 8.8 (256 = 1 bloco) nas funcoes viper.

@micropython.viper
def _raycast(fb: ptr8, mp: ptr8, zb: ptr32, p: ptr32):
    px = p[0]
    py = p[1]
    dx = p[2]
    dy = p[3]
    plx = p[4]
    ply = p[5]
    top = p[6]
    vh = p[7]
    mid = top + (vh >> 1)
    bot = top + vh - 1
    prev = -1
    x = 0
    while x < 128:
        cam = (x << 2) - 254
        rdx = dx + ((plx * cam) >> 8)
        rdy = dy + ((ply * cam) >> 8)
        mx = px >> 8
        my = py >> 8
        if rdx == 0:
            ddx = 1 << 20
        elif rdx > 0:
            ddx = 65536 // rdx
        else:
            ddx = 65536 // (0 - rdx)
        if rdy == 0:
            ddy = 1 << 20
        elif rdy > 0:
            ddy = 65536 // rdy
        else:
            ddy = 65536 // (0 - rdy)
        if rdx < 0:
            sx = -1
            sdx = ((px & 255) * ddx) >> 8
        else:
            sx = 1
            sdx = ((256 - (px & 255)) * ddx) >> 8
        if rdy < 0:
            sy = -1
            sdy = ((py & 255) * ddy) >> 8
        else:
            sy = 1
            sdy = ((256 - (py & 255)) * ddy) >> 8
        side = 0
        n = 0
        while n < 40:
            if sdx < sdy:
                sdx += ddx
                mx += sx
                side = 0
            else:
                sdy += ddy
                my += sy
                side = 1
            if mx < 0 or my < 0 or mx > 15 or my > 15:
                break
            if mp[(my << 4) + mx]:
                break
            n += 1
        if side == 0:
            dist = sdx - ddx
        else:
            dist = sdy - ddy
        if dist < 24:
            dist = 24
        zb[x] = dist
        lh = (vh << 8) // dist
        y0 = mid - (lh >> 1)
        y1 = mid + (lh >> 1)
        if y0 < top:
            y0 = top
        if y1 > bot:
            y1 = bot
        cell = (my << 4) + mx + (side << 8)
        edge = cell != prev
        prev = cell
        lvl = side
        if dist > 1280:
            lvl += 1
        y = y0
        while y <= y1:
            on = 1
            if not edge and y != y0 and y != y1:
                if lvl == 1:
                    on = (x ^ y) & 1
                elif lvl >= 2:
                    on = x & y & 1
            if on:
                i = ((y >> 3) << 7) + x
                fb[i] = fb[i] | (1 << (y & 7))
            y += 1
        x += 1

@micropython.viper
def _sprite(fb: ptr8, tex: ptr8, zb: ptr32, p: ptr32):
    # p = [centro x, tamanho, y do topo, profundidade, topo da vista, altura]
    cx = p[0]
    s = p[1]
    ty = p[2]
    dep = p[3]
    top = p[4]
    vb = top + p[5]
    x0 = cx - (s >> 1)
    x = x0
    while x < x0 + s:
        if 0 <= x and x < 128 and dep < zb[x]:
            u = ((x - x0) << 3) // s
            bit = 0x80 >> u
            y = ty
            while y < ty + s:
                if top <= y and y < vb:
                    v = ((y - ty) << 3) // s
                    if tex[v] & bit:
                        i = ((y >> 3) << 7) + x
                        m = 1 << (y & 7)
                        if tex[8 + v] & bit:
                            fb[i] = fb[i] | m
                        else:
                            fb[i] = fb[i] & (255 ^ m)
                y += 1
        x += 1

class Dungeon:
    HS = "hs_dungeon.txt"
    COLOR = rgb(190, 130, 255)
    TOP, VH = 9, 55              # area da vista 3D (abaixo do placar)
    MAPS = (
        "################"
        "#P.....#.......#"
        "#.##.#.#.####..#"
        "#.#..#...#.....#"
        "#.#.####.#.###.#"
        "#......#...#...#"
        "####.#.#####.#.#"
        "#....#.......#.#"
        "#.####.##.####.#"
        "#......#.......#"
        "#.##.#.#.###.#.#"
        "#..#.#...#...#.#"
        "##.#.#####.###.#"
        "#..#.......#...#"
        "#....#.#.......#"
        "################",
        "################"
        "#P.............#"
        "#..##......##..#"
        "#..#........#..#"
        "#......##......#"
        "#..............#"
        "#.##..#..#..##.#"
        "#.....#..#.....#"
        "#.....#..#.....#"
        "#.##..#..#..##.#"
        "#..............#"
        "#......##......#"
        "#..#........#..#"
        "#..##......##..#"
        "#..............#"
        "################",
    )
    # monstro original 8x8: mascara (o que pertence ao sprite) e preenchimento
    TEX = bytes((0x3C, 0x7E, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xDB,
                 0x00, 0x3C, 0x5A, 0x5A, 0x7E, 0x42, 0x7E, 0x92))

    def __init__(self):
        self.mp = bytearray(256)
        self.zb = array("i", [0] * 128)
        self.prm = array("i", [0] * 8)
        self.sp = array("i", [0] * 6)

    def title(self):
        scr.fill(0)
        scr.text("DUNGEON 3D", 24, 0, 1)
        scr.line(0, 10, 40, 20, 1)
        scr.line(127, 10, 87, 20, 1)
        scr.line(0, 34, 40, 28, 1)
        scr.line(127, 34, 87, 28, 1)
        scr.rect(40, 20, 48, 9, 1)
        self.sp[0], self.sp[1], self.sp[2] = 64, 12, 16
        self.sp[3], self.sp[4], self.sp[5] = 0, 0, 64
        for i in range(128):
            self.zb[i] = 1 << 20
        _sprite(scr.buf, self.TEX, self.zb, self.sp)
        scr.text("ARROWS: MOVE", 16, 36, 1)
        scr.text("A/B: SHOOT", 24, 45, 1)
        scr.text("A:PLAY B:MENU", 12, 55, 1)
        scr.show()

    def start(self):
        self.score = 0
        self.level = 0
        self.hp = 100
        self.load_level()
        self.last = time.ticks_ms()
        show_tm(0)
        beep(1000, 80)

    def load_level(self):
        m = self.MAPS[self.level % len(self.MAPS)]
        free = []
        for i, ch in enumerate(m):
            self.mp[i] = 1 if ch == "#" else 0
            if ch == "P":
                self.x, self.y = (i % 16) + 0.5, (i // 16) + 0.5
            elif ch == ".":
                free.append(i)
        self.dx, self.dy = 1.0, 0.0
        self.plx, self.ply = 0.0, 0.66
        self.enemies = []                 # [x, y, vida]
        n = 3 + self.level * 2
        tries = 0
        while len(self.enemies) < n and tries < 500:
            tries += 1
            i = random.choice(free)
            ex, ey = (i % 16) + 0.5, (i // 16) + 0.5
            if (ex - self.x) ** 2 + (ey - self.y) ** 2 < 25:
                continue
            self.enemies.append([ex, ey, 2])
        self.cool = time.ticks_ms()
        self.bite = time.ticks_ms()
        self.flash = 0
        self.hurt = 0
        self.msg_until = time.ticks_add(time.ticks_ms(), 1200)

    def wall(self, x, y):
        if x < 0 or y < 0 or x >= 16 or y >= 16:
            return True
        return self.mp[int(y) * 16 + int(x)] != 0

    def move(self, obj_x, obj_y, mx, my, r=0.22):
        # anda com colisao, deslizando nas paredes
        nx = obj_x + mx
        if not self.wall(nx + (r if mx > 0 else -r), obj_y):
            obj_x = nx
        ny = obj_y + my
        if not self.wall(obj_x, ny + (r if my > 0 else -r)):
            obj_y = ny
        return obj_x, obj_y

    def step(self):
        now = time.ticks_ms()
        dt = time.ticks_diff(now, self.last)
        if dt < 30:
            return True
        self.last = now
        dt = min(dt, 120) / 1000

        # controles: cima/baixo andam, esquerda/direita giram, A ou B atiram
        walk = 0
        if btnU.held():
            walk += 2.2
        if btnD.held():
            walk -= 1.5                   # de re um pouco mais devagar
        if walk:
            self.x, self.y = self.move(self.x, self.y,
                                       self.dx * walk * dt, self.dy * walk * dt)
        turn = 0
        if btnL.held():
            turn -= 1
        if btnR.held():
            turn += 1
        if turn:
            rot = turn * 2.4 * dt
            c, s_ = math.cos(rot), math.sin(rot)
            self.dx, self.dy = self.dx * c - self.dy * s_, self.dx * s_ + self.dy * c
            self.plx, self.ply = self.plx * c - self.ply * s_, self.plx * s_ + self.ply * c

        # monstros andam ate o jogador e mordem
        spd = (0.9 + self.level * 0.15) * dt
        for e in self.enemies:
            ddx, ddy = self.x - e[0], self.y - e[1]
            d = math.sqrt(ddx * ddx + ddy * ddy)
            if 0.6 < d < 9:
                e[0], e[1] = self.move(e[0], e[1], ddx / d * spd, ddy / d * spd, 0.3)
            elif d <= 0.6 and time.ticks_diff(now, self.bite) >= 0:
                self.bite = time.ticks_add(now, 700)
                self.hp -= 10
                self.hurt = 3
                beep(120, 120)
                if self.hp <= 0:
                    return False

        # ---- desenho 3D ----
        scr.fill(0)
        p = self.prm
        p[0], p[1] = int(self.x * 256), int(self.y * 256)
        p[2], p[3] = int(self.dx * 256), int(self.dy * 256)
        p[4], p[5] = int(self.plx * 256), int(self.ply * 256)
        p[6], p[7] = self.TOP, self.VH
        _raycast(scr.buf, self.mp, self.zb, p)

        # monstros (do mais longe para o mais perto)
        inv = 1 / (self.plx * self.dy - self.dx * self.ply)
        vis = []
        for e in self.enemies:
            rx, ry = e[0] - self.x, e[1] - self.y
            tx = inv * (self.dy * rx - self.dx * ry)
            ty = inv * (-self.ply * rx + self.plx * ry)
            if ty > 0.2:
                vis.append((ty, tx, e))
        vis.sort(key=lambda v: -v[0])
        mid = self.TOP + self.VH // 2
        target = None
        sp = self.sp
        for ty, tx, e in vis:
            sx = int(64 * (1 + tx / ty))
            lh = int(self.VH / ty)
            size = max(2, int(lh * 0.7))
            sp[0], sp[1] = sx, size
            sp[2] = mid + lh // 2 - size
            sp[3] = int(ty * 256)
            sp[4], sp[5] = self.TOP, self.VH
            _sprite(scr.buf, self.TEX, self.zb, sp)
            if abs(sx - 64) <= size // 2 and sp[3] < self.zb[64]:
                target = e                # o mais perto na mira fica por ultimo

        # tiro: A ou B (segurar = disparos seguidos); acerta o monstro na mira
        if (btnA.held() or btnB.held()) and time.ticks_diff(now, self.cool) >= 0:
            self.cool = time.ticks_add(now, 300)
            self.flash = 2
            beep(900, 30)
            if target:
                target[2] -= 1
        if target and target[2] <= 0:
            self.enemies.remove(target)
            self.score += 1
            show_tm(self.score)
            beep(1500, 60)

        # arma, mira e efeitos
        scr.hline(62, mid, 5, 1)
        scr.vline(64, mid - 2, 5, 1)
        if self.flash:
            self.flash -= 1
            for ex_, ey_ in ((-4, -3), (4, -3), (0, -5), (-3, 1), (3, 1)):
                scr.line(64, 50, 64 + ex_, 50 + ey_, 1)
        scr.fill_rect(58, 53, 12, 11, 0)
        scr.rect(58, 53, 12, 11, 1)
        scr.fill_rect(62, 50, 4, 4, 1)
        scr.fill_rect(61, 56, 6, 2, 1)
        if self.hurt:
            self.hurt -= 1
            scr.rect(0, self.TOP, 128, self.VH, 1)
            scr.rect(1, self.TOP + 1, 126, self.VH - 2, 1)

        # placar
        scr.fill_rect(0, 0, 128, self.TOP, 0)
        scr.text("HP" + str(max(0, self.hp)), 0, 0, 1)
        scr.text("L" + str(self.level + 1), 56, 0, 1)
        scr.text("S:" + str(self.score), 88, 0, 1)
        if time.ticks_diff(self.msg_until, now) > 0:
            scr.fill_rect(24, 26, 80, 11, 0)
            scr.text("LEVEL " + str(self.level + 1), 36, 28, 1)
        scr.show()

        # fase limpa
        if not self.enemies:
            self.level += 1
            self.hp = min(100, self.hp + 30)
            beep(1800, 200)
            self.load_level()
        return True

# ================= telas comuns =================
def game_over(game):
    beep(300, 200)
    high = load_int(game.HS)
    if game.score > high:
        high = game.score
        save_int(game.HS, high)
    scr.fill(0)
    scr.text("GAME OVER", 28, 6, 1)
    scr.text("SCORE: " + str(game.score), 20, 24, 1)
    scr.text("BEST: " + str(high), 20, 36, 1)
    scr.text("A:RETRY B:MENU", 8, 54, 1)
    scr.show()

def choose_game():
    names = ("DINO", "SPACE INVADERS", "SNAKE", "ENDURO", "BOW & ARROW",
             "BANG BANG", "DUNGEON 3D")
    sel = load_int("game.txt", 0)
    if not 0 <= sel < len(names):
        sel = 0
    redraw = True
    wait_release()
    while True:
        if redraw:
            scr.fill(0)
            scr.text("SELECT GAME", 0, 0, 1)
            cnt = "{}/{}".format(sel + 1, len(names))
            scr.text(cnt, W - 8 * len(cnt), 0, 1)
            scr.hline(0, 9, 128, 1)
            top = max(0, sel - 4)              # mostra 5 por vez
            for i in range(top, min(len(names), top + 5)):
                n = names[i]
                y = 12 + (i - top) * 9
                if i == sel:
                    scr.fill_rect(0, y - 1, 128, 9, 1)
                    scr.text(n, 8, y, 0)
                else:
                    scr.text(n, 8, y, 1)
            scr.text("A:OK  MENU:SAIR", 4, 56, 1)
            scr.show()
            redraw = False
        if btnB.pressed() or btnD.repeat():
            sel = (sel + 1) % len(names)
            redraw = True
            beep(900, 30)
        if btnU.repeat():
            sel = (sel - 1) % len(names)
            redraw = True
            beep(900, 30)
        if btnA.pressed():
            save_int("game.txt", sel)
            beep(1200, 60)
            return sel
        if btnM.pressed() and confirm_exit():
            return None
        update_beep()
        time.sleep_ms(5)

def play(game):
    scr.set_color(game.COLOR)
    game.title()
    if wait_buttons() == "B":
        return
    while True:
        game.start()
        while game.step():
            if btnM.pressed() and confirm_exit():
                raise Exit
            update_beep()
            time.sleep_ms(1)
        game_over(game)
        if wait_buttons() == "B":
            return

GAMES = (Dino, Invaders, Snake, Enduro, BowArrow, BangBang, Dungeon)

def run():
    # chamado pela area de trabalho
    scr.activate()
    scr.set_color(rgb(255, 255, 255), rgb(90, 90, 255))
    while True:
        choice = choose_game()
        if choice is None:
            break
        try:
            play(GAMES[choice]())
        except Exit:
            break
        scr.set_color(rgb(255, 255, 255), rgb(90, 90, 255))
    wait_release()
