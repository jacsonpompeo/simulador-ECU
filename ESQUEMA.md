# Esquema de ligação – Simulador de ECU (ESP32 + tela touch)

> **Antes de ligar na ECU:** monte, ligue só o simulador e confira cada saída com multímetro (e, se tiver, osciloscópio). Todos os GND precisam estar em comum: fonte, ESP32, circuito de saída e GND de sensores da ECU.

## 1. Lista de material

| Qtde | Item | Observação |
|---|---|---|
| 1 | ESP32 DevKit V1 (ESP32-WROOM-32, 30 ou 38 pinos) | Precisa ser o ESP32 "clássico" (S2/S3/C3 não têm os DACs usados) |
| 1 | Tela 2.8" SPI ILI9341 320x240 com touch XPT2046 | Módulo vermelho comum, com pinos T_CLK/T_CS/T_DIN/T_DO |
| 1 | Conversor buck LM2596 (12 V → 5 V) | Alimenta o ESP32 pelo pino VIN/5V |
| 1 | LM324 (4 amplificadores operacionais) | Alimentado em 12 V |
| 2 | Transistor NPN BC337 ou 2N2222 | Saídas CKP e CMP |
| 2 | Diodo zener 5,1 V (1N4733) | Proteção das saídas TPS/MAP/CLT (use 3, um por saída) |
| — | Resistores: 1 kΩ (x4), 10 kΩ (x6), 20 kΩ (x3), 22 kΩ (x1), 100 Ω (x3) | 1/4 W |
| — | Capacitores: 1 µF (x2), 4,7 µF (x1), 100 nF (x3) | Cerâmico ou eletrolítico |
| 1 | Fonte de bancada 12 V (2 A ou mais) | Alimenta simulador e ECU |
| 1 | Módulo transceptor CAN SN65HVD230 (ou 231/232/233) | 3,3 V, mesmo chip do exemplo how2electronics |
| 1 | Resistor 120 Ω + jumper | Terminação do barramento CAN (ver seção 9) |
| 1 | Transceptor de linha K L9637D (SOIC-8, use adaptador SO-8/DIP na protoboard) | Leitura OBD-II em carros com ISO 9141-2 / KWP2000 (ver seção 10) |
| 1 | Resistor 510 Ω 0,5 W + jumper, 2 capacitores 100 nF | Pull-up e desacoplamento da linha K |
| 2 | Relé 12 V SRD-12VDC-SL-C + BC337 + 1N4148 + resistores 1 kΩ e 10 kΩ | Pós-chave (15) da ECU e saída auxiliar (ver seção 11) |
| 3 | Potenciômetro 10 kΩ linear + capacitor 100 nF | Controle físico de RPM, TPS e MAP (ver seção 11) |

## 2. Pinos usados no ESP32

| GPIO | Função |
|---|---|
| 18 | SPI SCK (tela e touch) |
| 23 | SPI MOSI (tela e touch) |
| 19 | SPI MISO (tela e touch) |
| 15 | TFT_CS |
| 2 | TFT_DC |
| 4 | TFT_RST |
| 21 | TOUCH_CS |
| **16** | **Saída CKP (roda fônica)** |
| **17** | **Saída CMP (fase)** |
| **25** | **TPS – DAC1** |
| **26** | **MAP – DAC2** |
| **27** | **Temperatura (CLT) – PWM** |
| **33** | **Sonda lambda – PWM** |
| **22** | **CAN TX → pino D/TXD do transceptor** |
| **32** | **CAN RX ← pino R/RXD do transceptor** |
| **13** | **Linha K TX → pino TX (4) do L9637D** |
| **35** | **Linha K RX ← pino RX (1) do L9637D** |
| **12** | **Relé K1 (pós-chave 15)** – precisa ficar em 0 ao ligar, o resistor de 10 kΩ da base garante |
| **14** | **Relé K2 (auxiliar)** |
| **34** | **Potenciômetro de rotação** (ADC) |
| **36 (VP)** | **Potenciômetro da TPS** (ADC) |
| **39 (VN)** | **Potenciômetro do MAP** (ADC) |

Para trocar pinos, edite `src/config.h` (sinais) e `platformio.ini` (tela).

## 3. Ligação da tela

| Pino da tela | ESP32 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| CS | GPIO15 |
| RESET | GPIO4 |
| DC/RS | GPIO2 |
| SDI (MOSI) | GPIO23 |
| SCK | GPIO18 |
| LED | 3V3 |
| SDO (MISO) | GPIO19 |
| T_CLK | GPIO18 |
| T_CS | GPIO21 |
| T_DIN | GPIO23 |
| T_DO | GPIO19 |
| T_IRQ | não ligar |

## 4. Alimentação

```
Fonte 12V (+) ──┬──────────────► +12V da ECU (pinos de alimentação/pós-chave)
                ├──────────────► LM324 pino 4 (V+)
                └─► LM2596 IN ── OUT 5V ──► ESP32 VIN/5V
Fonte 12V (-) ──── GND comum: ESP32, LM324 pino 11, ECU (GND de potência e GND de sensores)
```

Ajuste o LM2596 para 5,0 V **antes** de ligar o ESP32.

## 5. Saídas CKP e CMP (roda fônica e fase)

Mesmo circuito para as duas (CKP no GPIO16, CMP no GPIO17):

```
                         +5V (ou +12V se a ECU pedir)
                          │
                         1kΩ  (pull-up; omita se a ECU já tem pull-up interno)
                          │
GPIO16 ──1kΩ──► Base     ├───────────► Entrada CKP da ECU
               BC337   Coletor
                       Emissor
                          │
                         GND
```

- É uma saída "coletor aberto", igual a um sensor Hall. O transistor **inverte** o sinal: se a ECU não sincronizar, ative **INV CKP / INV CMP** na aba AJUSTES.
- **ECU com sensor indutivo (VR, 2 fios):** ligue a saída acima (com pull-up de 5 V) a um resistor de 10 kΩ em série até o VR+ da ECU, e o VR− no GND. Funciona na maioria das ECUs; algumas exigem sinal senoidal e não aceitam onda quadrada.

## 6. Saídas TPS, MAP e temperatura (0 a 5 V)

O ESP32 gera 0 a 3,3 V e o LM324 amplifica com ganho 1,5 para chegar a 0 a 5 V.

**TPS (DAC GPIO25) e MAP (DAC GPIO26)** – ligação direta na entrada do amplificador:

```
GPIO25 ───────────────► (+) LM324 ─┬── 100Ω ──┬──► Sinal TPS da ECU
                         (−) ◄──┐  │          │
                                ├──┘ 10kΩ    Zener 5,1V
                               20kΩ  (saída→(−))  │
                                │               GND
                               GND
```

Ou seja: resistor de **10 kΩ** da saída para a entrada (−) e **20 kΩ** da entrada (−) para o GND. O mesmo para o MAP no GPIO26 com outro amplificador do LM324.

**Temperatura (PWM GPIO27)** – antes do amplificador, um filtro RC duplo para virar tensão contínua:

```
GPIO27 ──10kΩ──┬──10kΩ──┬──► (+) LM324 (ganho 1,5, igual ao TPS) ── 100Ω ──► Sinal de temperatura da ECU
              1µF       1µF                                          zener 5,1V p/ GND
               │         │
              GND       GND
```

- **Não ligue a referência de 5 V da ECU** no simulador; o simulador só injeta a tensão no fio de sinal.
- Para temperatura, a ECU tem um resistor de pull-up interno; o amplificador "força" a tensão certa no fio, e o firmware já calcula a tensão de um sensor NTC real a partir dos °C (ajuste `CLT_*` em `config.h` se sua ECU usar outra curva).

## 7. Sonda lambda (0 a 1 V)

```
GPIO33 ──22kΩ──┬──────────► (+) LM324 (seguidor: saída ligada direto na (−)) ──► Sinal da sonda na ECU
              10kΩ   4,7µF
               │       │
              GND     GND
```

O divisor reduz 3,3 V para cerca de 1,03 V, o capacitor filtra o PWM e o quarto amplificador do LM324 funciona como buffer.

## 8. Pinagem do LM324 (DIP-14)

| Pino | Função | Uso sugerido |
|---|---|---|
| 1 / 2 / 3 | Saída A / (−)A / (+)A | TPS |
| 7 / 6 / 5 | Saída B / (−)B / (+)B | MAP |
| 8 / 9 / 10 | Saída C / (−)C / (+)C | Temperatura |
| 14 / 13 / 12 | Saída D / (−)D / (+)D | Sonda lambda (seguidor) |
| 4 | V+ (12 V) | |
| 11 | GND | |

Coloque um capacitor de 100 nF entre os pinos 4 e 11, perto do chip.

## 9. CAN / OBD-II (leitura dos dados da ECU)

Baseado no exemplo [ESP32 CAN Bus OBD-II Scanner](https://how2electronics.com/diy-esp32-can-bus-obd-ii-scanner-with-ble-android-app/): usa o controlador CAN (TWAI) que já existe dentro do ESP32 e um transceptor 3,3 V da família SN65HVD23x.

```
ESP32 3V3  ──► VCC  (transceptor SN65HVD230)
ESP32 GND  ──► GND
ESP32 GPIO22 ─► D / TXD / CTX
ESP32 GPIO32 ◄─ R / RXD / CRX
                CANH ──────────────► CAN-H da ECU (OBD pino 6)
                CANL ──────────────► CAN-L da ECU (OBD pino 14)
                Rs  ──► GND (modo alta velocidade; muitos módulos já vêm assim)
```

**Terminação (importante na bancada):** o barramento precisa de 120 Ω em cada ponta (60 Ω no total).
Com tudo desligado, meça a resistência entre CAN-H e CAN-L:

- **~60 Ω**: ok, já tem duas terminações.
- **~120 Ω**: só uma (normalmente a da ECU). Feche o jumper do resistor de 120 Ω do simulador.
- **aberto**: coloque 120 Ω nas duas pontas.

Muitos módulos SN65HVD230 já trazem um resistor de 120 Ω soldado (R2). No carro, retire-o (como no artigo), porque o veículo já tem a terminação.

O simulador manda pedidos OBD-II modo 01 no ID 0x7DF e lê as respostas da ECU nos IDs 0x7E8 a 0x7EF, a 500 kbps (ou 250 kbps).

## 10. Linha K / OBD-II (ISO 9141-2 e KWP2000)

Muitos carros nacionais mais antigos (e várias ECUs de injeção da linha 2000 a 2010) não têm OBD-II em CAN: usam a **linha K**, um único fio no **pino 7** do conector OBD, a 10400 bps. O simulador lê os mesmos dados que no CAN, só escolhendo **LINHA K** na aba OBD.

Transceptor **L9637D** (STMicroelectronics). Ele é alimentado em 3,3 V do lado do ESP32 (o pino VCC aceita de 3 a 7 V), então RX e TX já saem no nível certo, sem divisor:

```
ESP32 3V3 ──┬──► VCC  (pino 3) do L9637D
          100nF
ESP32 GND ──┴──► GND  (pino 5)
+12 V ───┬─────► VS   (pino 7)
       100nF
ESP32 GPIO13 ──► TX   (pino 4)
ESP32 GPIO35 ◄── RX   (pino 1)
GND ───────────► LI   (pino 8)   (linha L não usada; LO, pino 2, fica sem ligação)
                 K    (pino 6) ──┬──────────────► Linha K da ECU (OBD pino 7)
+12 V ── 510 Ω ── jumper (JP4) ──┘
```

- **Pull-up de 510 Ω (JP4):** é o resistor que o scanner coloca na linha K pela norma ISO 9141. Deixe o jumper **fechado** na bancada. Se a ECU já tiver pull-up forte e a comunicação falhar, teste com ele aberto.
- **Eco:** o L9637D devolve no RX tudo o que o ESP32 envia. O firmware descarta esse eco automaticamente.
- **GPIO35** é só de entrada (serve bem para RX). **GPIO13** fica livre na placa e também aparece na barra de expansão como KTX (o 35 como KRX), útil para ligar um analisador lógico.

Protocolos (escolhidos na tela, botão ao lado de LINHA K, ou no painel web):

| Opção | O que faz |
|---|---|
| **AUTO** | Tenta o init de 5 baud; se a ECU não responder, tenta o init rápido, alternando a cada 3 s |
| **9141-2** | Init de 5 baud (endereço 0x33) e pedidos `68 6A F1 01 PID` |
| **KWP 5bd** | KWP2000 com init de 5 baud e pedidos `C2 33 F1 01 PID` |
| **KWP rap** | KWP2000 com init rápido (25 ms em 0 + StartCommunication `C1 33 F1 81`) |

No modo AUTO, depois do init de 5 baud o firmware usa os "key bytes" da ECU para escolher entre ISO 9141-2 (KB2 = 08 ou 94) e KWP2000 (KB2 = 8F). O init de 5 baud demora uns 2,5 s, é normal o status ficar em "iniciando" nesse tempo.

## 11. Relés e potenciômetros

**Relés (K1 = pós-chave 15, K2 = auxiliar).** O ESP32 não aguenta a corrente da bobina, então cada relé é ligado por um transistor:

```
GPIO12 (K1) ou GPIO14 (K2) ──1kΩ──┬──► Base BC337
                                  10kΩ
                                  GND        Coletor ──┬── bobina do relé ──► +12 V
                                             Emissor ─► GND     └── 1N4148 (catodo no +12 V)
```

- O **diodo 1N4148** em paralelo com a bobina (catodo no +12 V) é obrigatório: sem ele o pico de tensão ao desligar queima o transistor.
- **K1**: comum ligado ao +12 V da entrada, contato NA no borne **15**. Ligue o borne 15 na entrada de pós-chave da ECU. Assim dá para desligar e ligar a "chave" pela tela, sem mexer em fios.
- **K2**: contato seco, os três terminais (NA, C, NF) vão para o borne. Exemplo para uma bomba: +12 V no C e a bomba no NA.
- O resistor de 10 kΩ na base mantém os relés desligados enquanto o ESP32 liga. No GPIO12 ele é importante também porque esse pino precisa estar em 0 no boot.

**Potenciômetros (RPM, TPS, MAP).** Três potenciômetros de 10 kΩ linear, com as pontas em 3,3 V e GND e o cursor no pino do ESP32, mais 100 nF do cursor para o GND para filtrar ruído:

```
3V3 ──┐
     10k ◄── cursor ──┬──► GPIO34 (RPM) / GPIO36 (TPS) / GPIO39 (MAP)
GND ──┘             100nF
                     GND
```

Use só os pinos 32 a 39 para ler potenciômetros: os outros pinos de ADC (ADC2) deixam de funcionar quando o Wi-Fi está ligado. Na tela, aba **E/S**, ligue **POTENCIOM.** para que eles passem a mandar nesses valores.

