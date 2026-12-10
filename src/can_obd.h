#pragma once
// =====================================================================
//  CAN / OBD-II - o simulador atua como scanner e le os PIDs da ECU,
//  para comparar o que foi simulado com o que a ECU "enxerga".
//  Inspirado no exemplo how2electronics (ESP32 TWAI + SN65HVD233).
//  Pedido: ID 0x7DF  [02 01 PID 55 55 55 55 55]
//  Resposta: ID 0x7E8..0x7EF  [len 41 PID A B ...]
// =====================================================================
#if ENABLE_CAN
#include "driver/twai.h"

struct ObdPid {
  uint8_t pid;
  const char* name;
  const char* unit;
  float value;
  uint32_t stamp;   // millis() da ultima resposta (0 = nunca)
};
static ObdPid OBD[] = {
  {0x0C, "RPM",   "rpm", 0, 0},
  {0x11, "TPS",   "%",   0, 0},
  {0x0B, "MAP",   "kPa", 0, 0},
  {0x05, "TEMP",  "C",   0, 0},
  {0x14, "SONDA", "mV",  0, 0},
  {0x42, "BAT",   "V",   0, 0},
};
static const int NUM_OBD = sizeof(OBD) / sizeof(OBD[0]);
enum { OBD_RPM, OBD_TPS, OBD_MAP, OBD_CLT, OBD_O2, OBD_BAT };

static bool canOn = true;
static bool canStarted = false;
static int canKbps = CAN_DEFAULT_KBPS;
static uint32_t canTx = 0, canRx = 0, canTimeouts = 0;
static uint32_t canLastRx = 0;
static int obdIdx = 0;
static bool obdWaiting = false;
static uint32_t obdSentAt = 0, obdLastSend = 0;

static float obdDecode(uint8_t pid, const uint8_t* d) {   // d[0]=A, d[1]=B
  switch (pid) {
    case 0x0C: return (d[0] * 256 + d[1]) / 4.0f;
    case 0x11: return d[0] * 100.0f / 255.0f;
    case 0x0B: return d[0];
    case 0x05: return d[0] - 40.0f;
    case 0x14: return d[0] * 5.0f;                 // A/200 V -> mV
    case 0x42: return (d[0] * 256 + d[1]) / 1000.0f;
  }
  return 0;
}

static void canStop() {
  if (!canStarted) return;
  twai_stop();
  twai_driver_uninstall();
  canStarted = false;
}

static void canStart() {
  canStop();
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT((gpio_num_t)PIN_CAN_TX, (gpio_num_t)PIN_CAN_RX, TWAI_MODE_NORMAL);
  g.tx_queue_len = 4;
  g.rx_queue_len = 16;
  twai_timing_config_t t500 = TWAI_TIMING_CONFIG_500KBITS();
  twai_timing_config_t t250 = TWAI_TIMING_CONFIG_250KBITS();
  twai_timing_config_t t = (canKbps == 250) ? t250 : t500;
  twai_filter_config_t f = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  if (twai_driver_install(&g, &t, &f) == ESP_OK && twai_start() == ESP_OK) {
    canStarted = true;
    obdWaiting = false;
    Serial.printf("CAN iniciado a %d kbps\n", canKbps);
  } else {
    Serial.println("Falha ao iniciar CAN");
  }
}

static void canSetEnabled(bool on) { canOn = on; if (on) canStart(); else canStop(); }
static void canSetKbps(int k) { canKbps = (k == 250) ? 250 : 500; if (canOn) canStart(); }

// Recuperacao automatica se o barramento entrar em bus-off (ex.: sem ECU / sem terminacao)
static void canCheckBus() {
  twai_status_info_t st;
  if (twai_get_status_info(&st) != ESP_OK) return;
  if (st.state == TWAI_STATE_BUS_OFF) twai_initiate_recovery();
  else if (st.state == TWAI_STATE_STOPPED) twai_start();
}

static void canLoop() {
  if (!canOn || !canStarted) return;
  uint32_t now = millis();

  // 1) le tudo que chegou
  twai_message_t m;
  while (twai_receive(&m, 0) == ESP_OK) {
    canRx++;
    if (m.extd || m.identifier < 0x7E8 || m.identifier > 0x7EF || m.data_length_code < 4) continue;
    if (m.data[1] != 0x41) continue;                // resposta modo 01
    for (int i = 0; i < NUM_OBD; i++) {
      if (OBD[i].pid == m.data[2]) {
        OBD[i].value = obdDecode(m.data[2], &m.data[3]);
        OBD[i].stamp = now;
        canLastRx = now;
        if (obdWaiting && i == obdIdx) obdWaiting = false;
      }
    }
  }

  // 2) timeout da requisicao atual
  if (obdWaiting && now - obdSentAt > OBD_TIMEOUT_MS) { obdWaiting = false; canTimeouts++; }

  // 3) envia o proximo pedido
  if (!obdWaiting && now - obdLastSend >= OBD_PERIOD_MS) {
    static uint32_t lastCheck = 0;
    if (now - lastCheck > 500) { lastCheck = now; canCheckBus(); }
    obdIdx = (obdIdx + 1) % NUM_OBD;
    twai_message_t q = {};
    q.identifier = OBD_REQ_ID;
    q.data_length_code = 8;
    uint8_t d[8] = {0x02, 0x01, OBD[obdIdx].pid, 0x55, 0x55, 0x55, 0x55, 0x55};
    memcpy(q.data, d, 8);
    obdLastSend = now;
    if (twai_transmit(&q, 0) == ESP_OK) { canTx++; obdWaiting = true; obdSentAt = now; }
  }
}

static bool obdFresh(int i) { return OBD[i].stamp && millis() - OBD[i].stamp < 2000; }
static bool canLinkOk() { return canOn && canLastRx && millis() - canLastRx < 2000; }

static String obdText(int i, int dec) { return obdFresh(i) ? String(OBD[i].value, dec) : String("--"); }

static void canBegin() { if (canOn) canStart(); }
#endif
