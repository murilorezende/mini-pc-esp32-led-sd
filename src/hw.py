# hw.py - hardware comum do mini PC ESP32
# Display ST7789 2.0" (SPI), 7 botoes, buzzer, arquivos de configuracao.
from machine import Pin, SPI, PWM
import framebuf, micropython, time

# ---- pinos ----
LCD_SCK, LCD_MOSI = 22, 21          # SCL e SDA do display (SPI)
LCD_CS, LCD_DC, LCD_RST = 33, 32, 4
BTN_A, BTN_B = 25, 26               # OK / voltar
BTN_UP, BTN_DOWN = 13, 14
BTN_LEFT, BTN_RIGHT = 16, 17
BTN_MENU = 23
BUZZER = 27
DHT_PIN = 18                        # sensor de temperatura/umidade (DAT)
SD_CS, SD_SCK, SD_MOSI, SD_MISO = 5, 19, 15, 35   # leitor de cartao (SPI proprio)
SD_FREQ = 10_000_000                # baixe para 4_000_000 se o cartao falhar
LED_PIN = 2                         # painel WS2812B 8x8 (IN)

# ---- ajustes do display ----
LCD_ROT180 = False       # True = gira a imagem 180 graus
LCD_INVERT = True        # paineis IPS normalmente precisam de inversao
LCD_BGR = False          # True se vermelho e azul sairem trocados
LCD_BAUD = 20_000_000    # maximo ~26 MHz nos pinos 21/22

PW, PH = 320, 240        # tela fisica (paisagem)

def rgb(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)

# ================= conversao mono -> cor (viper) =================
# As telas sao framebuffers monocromaticos. No show(), so as colunas que
# mudaram em cada faixa de 8 linhas sao ampliadas, coloridas e enviadas.

@micropython.viper
def _diff(cur: ptr8, prev: ptr8, base: int, w: int) -> int:
    # devolve (primeira << 8) | ultima coluna alterada, ou -1
    lo = -1
    hi = -1
    x = 0
    while x < w:
        c = cur[base + x]
        if c != prev[base + x]:
            prev[base + x] = c
            if lo < 0:
                lo = x
            hi = x
        x += 1
    if lo < 0:
        return -1
    return (lo << 8) | hi

@micropython.viper
def _expand25(src: ptr8, dst: ptr8, pal: ptr8, a: int) -> int:
    # escala 2,5: colunas/linhas pares viram 3 px e impares 2 px
    # a = (base << 16) | (x0 << 8) | x1 ; pal = [fg_hi, fg_lo, bg_hi, bg_lo]
    base = a >> 16
    x0 = (a >> 8) & 0xFF
    x1 = a & 0xFF
    n = 0
    x = x0
    while x < x1:
        if (x & 1) == 0:
            n += 6
        else:
            n += 4
        x += 1
    i = 0
    bit = 0
    while bit < 8:
        row = i
        x = x0
        while x < x1:
            if (src[base + x] >> bit) & 1:
                h = pal[0]
                l = pal[1]
            else:
                h = pal[2]
                l = pal[3]
            dst[i] = h
            dst[i + 1] = l
            dst[i + 2] = h
            dst[i + 3] = l
            i += 4
            if (x & 1) == 0:
                dst[i] = h
                dst[i + 1] = l
                i += 2
            x += 1
        reps = 1
        if (bit & 1) == 0:
            reps = 2
        k = 0
        while k < reps:
            j = 0
            while j < n:
                dst[i + j] = dst[row + j]
                j += 1
            i += n
            k += 1
        bit += 1
    return i

@micropython.viper
def _expand2(src: ptr8, dst: ptr8, pal: ptr8, a: int) -> int:
    # escala 2: cada pixel vira 2x2
    base = a >> 16
    x0 = (a >> 8) & 0xFF
    x1 = a & 0xFF
    n = (x1 - x0) << 2
    i = 0
    bit = 0
    while bit < 8:
        x = x0
        while x < x1:
            if (src[base + x] >> bit) & 1:
                h = pal[0]
                l = pal[1]
            else:
                h = pal[2]
                l = pal[3]
            dst[i] = h
            dst[i + 1] = l
            dst[i + 2] = h
            dst[i + 3] = l
            j = i + n
            dst[j] = h
            dst[j + 1] = l
            dst[j + 2] = h
            dst[j + 3] = l
            i += 4
            x += 1
        i += n
        bit += 1
    return i

def _sx(x):
    # posicao fisica da coluna (ou linha) logica x na escala 2,5
    return x * 2 + (x + 1) // 2

# ================= painel ST7789 =================
class Panel:
    def __init__(self):
        self.spi = SPI(2, baudrate=LCD_BAUD, polarity=0, phase=0,
                       sck=Pin(LCD_SCK), mosi=Pin(LCD_MOSI), miso=Pin(34))
        self.cs = Pin(LCD_CS, Pin.OUT, value=1)
        self.dc = Pin(LCD_DC, Pin.OUT, value=1)
        self.rst = Pin(LCD_RST, Pin.OUT, value=1)
        self.lbuf = bytearray(PW * 2 * 20)        # uma faixa ampliada
        self.lmv = memoryview(self.lbuf)
        self.rst(0); time.sleep_ms(20)
        self.rst(1); time.sleep_ms(150)
        self.cmd(0x01); time.sleep_ms(150)          # reset por software
        self.cmd(0x11); time.sleep_ms(120)          # sai do sleep
        self.cmd(0x3A, b"\x55")                     # cor de 16 bits
        mad = 0xA0 if LCD_ROT180 else 0x60          # paisagem
        if LCD_BGR:
            mad |= 0x08
        self.cmd(0x36, bytes((mad,)))
        self.cmd(0x21 if LCD_INVERT else 0x20)
        self.cmd(0x13)
        self.solid(0, 0, PW, PH, 0)
        self.cmd(0x29)                              # liga o display

    def cmd(self, c, data=None):
        self.cs(0)
        self.dc(0)
        self.spi.write(bytes((c,)))
        if data:
            self.dc(1)
            self.spi.write(data)
        self.cs(1)

    def begin(self, x, y, w, h):
        x1, y1 = x + w - 1, y + h - 1
        self.cmd(0x2A, bytes((x >> 8, x & 255, x1 >> 8, x1 & 255)))
        self.cmd(0x2B, bytes((y >> 8, y & 255, y1 >> 8, y1 & 255)))
        self.cs(0)
        self.dc(0)
        self.spi.write(b"\x2c")
        self.dc(1)

    def solid(self, x, y, w, h, color):
        lb = self.lbuf
        lb[0], lb[1] = color >> 8, color & 255
        n = 2
        while n < len(lb):
            m = min(n, len(lb) - n)
            lb[n:n + m] = lb[0:m]
            n += m
        total = w * h * 2
        self.begin(x, y, w, h)
        while total > 0:
            k = min(total, len(lb))
            self.spi.write(self.lmv[:k])
            total -= k
        self.cs(1)

panel = Panel()

# ================= telas logicas =================
class Screen(framebuf.FrameBuffer):
    # scale 25 = 2,5x (jogos, 128x64 -> 320x160)
    # scale 2  = 2x   (PC, 160x120 -> 320x240, tela cheia)
    def __init__(self, w, h, scale):
        self.w, self.h, self.scale = w, h, scale
        self.pages = h // 8
        self.buf = bytearray(self.pages * w)
        self.prev = bytearray(self.pages * w)
        super().__init__(self.buf, w, h, framebuf.MONO_VLSB)
        sw = _sx(w) if scale == 25 else w * 2
        sh = _sx(h) if scale == 25 else h * 2
        self.ox, self.oy, self.sh = (PW - sw) // 2, (PH - sh) // 2, sh
        self.band = 20 if scale == 25 else 16
        self.pal = bytearray(4)
        self.fg, self.bg, self.border = 0xFFFF, 0, None
        self.pal[0] = self.pal[1] = 0xFF
        self.full = True

    def activate(self):
        # chamada ao trocar de tela: limpa o painel e redesenha tudo
        panel.solid(0, 0, PW, PH, self.bg if self.scale == 2 else 0)
        self.border = None
        self.full = True

    def set_color(self, fg, border=None, bg=None):
        if border is None:
            border = fg
        if fg != self.fg:
            self.fg = fg
            self.pal[0], self.pal[1] = fg >> 8, fg & 255
            self.full = True
        if bg is not None and bg != self.bg:
            self.bg = bg
            self.pal[2], self.pal[3] = bg >> 8, bg & 255
            self.full = True
        if self.scale == 25 and border != self.border:
            self.border = border
            panel.solid(0, self.oy - 6, PW, 3, border)
            panel.solid(0, self.oy + self.sh + 3, PW, 3, border)

    def show(self):
        full = self.full
        if full:
            self.prev[:] = self.buf
            self.full = False
        w = self.w
        s25 = self.scale == 25
        expand = _expand25 if s25 else _expand2
        for p in range(self.pages):
            base = p * w
            if full:
                lo, hi = 0, w - 1
            else:
                r = _diff(self.buf, self.prev, base, w)
                if r < 0:
                    continue
                lo, hi = r >> 8, r & 0xFF
            n = expand(self.buf, panel.lbuf, self.pal, (base << 16) | (lo << 8) | (hi + 1))
            if s25:
                x0 = _sx(lo)
                wd = _sx(hi + 1) - x0
            else:
                x0 = lo * 2
                wd = (hi - lo + 1) * 2
            panel.begin(self.ox + x0, self.oy + p * self.band, wd, self.band)
            panel.spi.write(panel.lmv[:n])
            panel.cs(1)

    def textbig(self, s, x, y, k=2, c=1):
        # texto ampliado k vezes (8k x 8k por letra)
        t = _tmp
        for ch in s:
            t.fill(0)
            t.text(ch, 0, 0, 1)
            for yy in range(8):
                for xx in range(8):
                    if t.pixel(xx, yy):
                        self.fill_rect(x + xx * k, y + yy * k, k, k, c)
            x += 8 * k

    def text2x(self, s, x, y, c=1):
        self.textbig(s, x, y, 2, c)

_tmp = framebuf.FrameBuffer(bytearray(8), 8, 8, framebuf.MONO_VLSB)

scr = Screen(128, 64, 25)      # tela dos jogos
pcs = Screen(160, 120, 2)      # tela do PC (20 colunas x 15 linhas de texto)

# ================= botoes =================
class Button:
    def __init__(self, pin):
        self.p = Pin(pin, Pin.IN, Pin.PULL_UP)
        self.last = 1
        self.t = 0
        self.rt = 0
        self.down_at = None
        self.hold_fired = False

    def pressed(self):
        # borda de apertar (com debounce)
        cur = self.p.value()
        hit = False
        if cur == 0 and self.last == 1:
            if time.ticks_diff(time.ticks_ms(), self.t) > 150:
                self.t = time.ticks_ms()
                hit = True
        self.last = cur
        return hit

    def repeat(self, first=380, every=110):
        # como pressed(), mas repete enquanto segurado (para setas)
        now = time.ticks_ms()
        cur = self.p.value()
        hit = False
        if cur == 0:
            if self.last == 1:
                if time.ticks_diff(now, self.t) > 120:
                    self.t = now
                    self.rt = time.ticks_add(now, first)
                    hit = True
            elif time.ticks_diff(now, self.rt) >= 0:
                self.rt = time.ticks_add(now, every)
                hit = True
        self.last = cur
        return hit

    def tap_hold(self, hold_ms=800):
        # devolve "tap" ao soltar rapido, "hold" uma vez ao segurar hold_ms
        now = time.ticks_ms()
        cur = self.p.value()
        ev = None
        if cur == 0:
            if self.down_at is None:
                self.down_at = now
                self.hold_fired = False
            elif not self.hold_fired and time.ticks_diff(now, self.down_at) >= hold_ms:
                self.hold_fired = True
                ev = "hold"
        else:
            if self.down_at is not None and not self.hold_fired:
                if time.ticks_diff(now, self.down_at) > 20:
                    ev = "tap"
            self.down_at = None
        self.last = cur
        return ev

    def held(self):
        return self.p.value() == 0

    def sync(self):
        self.last = self.p.value()
        self.down_at = None
        self.hold_fired = False

btnA = Button(BTN_A)
btnB = Button(BTN_B)
btnU = Button(BTN_UP)
btnD = Button(BTN_DOWN)
btnL = Button(BTN_LEFT)
btnR = Button(BTN_RIGHT)
btnM = Button(BTN_MENU)
BUTTONS = (btnU, btnD, btnL, btnR, btnA, btnB, btnM)

def sync_all():
    for b in BUTTONS:
        b.sync()

def wait_release(ms=3000):
    # espera soltar todos os botoes (evita "clique fantasma" ao trocar de tela)
    t = time.ticks_add(time.ticks_ms(), ms)
    while any(b.held() for b in BUTTONS) and time.ticks_diff(t, time.ticks_ms()) > 0:
        update_beep()
        time.sleep_ms(10)
    sync_all()

# ================= som =================
buzzer = PWM(Pin(BUZZER))
buzzer.duty_u16(0)
beep_end = None

def beep(freq, dur):
    global beep_end
    buzzer.freq(freq)
    buzzer.duty_u16(32768)
    beep_end = time.ticks_add(time.ticks_ms(), dur)

def update_beep():
    global beep_end
    if beep_end is not None and time.ticks_diff(time.ticks_ms(), beep_end) >= 0:
        buzzer.duty_u16(0)
        beep_end = None

def beeping():
    return beep_end is not None

def pause(ms):
    t = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(t, time.ticks_ms()) > 0:
        update_beep()
        time.sleep_ms(5)

# ================= arquivos =================
def load_int(name, default=0):
    try:
        with open(name) as f:
            return int(f.read())
    except:
        return default

def save_int(name, v):
    with open(name, "w") as f:
        f.write(str(v))

# ================= sensor de clima (DHT11 / DHT22) =================
# O tipo e detectado sozinho pelos bytes lidos: no DHT11 o primeiro byte e
# a umidade inteira (20..95); no DHT22 e a parte alta de umidade*10 (0..3).
_dht = None
_clima = None
_clima_t = None

def climate(max_age=2000):
    # devolve (temperatura C, umidade %, "DHT11"/"DHT22") ou None
    global _dht, _clima, _clima_t
    now = time.ticks_ms()
    if _clima_t is not None and time.ticks_diff(now, _clima_t) < max_age:
        return _clima
    _clima_t = now
    try:
        if _dht is None:
            import dht
            _dht = dht.DHT22(Pin(DHT_PIN))
        _dht.measure()                  # le os 5 bytes e confere o checksum
        b = _dht.buf
        if b[0] > 3:
            h = b[0] + b[1] / 10
            t = (b[2] & 0x7F) + b[3] / 10
            if b[3] & 0x80:
                t = -t
            kind = "DHT11"
        else:
            h = ((b[0] << 8) | b[1]) / 10
            t = (((b[2] & 0x7F) << 8) | b[3]) / 10
            if b[2] & 0x80:
                t = -t
            kind = "DHT22"
        _clima = (t, h, kind)
    except Exception:
        _clima = None
    return _clima

# ================= janela de confirmacao (tela do PC) =================
def ask(s, question):
    # pergunta SIM/NAO: esquerda/direita escolhem, A confirma, B ou MENU
    # cancelam. Comeca no NAO. Devolve True para SIM.
    saved = bytes(s.buf)
    sel = 1
    wait_release()
    beep(600, 40)
    redraw = True
    while True:
        if redraw:
            s.fill_rect(8, 38, 144, 44, 0)
            s.rect(8, 38, 144, 44, 1)
            s.rect(10, 40, 140, 40, 1)
            q = question[:17]
            s.text(q, 80 - 4 * len(q), 47, 1)
            for i, lab in enumerate(("SIM", "NAO")):
                x = 40 + i * 56
                if i == sel:
                    s.fill_rect(x - 4, 62, 32, 11, 1)
                    s.text(lab, x, 64, 0)
                else:
                    s.rect(x - 4, 62, 32, 11, 1)
                    s.text(lab, x, 64, 1)
            s.show()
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
    s.buf[:] = saved
    s.show()
    wait_release()
    return sel == 0

# ================= cartao de memoria (montado em /sd) =================
# Usa o slot 3 do machine.SDCard (barramento HSPI), separado do SPI do
# display (VSPI). Os pinos sao passados explicitamente porque os padroes
# do slot 3 (13 e 2) estao ocupados.
_sd = None
sd_error = ""

def sd_mount():
    # monta o cartao em /sd se ainda nao estiver; devolve True se ok
    global _sd, sd_error
    import os
    try:
        os.statvfs("/sd")
        return True
    except OSError:
        pass
    try:
        os.umount("/sd")
    except Exception:
        pass
    try:
        if _sd is None:
            import machine
            _sd = machine.SDCard(slot=3, sck=Pin(SD_SCK), mosi=Pin(SD_MOSI),
                                 miso=Pin(SD_MISO), cs=Pin(SD_CS), freq=SD_FREQ)
        os.mount(_sd, "/sd")
        sd_error = ""
        return True
    except Exception as e:
        sd_error = "{}: {}".format(type(e).__name__, e)
        return False

def sd_free():
    # (livre, total) em bytes, ou None sem cartao
    import os
    if not sd_mount():
        return None
    st = os.statvfs("/sd")
    return st[0] * st[4], st[0] * st[2]

def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("{:.0f} {}" if unit == "B" or n >= 100 else "{:.1f} {}").format(n, unit)
        n /= 1024
