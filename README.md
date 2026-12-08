# Mini PC ESP32 com LED e cartão SD

Um "computador de bolso" feito em MicroPython para ESP32. Tem tela TFT colorida de 2,0", 7 botões, buzzer, sensor de temperatura e umidade, **leitor de cartão microSD** e **painel de LED RGB 8x8**.

Na área de trabalho há 10 aplicativos, em duas páginas:

| Ícone | O que faz |
|---|---|
| **PYTHON** | Terminal Python com teclado na tela |
| **CALC** | Calculadora (com potência, raiz, pi e `ans`) |
| **JOGOS** | 7 jogos: Dino, Space Invaders, Snake, Enduro, Bow & Arrow, Bang Bang e Dungeon 3D |
| **INFO** | Informações do sistema (inclusive o espaço livre no cartão) e teste dos botões |
| **CLIMA** | Temperatura e umidade, com gráfico dos últimos 5 minutos |
| **NOTAS** | Bloco de notas (as notas ficam salvas na placa) |
| **PIANO** | Piano no buzzer, com gravação e reprodução |
| **TIMER** | Cronômetro com voltas e contagem regressiva com alarme |
| **PASTAS** | Gerenciador de arquivos da memória interna e do cartão SD: abrir pastas, ler arquivos de texto, copiar entre memória e cartão, apagar |
| **EMOJI** | 24 emojis coloridos no painel de LED 8x8, com brilho, rotação e modo ziguezague |

Funciona em um ESP32 comum, sem PSRAM. Este projeto é a evolução do [mini-pc-esp32](https://github.com/murilorezende/mini-pc-esp32), que por sua vez veio do [mini-game-console-esp32](https://github.com/murilorezende/mini-game-console-esp32).

---

## Componentes

| Qtd | Componente | Observação |
|---|---|---|
| 1 | ESP32 DevKit (ESP32-WROOM-32, 4 MB de flash) | Qualquer placa ESP32 "genérica" serve |
| 1 | Display TFT 2,0" ST7789 240x320, SPI, 7 pinos | Testado com o modelo `2.0TFTSPI GMT020-02-7P VER:1.3` |
| 7 | Push buttons 6x6 mm (4 pinos) | Cima, baixo, esquerda, direita, A, B e MENU |
| 1 | Buzzer **passivo** | Um buzzer ativo toca sempre a mesma nota |
| 1 | Sensor DHT11 ou DHT22 | Opcional. O tipo é detectado sozinho |
| 1 | Módulo leitor de cartão microSD (SPI) | Opcional. Cartão formatado em FAT32 |
| 1 | Painel de LED WS2812B 8x8 (64 LEDs) | Opcional. Só o app EMOJI usa |
| — | Protoboard e jumpers | |

Os botões usam o pull-up interno do ESP32, então não precisam de resistores. O sensor DHT em módulo (plaquinha com 3 pinos) já tem o resistor de pull-up. Se usar o sensor solto (4 pinos), ponha um resistor de 10 kΩ entre DAT e 3V3.

---

## Pinagem

### Resumo

| GPIO | Ligado em | Função |
|---|---|---|
| **2**  | LED `DIN` (IN) | Dados do painel WS2812B |
| **4**  | TFT `RST` | Reset do display |
| **5**  | SD `CS` | Chip select do cartão |
| **13** | Botão CIMA | Entrada com pull-up interno |
| **14** | Botão BAIXO | Entrada com pull-up interno |
| **15** | SD `MOSI` | Dados para o cartão |
| **16** | Botão ESQUERDA | Entrada com pull-up interno |
| **17** | Botão DIREITA | Entrada com pull-up interno |
| **18** | DHT `DAT` | Sensor de temperatura e umidade |
| **19** | SD `SCK` | Clock do cartão |
| **21** | TFT `SDA` | MOSI do SPI do display (dados) |
| **22** | TFT `SCL` | SCK do SPI do display (clock) |
| **23** | Botão MENU | Entrada com pull-up interno |
| **25** | Botão A | Entrada com pull-up interno |
| **26** | Botão B | Entrada com pull-up interno |
| **27** | Buzzer `+` | Som por PWM |
| **32** | TFT `DC` | Dado/comando |
| **33** | TFT `CS` | Chip select do display |
| 34 | (nada) | MISO do SPI do display, não usado; não ligue nada nele |
| **35** | SD `MISO` | Dados vindos do cartão (o 35 é só entrada, o que basta aqui) |
| 3V3 | VCC do TFT e do DHT | Alimentação |
| 5V (VIN) | VCC do painel de LED (e do leitor SD, se ele for de 5 V) | Alimentação |
| GND | GND de todos os módulos | Terra comum |

O display e o cartão usam barramentos SPI separados: o display fica no SPI 2 e o cartão no slot 3 do `machine.SDCard`, com os pinos acima.

### Display TFT ST7789 (SPI)

| Pino do TFT | ESP32 |
|---|---|
| GND | GND |
| VCC | 3V3 |
| SCL | GPIO 22 |
| SDA | GPIO 21 |
| RST | GPIO 4 |
| DC  | GPIO 32 |
| CS  | GPIO 33 |

Apesar dos nomes SCL e SDA na plaquinha, a comunicação é **SPI**, não I2C.

### Botões

| Botão | Um pino | Pino na diagonal |
|---|---|---|
| CIMA | GPIO 13 | GND |
| BAIXO | GPIO 14 | GND |
| ESQUERDA | GPIO 16 | GND |
| DIREITA | GPIO 17 | GND |
| A (OK) | GPIO 25 | GND |
| B (voltar) | GPIO 26 | GND |
| MENU | GPIO 23 | GND |

Os 4 pinos do botão são ligados internamente em pares. Use sempre dois pinos **em diagonal**. No protoboard, encaixe o botão atravessando o canal do meio.

### Buzzer

| Buzzer | ESP32 |
|---|---|
| `+` | GPIO 27 |
| `-` | GND |

### Sensor DHT11 / DHT22

| Pino do sensor | ESP32 |
|---|---|
| VCC (`+`) | 3V3 |
| DAT (`OUT`) | GPIO 18 |
| GND (`-`) | GND |

### Leitor de cartão microSD

| Pino do módulo | ESP32 |
|---|---|
| VCC | 5V (VIN) nos módulos com regulador; 3V3 nos módulos de 3,3 V |
| GND | GND |
| CS   | GPIO 5 |
| SCK  | GPIO 19 |
| MOSI | GPIO 15 |
| MISO | GPIO 35 |

Use um cartão formatado em **FAT32**. Ele aparece em `/sd`. Se a leitura falhar, baixe `SD_FREQ` no [hw.py](src/hw.py) para `4_000_000`.

### Painel de LED WS2812B 8x8

| Pino do painel | ESP32 |
|---|---|
| VCC (5V) | 5V (VIN) |
| GND | GND |
| DIN (IN) | GPIO 2 |

O app limita o brilho a 35% para que o painel possa ser alimentado pelo USB do ESP32. Com 64 LEDs brancos no máximo, o painel pode puxar mais de 3 A; para brilho maior, use uma fonte 5 V externa (com o GND ligado ao GND do ESP32).

### Diagrama

```
                    ┌──────────────────────┐
   LED DIN ─────────┤ GPIO 2               │
   TFT RST ─────────┤ GPIO 4               │
   SD CS ───────────┤ GPIO 5               │
   Botão CIMA ──────┤ GPIO 13              │
   Botão BAIXO ─────┤ GPIO 14              │
   SD MOSI ─────────┤ GPIO 15              │
   Botão ESQ ───────┤ GPIO 16              │
   Botão DIR ───────┤ GPIO 17              │
   DHT DAT ─────────┤ GPIO 18     ESP32    │
   SD SCK ──────────┤ GPIO 19              │
   TFT SDA ─────────┤ GPIO 21          3V3 ├──── VCC do TFT e do DHT
   TFT SCL ─────────┤ GPIO 22       5V/VIN ├──── VCC do painel de LED
   Botão MENU ──────┤ GPIO 23              │      (e do leitor SD de 5 V)
   Botão A ─────────┤ GPIO 25          GND ├──── GND de tudo (TFT, DHT, SD,
   Botão B ─────────┤ GPIO 26              │      LED, botões, buzzer -)
   Buzzer + ────────┤ GPIO 27              │
   TFT DC ──────────┤ GPIO 32              │
   TFT CS ──────────┤ GPIO 33              │
   SD MISO ─────────┤ GPIO 35              │
                    └──────────────────────┘
```

Todos os GND precisam estar ligados ao GND do ESP32.

Os GPIO 2, 5 e 15 também definem o modo de partida do ESP32. Com o leitor SD e o painel ligados normalmente isso não atrapalha, mas se a placa não entrar no modo de gravação, desconecte o painel de LED e o leitor SD enquanto grava.

### Placar de 7 segmentos (opcional)

O placar TM1637 do mini console não é mais usado: o GPIO 18 é do sensor de clima e o 19 é do cartão SD. O código dele continua no [jogos.py](src/jogos.py). Para voltar a usá-lo, ligue o TM1637 em outros dois pinos livres, ajuste `TM_CLK` e `TM_DIO` e troque `PLACAR` para `True`.

---

## Estrutura do projeto

```
src/
  main.py       carregador: só importa o pc e chama pc.main()
  hw.py         display, botões, buzzer, arquivos, sensor, cartão SD e janela SIM/NÃO
  pc.py         área de trabalho
  kbd.py        teclado na tela (usado pelo terminal e pelas notas)
  app_term.py   terminal Python
  app_calc.py   calculadora
  app_sys.py    sistema e teste dos botões
  app_clima.py  temperatura e umidade
  app_notas.py  bloco de notas
  app_piano.py  piano
  app_timer.py  cronômetro e timer
  app_pastas.py gerenciador de arquivos (memória e cartão SD)
  app_emoji.py  emojis no painel de LED 8x8
  jogos.py      os 7 jogos
build.sh        compila para .mpy e envia para a placa
```

Na placa, só o `main.py` fica como texto. Os outros módulos são gravados **pré-compilados** (`.mpy`), o que economiza RAM e deixa a importação mais rápida. Cada aplicativo é carregado só quando é aberto e descarregado ao sair.

---

## Instalação

### Jeito rápido: imagem pronta

Na página de [Releases](https://github.com/murilorezende/mini-pc-esp32-led-sd/releases) há um `.bin` com a flash inteira (4 MB): MicroPython v1.29.0 e o Mini PC já instalado. Basta gravá-lo no **endereço 0**:

```bash
pip install esptool
esptool.py --chip esp32 --port PORTA erase_flash
esptool.py --chip esp32 --port PORTA --baud 460800 write_flash 0 mini-pc-esp32-led-sd-v1.0.0.bin
```

Pelo navegador: abra o ESPTool da Spacehuhn (<https://esptool.spacehuhn.com/>) no Chrome ou no Edge, clique em **Connect**, depois em **Erase**, selecione o `.bin` com offset **`0x0`** e clique em **Program**.

A imagem é para ESP32 com 4 MB de flash. Para placas diferentes, ou para instalar a partir do código, siga os passos abaixo.

### 1. Instale as ferramentas no computador

```bash
pip install esptool mpremote mpy-cross
```

O `mpy-cross` precisa ser da **mesma versão do MicroPython** gravado na placa. Para a v1.29: `pip install "mpy-cross==1.29.*"`.

### 2. Grave o MicroPython no ESP32

1. Baixe o firmware **ESP32_GENERIC** em <https://micropython.org/download/ESP32_GENERIC/>. O projeto foi testado com a **v1.29.0**.
2. Conecte o ESP32 por USB e descubra a porta:
   - macOS: `/dev/cu.usbserial-*` ou `/dev/cu.SLAB_USBtoUART`
   - Linux: `/dev/ttyUSB0`
   - Windows: `COM3`, `COM4`…
3. Apague a flash e grave o firmware (troque `PORTA` e o nome do arquivo):

```bash
esptool.py --chip esp32 --port PORTA erase_flash
esptool.py --chip esp32 --port PORTA --baud 460800 write_flash -z 0x1000 ESP32_GENERIC-v1.29.0.bin
```

Se a gravação não começar, segure o botão **BOOT** da placa enquanto o comando tenta conectar.

Pelo navegador também funciona: o ESPTool da Spacehuhn (<https://esptool.spacehuhn.com/>) faz o mesmo no Chrome ou no Edge, com o firmware no offset `0x1000`.

### 3. Compile e envie o Mini PC

```bash
./build.sh PORTA
```

O script compila os módulos para a pasta `build/`, copia tudo para a placa e a reinicia. Rodando `./build.sh` sem a porta, ele só compila.

No Windows, sem o `sh`, rode à mão:

```bash
mpy-cross -march=xtensawin src/hw.py
mpremote connect PORTA cp src/hw.mpy :hw.mpy
```

(repita para cada módulo e copie o `src/main.py` como `:main.py`).

### Backup da placa inteira

Para guardar uma cópia completa da flash (firmware, programas, notas e recordes):

```bash
esptool.py --chip esp32 --port PORTA read_flash 0 0x400000 minipc_completo.bin
```

E para restaurar:

```bash
esptool.py --chip esp32 --port PORTA write_flash 0 minipc_completo.bin
```

Os arquivos `.bin` ficam fora do repositório. O conteúdo do cartão SD não entra no backup.

---

## Controles

### Na área de trabalho

São 6 ícones por página; a página aparece no canto de baixo (`PAG 1/2`).

| Botão | Ação |
|---|---|
| Setas | Escolher o aplicativo (passa de página sozinho) |
| A | Abrir |

### Nos aplicativos

Em quase todos, **segurar MENU** volta para a área de trabalho.

| Aplicativo | Controles |
|---|---|
| PYTHON | Setas escolhem a tecla, A digita, B apaga, tecla `EN` executa. Toque em MENU troca o teclado (`abc`, `ABC`, `123`). Digite `ajuda()` para ver exemplos, `mem()` para a memória livre e `cls()` para limpar. |
| CALC | Setas escolhem a tecla, A aperta, B apaga. |
| INFO | Mostra versão, CPU, RAM, disco, espaço livre no cartão e tempo ligado. Os botões acendem na tela quando apertados. |
| CLIMA | A alterna o gráfico entre temperatura e umidade. B também sai. |
| NOTAS | Na lista: cima/baixo escolhem, A abre, toque em MENU apaga a nota, B sai. No editor: teclado na tela como no terminal; segurar MENU salva e volta. |
| PIANO | `<` `^` `>` `v` `A` `B` tocam as notas (segure para soar). Toque em MENU troca o banco de notas. Segurar MENU abre o menu: gravar, tocar a gravação, mudar a oitava e sair. |
| TIMER | Toque em MENU troca entre cronômetro e timer. Cronômetro: A inicia/pausa, B marca volta (rodando) ou zera (pausado). Timer: esquerda/direita escolhem minutos ou segundos, cima/baixo ajustam, A inicia/pausa, B zera. Qualquer botão para o alarme. |
| PASTAS | Primeiro escolha **MEMÓRIA INTERNA** ou **CARTÃO SD** (cima/baixo e A). Na pasta: cima/baixo escolhem, A abre a pasta ou mostra o arquivo, B volta uma pasta, toque em MENU abre as opções do item (copiar para o outro local, apagar). No visualizador: cima/baixo rolam linha a linha, esquerda/direita rolam uma página, A ou B fecham. |
| EMOJI | As setas andam pela grade e o emoji aparece na hora no painel. Toque em MENU muda o brilho. A abre as opções: brilho + e −, girar 90°, ziguezague e apagar o painel. B ou segurar MENU saem, e o emoji continua aceso. |

#### PASTAS: cuidados

- O visualizador abre só arquivos de texto (até 16 KB). Arquivos binários mostram `ARQUIVO BINARIO`.
- Copiar só funciona com arquivos, não com pastas. Se o arquivo já existir no destino, ele pergunta se deve substituir.
- O `main.py` e os módulos `.mpy` da raiz da memória são protegidos e não podem ser apagados pelo app.
- Só dá para apagar pastas vazias.

#### EMOJI: painel montado de outro jeito

- **GIRAR** roda a imagem em passos de 90°, para o caso de o painel estar de lado.
- **ZIGUEZAGUE** serve para painéis em que cada linha corre no sentido contrário da anterior (a imagem sai "embaralhada" em linhas alternadas).

A escolha, o brilho e esses ajustes ficam salvos.

### Jogos

No menu de jogos, cima/baixo (ou B) escolhem, A confirma e MENU volta para a área de trabalho. Durante o jogo, MENU pergunta se você quer sair.

| Jogo | Botão A | Botão B | Setas |
|---|---|---|---|
| Dino | Pular | — | — |
| Space Invaders | Esquerda | Direita (o tiro é automático) | — |
| Snake | Virar à esquerda | Virar à direita | — |
| Enduro | Esquerda | Direita (o carro acelera sozinho) | — |
| Bow & Arrow | Atirar | Inverter a direção do arqueiro | — |
| Bang Bang | Travar o ângulo / disparar | Inverter o ângulo / voltar ao ângulo | — |
| Dungeon 3D | Atirar | Atirar | Cima/baixo andam, esquerda/direita giram |

Na tela inicial e no game over de cada jogo, A joga e B volta para a lista.

#### Regras rápidas

- **Bow & Arrow:** o arqueiro sobe e desce sozinho. Cada acerto devolve a flecha; deixar um balão escapar custa uma. Sem flechas, o jogo acaba.
- **Bang Bang:** duelo de canhões contra o computador. O ângulo fica oscilando e A trava; depois a força oscila e A dispara. No topo aparecem o ângulo, a barra de força (o risco marca o último tiro) e o vento (`<` ou `>`). Acertar o canhão inimigo vale 1 ponto; ser atingido encerra o jogo.
- **Dungeon 3D:** labirinto em primeira pessoa. Cada monstro aguenta 2 tiros e morde se chegar perto (10 de vida por mordida). Limpar a fase passa para a próxima, com mais monstros, e recupera 30 de vida.

---

## Ajustes

No começo do [hw.py](src/hw.py):

```python
SD_FREQ = 10_000_000     # baixe para 4_000_000 se o cartao falhar
LED_PIN = 2              # painel WS2812B 8x8 (IN)

LCD_ROT180 = False       # True = gira a imagem 180 graus
LCD_INVERT = True        # paineis IPS normalmente precisam de inversao
LCD_BGR = False          # True se vermelho e azul sairem trocados
LCD_BAUD = 20_000_000    # baixe para 10_000_000 se aparecer chuvisco
```

Os pinos também ficam no começo do `hw.py`. Os emojis estão no [app_emoji.py](src/app_emoji.py), como 8 linhas de 8 letras (cada letra é uma cor da tabela `PAL`, e `.` é apagado), e é fácil acrescentar novos.

---

## Arquivos criados no ESP32

| Arquivo | Conteúdo |
|---|---|
| `notas/n1.txt`, `n2.txt`… | Notas do bloco de notas |
| `piano.txt` | Última gravação do piano |
| `timer.txt` | Último tempo usado no timer |
| `led.txt` | Emoji escolhido, brilho, rotação e ziguezague do painel |
| `game.txt` | Último jogo escolhido |
| `hs_dino.txt`, `hs_inv.txt`, `hs_snake.txt`, `hs_enduro.txt`, `hs_bow.txt`, `hs_bang.txt`, `hs_dungeon.txt` | Recordes dos jogos |

Para zerar um recorde, apague o arquivo pelo app PASTAS ou com `mpremote connect PORTA rm :hs_dino.txt`.

---

## Problemas comuns

| Sintoma | O que fazer |
|---|---|
| Tela toda branca ou toda preta | Confira CS (33), DC (32) e RST (4), e se SCL e SDA não estão trocados. Se continuar, baixe `LCD_BAUD` para `10_000_000`. |
| Cores invertidas | Troque `LCD_INVERT` para `False`. |
| Vermelho e azul trocados | Troque `LCD_BGR` para `True`. |
| Imagem de cabeça para baixo | Troque `LCD_ROT180` para `True`. |
| Botão sempre "pressionado" | Os dois fios estão no mesmo par interno do botão. Use pinos em diagonal. Para conferir, abra o app INFO. |
| CLIMA mostra "SENSOR NAO RESPONDE" | Confira VCC, DAT no GPIO 18 e GND. Com sensor solto, ponha o resistor de 10 kΩ. |
| PASTAS mostra "CARTAO NAO LIDO" ou INFO mostra "Cartao: ausente" | Confira CS (5), SCK (19), MOSI (15), MISO (35), VCC e GND. Formate o cartão em FAT32. Se continuar, baixe `SD_FREQ` para `4_000_000`. |
| Painel de LED não acende | Confira se o fio está no **DIN/IN** (não no OUT) e no GPIO 2, e se o GND do painel está ligado ao do ESP32. |
| Emoji aparece embaralhado ou girado | Nas opções do EMOJI (botão A), ligue **ZIGUEZAGUE** ou use **GIRAR**. |
| ESP32 reinicia ao acender o painel | Falta corrente. Diminua o brilho ou alimente o painel com uma fonte 5 V externa. |
| Placa não entra no modo de gravação | Desconecte o painel de LED e o leitor SD (GPIO 2, 5 e 15) e tente de novo. |
| `ValueError: incompatible .mpy file` | O `mpy-cross` é de outra versão que o firmware. Instale a mesma versão e compile de novo. |
| Tela vermelha "ERRO EM ..." | O aplicativo deu erro. A mensagem aparece na tela e completa no terminal serial (`mpremote connect PORTA`). |
| Sem som, ou som sempre igual | Confira o buzzer no GPIO 27 e se ele é passivo. |

---

## Como funciona a tela

Um framebuffer colorido da tela inteira (320x240x2 bytes = 150 KB) não cabe na RAM de um ESP32 sem PSRAM. Por isso tudo é desenhado em framebuffers monocromáticos:

- área de trabalho e aplicativos: 160x120 (20 colunas x 15 linhas de texto), ampliado 2 vezes para a tela cheia;
- jogos: 128x64, ampliado 2,5 vezes (320x160), com faixas coloridas em cima e embaixo.

A cada quadro, o `show()` compara com o quadro anterior e reenvia só as colunas que mudaram em cada faixa de 8 linhas. Essas colunas são ampliadas e coloridas na hora. As rotinas que fazem isso, e o raycasting do Dungeon 3D, usam o emissor `@micropython.viper`, que gera código nativo, para ficarem rápidas.

---

## Link do Projeto no YouTube

Link do projeto pronto em: <https://youtu.be/gOpSlnFYQfc>
