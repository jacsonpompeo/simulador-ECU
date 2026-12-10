#pragma once
// =====================================================================
//  CONFIGURACAO DO SIMULADOR - ajuste aqui conforme seu hardware/ECU
// =====================================================================

// ---------- Painel web (opcional, interface secundaria) ----------
// A interface principal e a tela touch. Com ENABLE_WEB 1 o ESP32 tambem
// cria uma rede Wi-Fi: conecte e abra http://192.168.4.1
#define ENABLE_WEB        1
#define WIFI_AP_SSID      "ECU-SIM"
#define WIFI_AP_PASS      "ecusim123"     // minimo 8 caracteres

// ---------- Pinos ----------
// Tela ILI9341 + touch XPT2046 usam: SCK 18, MOSI 23, MISO 19, TFT_CS 15,
// TFT_DC 2, TFT_RST 4, TOUCH_CS 21  (definidos no platformio.ini)
#define PIN_CKP           16   // roda fonica (rotacao)
#define PIN_CMP           17   // sensor de fase (comando)
#define PIN_TPS           25   // DAC1 -> amp. op. ganho 1,5 -> 0-5 V
#define PIN_MAP           26   // DAC2 -> amp. op. ganho 1,5 -> 0-5 V
#define PIN_CLT           27   // PWM + filtro RC -> amp. op. ganho 1,5 -> 0-5 V
#define PIN_O2            33   // PWM + filtro RC -> divisor -> 0-1 V

// ---------- Estagios de saida (ver ESQUEMA.md) ----------
// Tensao final = tensao no pino do ESP32 * ganho
#define GAIN_TPS          1.5f   // nao inversor: 1 + 10k/20k
#define GAIN_MAP          1.5f
#define GAIN_CLT          1.5f
#define GAIN_O2           0.3125f // divisor 22k (cima) / 10k (baixo)

// ---------- TPS ----------
#define TPS_V_0PCT        0.50f  // tensao com borboleta fechada
#define TPS_V_100PCT      4.50f  // tensao com borboleta toda aberta

// ---------- MAP (linear) ----------
#define MAP_KPA_LOW       20.0f   // kPa  ->
#define MAP_V_LOW         0.40f   //        tensao correspondente
#define MAP_KPA_HIGH      105.0f  // kPa  ->
#define MAP_V_HIGH        4.65f   //        tensao correspondente

// ---------- CLT (NTC, modelo beta) ----------
// Valores tipicos de sensor de temperatura automotivo (~2,5k a 20 C)
#define CLT_R_REF         2500.0f // ohms na temperatura de referencia
#define CLT_T_REF         20.0f   // C
#define CLT_BETA          3435.0f
#define CLT_R_PULLUP      2490.0f // resistor de pull-up interno da ECU
#define CLT_V_REF         5.0f    // tensao de referencia da ECU

// ---------- PWM dos canais filtrados ----------
#define PWM_FREQ          20000
#define PWM_BITS          10

// ---------- OBD-II (le os dados da ECU como um scanner) ----------
// Dois barramentos, um de cada vez (escolha na aba OBD da tela ou no painel web):
//  - CAN (ISO 15765-4): carros mais novos
//  - Linha K (ISO 9141-2 / KWP2000 ISO 14230-4): muitos carros nacionais mais antigos
#define OBD_DEFAULT_BUS   0     // 0 = CAN, 1 = linha K
#define OBD_PERIOD_MS     100   // intervalo entre pedidos de PID (CAN)

// ---------- CAN ----------
// Transceptor 3,3 V SN65HVD230/231/232/233. Baseado no exemplo
// how2electronics "ESP32 CAN Bus OBD-II Scanner" (TWAI nativo do ESP32).
#define ENABLE_CAN        1
#define PIN_CAN_TX        22   // -> pino D (TXD) do transceptor
#define PIN_CAN_RX        32   // <- pino R (RXD) do transceptor
#define CAN_DEFAULT_KBPS  500  // 500 ou 250
#define OBD_REQ_ID        0x7DF // requisicao funcional OBD-II
#define OBD_TIMEOUT_MS    80    // espera pela resposta

// ---------- Linha K (pino 7 do conector OBD) ----------
// Transceptor L9637D alimentado em 3,3 V, pull-up de 510 ohms para 12 V (JP4).
// Usa a UART1 do ESP32 remapeada para os pinos abaixo (livres na placa).
#define ENABLE_KLINE      1
#define PIN_K_TX          13   // -> pino TX (4) do L9637D
#define PIN_K_RX          35   // <- pino RX (1) do L9637D (GPIO so de entrada)
#define K_BAUD            10400
#define K_DEFAULT_PROTO   0    // 0 = automatico, 1 = ISO 9141-2, 2 = KWP2000 init 5 baud, 3 = KWP2000 init rapido
#define K_P4_MS           6    // intervalo entre bytes enviados (ISO 9141: 5 a 20 ms)
#define K_P3_MS           60   // espera minima entre resposta e novo pedido (>= 55 ms)
#define K_P2_MS           150  // espera maxima pelo 1o byte da resposta
#define K_GAP_MS          30   // silencio que encerra uma resposta

#define ENABLE_OBD        (ENABLE_CAN || ENABLE_KLINE)

// ---------- Potenciometros (controle fisico de RPM, TPS e MAP) ----------
// Potenciometros de 10k entre 3,3 V e GND, cursor no pino (ADC1, funciona com Wi-Fi).
// Ligue/desligue na aba E/S: ligado, os potenciometros mandam nesses valores.
#define ENABLE_POTS       1
#define PIN_POT_RPM       34
#define PIN_POT_TPS       36   // VP
#define PIN_POT_MAP       39   // VN
#define POT_RPM_MAX       8000.0f // rpm com o potenciometro no fim
#define POT_RPM_MIN_ON    200.0f  // abaixo disso o motor fica parado (0 rpm)
#define POT_MAP_MIN       20.0f   // kPa no inicio do curso
#define POT_MAP_MAX       105.0f  // kPa no fim do curso
#define POT_DEADBAND      0.02f   // 2 % nas pontas do curso viram 0 % / 100 %

// ---------- Reles (placa: K1 pos-chave 15, K2 auxiliar) ----------
// Rele 12 V acionado por transistor BC337. Os dois comecam desligados.
#define ENABLE_RELAYS     1
#define PIN_RELAY_15      12   // K1: liga +12 V no borne "15" (pos-chave da ECU)
#define PIN_RELAY_AUX     14   // K2: contato seco NA/C/NF (bomba, ventoinha...)

#define ENABLE_IO         (ENABLE_POTS || ENABLE_RELAYS)
