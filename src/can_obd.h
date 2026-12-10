#pragma once
// =====================================================================
//  CAN / OBD-II (ISO 15765-4) - o simulador atua como scanner e le os
//  PIDs da ECU, para comparar o que foi simulado com o que a ECU "enxerga".
//  Inspirado no exemplo how2electronics (ESP32 TWAI + SN65HVD233).
//  Pedido: ID 0x7DF  [02 01 PID 55 55 55 55 55]
//  Resposta: ID 0x7E8..0x7EF  [len 41 PID A B ...]
//  A tabela de PIDs fica em obd_common.h; quem liga/desliga e obd.h.
// =====================================================================
#if ENABLE_CAN
#include "driver/twai.h"

static bool canStarted = false;
static int canKbps = CAN_DEFAULT_KBPS;
static uint32_t canTx = 0, canRx = 0, canTimeouts = 0;
static uint32_t canLastRx = 0;
static int obdIdx = 0;
static bool obdWaiting = false;
static uint32_t obdSentAt = 0, obdLastSend = 0;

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

// Recuperacao automatica se o barramento entrar em bus-off (ex.: sem ECU / sem terminacao)
static void canCheckBus() {
  twai_status_info_t st;
  if (twai_get_status_info(&st) != ESP_OK) return;
  if (st.state == TWAI_STATE_BUS_OFF) twai_initiate_recovery();
  else if (st.state == TWAI_STATE_STOPPED) twai_start();
}

static void canLoop() {
  if (!canStarted) return;
  uint32_t now = millis();

  // 1) le tudo que chegou
  twai_message_t m;
  while (twai_receive(&m, 0) == ESP_OK) {
    canRx++;
    if (m.extd || m.identifier < 0x7E8 || m.identifier > 0x7EF || m.data_length_code < 4) continue;
    if (m.data[1] != 0x41) continue;                // resposta modo 01
    int i = obdStore(m.data[2], &m.data[3]);
    if (i >= 0) {
      canLastRx = now;
      if (obdWaiting && i == obdIdx) obdWaiting = false;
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

static bool canLinkOk() { return canStarted && canLastRx && millis() - canLastRx < 2000; }
#endif
