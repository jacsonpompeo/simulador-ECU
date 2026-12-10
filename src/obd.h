#pragma once
// =====================================================================
//  OBD-II: escolhe o barramento (CAN ou linha K) e liga/desliga a leitura.
//  So um barramento fica ativo por vez; os valores lidos vao para a mesma
//  tabela (obd_common.h), mostrada na aba OBD da tela e no painel web.
// =====================================================================
#if ENABLE_OBD
#include "obd_common.h"
#include "can_obd.h"
#include "kline_obd.h"

enum { BUS_CAN = 0, BUS_K = 1 };
static bool obdOn = true;
#if ENABLE_CAN && ENABLE_KLINE
static int obdBus = OBD_DEFAULT_BUS ? BUS_K : BUS_CAN;
#elif ENABLE_KLINE
static int obdBus = BUS_K;
#else
static int obdBus = BUS_CAN;
#endif

static void obdStopAll() {
#if ENABLE_CAN
  canStop();
#endif
#if ENABLE_KLINE
  kStop();
#endif
}

static void obdApply() {
  obdStopAll();
  obdClearValues();
  if (!obdOn) return;
#if ENABLE_CAN
  if (obdBus == BUS_CAN) canStart();
#endif
#if ENABLE_KLINE
  if (obdBus == BUS_K) kStart();
#endif
}

static void obdSetEnabled(bool on) { obdOn = on; obdApply(); }
static void obdSetBus(int b) {
#if ENABLE_CAN && ENABLE_KLINE
  obdBus = b ? BUS_K : BUS_CAN;
#else
  (void)b;
#endif
  obdApply();
}

#if ENABLE_CAN
static void canSetKbps(int k) { canKbps = (k == 250) ? 250 : 500; if (obdOn && obdBus == BUS_CAN) canStart(); }
#endif

static void obdBegin() { obdApply(); }

static void obdLoop() {
  if (!obdOn) return;
#if ENABLE_CAN
  if (obdBus == BUS_CAN) canLoop();
#endif
#if ENABLE_KLINE
  if (obdBus == BUS_K) kLoop();
#endif
}

static bool obdLinkOk() {
  if (!obdOn) return false;
#if ENABLE_CAN
  if (obdBus == BUS_CAN) return canLinkOk();
#endif
#if ENABLE_KLINE
  if (obdBus == BUS_K) return kLinkOk();
#endif
  return false;
}

static const char* obdBusName() { return obdBus == BUS_K ? "K" : "CAN"; }

// Texto curto do estado (cabe no botao da tela)
static String obdStatus() {
  if (!obdOn) return "desligado";
  if (obdLinkOk()) return "ECU OK";
#if ENABLE_KLINE
  if (obdBus == BUS_K && kIniting()) return "iniciando";
#endif
  return "sem resposta";
}

// Opcao do barramento atual: velocidade do CAN ou protocolo da linha K
static String obdOptText() {
#if ENABLE_KLINE
  if (obdBus == BUS_K) return String(kProtoText());
#endif
#if ENABLE_CAN
  return String(canKbps) + " kbps";
#else
  return String("");
#endif
}

static void obdNextOpt() {
#if ENABLE_KLINE
  if (obdBus == BUS_K) { kSetProto(kProtoSel + 1); return; }
#endif
#if ENABLE_CAN
  canSetKbps(canKbps == 500 ? 250 : 500);
#endif
}

// Contadores do barramento atual (pedidos, bytes/quadros recebidos, sem resposta)
static void obdCounters(uint32_t& tx, uint32_t& rx, uint32_t& to) {
  tx = rx = to = 0;
#if ENABLE_KLINE
  if (obdBus == BUS_K) { tx = kTx; rx = kRx; to = kTimeouts; return; }
#endif
#if ENABLE_CAN
  tx = canTx; rx = canRx; to = canTimeouts;
#endif
}
#endif
