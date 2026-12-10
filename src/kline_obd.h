#pragma once
// =====================================================================
//  Linha K / OBD-II - ISO 9141-2 e KWP2000 (ISO 14230-4), 10400 bps.
//  Hardware: L9637D (VCC 3,3 V, VS 12 V) entre a UART1 do ESP32 e o
//  pino 7 do conector OBD. O L9637D devolve (eco) tudo o que e enviado,
//  entao os bytes de eco sao descartados na leitura.
//
//  Inicializacao:
//   - 5 baud (ISO 9141-2 e KWP2000): endereco 0x33 a 5 bps, ECU responde
//     0x55 (sincronismo) + KB1 + KB2; o scanner devolve ~KB2 e a ECU ~0x33.
//     KB2 = 0x8F indica KWP2000; 0x08/0x94 indica ISO 9141-2.
//   - Rapida (KWP2000): linha em 0 por 25 ms, em 1 por 25 ms e depois
//     StartCommunication [C1 33 F1 81 66]; resposta positiva tem SID C1.
//  Pedido modo 01:
//   - ISO 9141-2: 68 6A F1 01 PID cs   -> resposta 48 6B ECU 41 PID A B cs
//   - KWP2000:    C2 33 F1 01 PID cs   -> resposta 8x F1 ECU 41 PID A B cs
//  Tudo nao bloqueante (maquina de estados chamada pelo loop()).
// =====================================================================
#if ENABLE_KLINE

enum { KP_AUTO, KP_9141, KP_KWP_SLOW, KP_KWP_FAST, KP_COUNT };
static const char* const K_PROTO_NAMES[] = {"AUTO", "9141-2", "KWP 5bd", "KWP rap"};

enum KState {
  KS_OFF, KS_IDLE, KS_5BAUD, KS_SYNC, KS_KB2_ACK, KS_WAIT_CC,
  KS_FAST_LOW, KS_FAST_HIGH, KS_FAST_RESP, KS_READY, KS_SENDING, KS_WAIT_RESP, KS_RETRY
};

static HardwareSerial& KSer = Serial1;
static KState kState = KS_OFF;
static KState kAfterSend = KS_WAIT_RESP;
static int kProtoSel = K_DEFAULT_PROTO;   // escolhido pelo usuario
static int kProtoActive = 0;              // detectado na inicializacao (0 = nenhum)
static bool kTryFast = false;             // no modo AUTO alterna 5 baud / rapida
static bool kUartOn = false;
static uint32_t kT0 = 0;                  // inicio do estado atual
static int kBit = 0;
static uint8_t kKb1 = 0, kKb2 = 0;
static uint8_t kRxBuf[64];
static int kRxLen = 0;
static uint32_t kLastByte = 0;
static uint8_t kTxBuf[12];
static int kTxLen = 0, kTxPos = 0;
static uint32_t kTxLast = 0;
static uint8_t kEcho[12];
static int kEchoN = 0;
static uint32_t kTx = 0, kRx = 0, kTimeouts = 0, kLastRx = 0;
static int kFails = 0;
static int kIdx = 0;

static void kSetState(KState s) { kState = s; kT0 = millis(); }

static void kUartBegin() {
  KSer.begin(K_BAUD, SERIAL_8N1, PIN_K_RX, PIN_K_TX);
  while (KSer.available()) KSer.read();
  kUartOn = true;
  kRxLen = 0; kEchoN = 0;
}

static void kUartEnd() {
  if (kUartOn) { KSer.end(); kUartOn = false; }
  pinMode(PIN_K_TX, OUTPUT);       // devolve o pino ao GPIO para o init
  digitalWrite(PIN_K_TX, HIGH);    // linha K em repouso (recessivo = 12 V)
}

// Le a UART: descarta o eco do L9637D e guarda o resto
static void kReadBytes() {
  if (!kUartOn) return;
  uint32_t now = millis();
  while (KSer.available()) {
    uint8_t b = KSer.read();
    if (kEchoN && b == kEcho[0]) {
      memmove(kEcho, kEcho + 1, --kEchoN);
      continue;
    }
    kEchoN = 0;                     // eco fora de ordem: trata como dado
    if (kRxLen < (int)sizeof(kRxBuf)) kRxBuf[kRxLen++] = b;
    kLastByte = now;
    kRx++;
  }
  if (kEchoN && now - kTxLast > 30) kEchoN = 0;   // sem eco (transceptor ausente?)
}

static uint8_t kChecksum(const uint8_t* d, int n) {
  uint8_t s = 0;
  for (int i = 0; i < n; i++) s += d[i];
  return s;
}

// Prepara o envio (byte a byte, com intervalo K_P4_MS) e o estado seguinte
static void kSend(const uint8_t* d, int n, KState next) {
  memcpy(kTxBuf, d, n);
  kTxBuf[n] = kChecksum(d, n);
  kTxLen = n + 1; kTxPos = 0;
  kRxLen = 0;
  kAfterSend = next;
  kSetState(KS_SENDING);
}

static void kInitFailed() {
  kProtoActive = 0;
  kTimeouts++;
  kUartEnd();
  if (kProtoSel == KP_AUTO) kTryFast = !kTryFast;
  kSetState(KS_RETRY);
}

static void kStartInit() {
  kUartEnd();
  kProtoActive = 0;
  kSetState(KS_IDLE);
}

static void kRequestNext() {
  kIdx = (kIdx + 1) % NUM_OBD;
  uint8_t pid = OBD[kIdx].pid;
  if (kProtoActive == KP_9141) {
    uint8_t q[] = {0x68, 0x6A, 0xF1, 0x01, pid};
    kSend(q, sizeof(q), KS_WAIT_RESP);
  } else {
    uint8_t q[] = {0xC2, 0x33, 0xF1, 0x01, pid};
    kSend(q, sizeof(q), KS_WAIT_RESP);
  }
  kTx++;
}

// Procura "41 PID A ..." precedido de cabecalho ISO 9141 (48 6B ECU) ou
// KWP (8x F1 ECU) e confere o checksum. Aceita respostas de varias ECUs.
static bool kParseResponse() {
  bool ok = false;
  for (int k = 3; k + 1 < kRxLen; k++) {
    if (kRxBuf[k] != 0x41) continue;
    uint8_t pid = kRxBuf[k + 1];
    int len = -1;
    for (int i = 0; i < NUM_OBD; i++) if (OBD[i].pid == pid) len = OBD[i].len;
    if (len < 0) continue;
    uint8_t src = kRxBuf[k - 2];
    if (src != 0x6B && src != 0xF1) continue;
    int cs = k + 2 + len;
    if (cs >= kRxLen) continue;
    if (kChecksum(&kRxBuf[k - 3], cs - (k - 3)) != kRxBuf[cs]) continue;
    obdStore(pid, &kRxBuf[k + 2]);
    ok = true;
  }
  return ok;
}

static void kLoop() {
  if (kState == KS_OFF) return;
  kReadBytes();
  uint32_t now = millis(), dt = now - kT0;

  switch (kState) {
    case KS_OFF: break;

    case KS_IDLE:                                   // W5: barramento em repouso >= 300 ms
      if (dt >= 400) {
        bool fast = kProtoSel == KP_KWP_FAST || (kProtoSel == KP_AUTO && kTryFast);
        if (fast) { digitalWrite(PIN_K_TX, LOW); kSetState(KS_FAST_LOW); }
        else { kBit = -1; kSetState(KS_5BAUD); }
      }
      break;

    // ---------- init 5 baud: start + 0x33 (LSB primeiro) + stop, 200 ms por bit ----------
    case KS_5BAUD: {
      int bit = dt / 200;
      if (bit != kBit) {
        kBit = bit;
        if (bit == 0) digitalWrite(PIN_K_TX, LOW);                       // start
        else if (bit <= 8) digitalWrite(PIN_K_TX, (0x33 >> (bit - 1)) & 1);
        else {                                                           // stop = repouso
          digitalWrite(PIN_K_TX, HIGH);
          kUartBegin();            // ja escuta: 0x55 chega 60-300 ms apos o stop
          kSetState(KS_SYNC);
        }
      }
      break;
    }
    case KS_SYNC: {
      int p = -1;
      for (int i = 0; i < kRxLen; i++) if (kRxBuf[i] == 0x55) { p = i; break; }
      if (p >= 0 && kRxLen >= p + 3) {
        kKb1 = kRxBuf[p + 1]; kKb2 = kRxBuf[p + 2];
        kSetState(KS_KB2_ACK);
      } else if (dt > 200 + 300 + 100) {
        kInitFailed();
      }
      break;
    }
    case KS_KB2_ACK:                                // W4: 25-50 ms depois do KB2
      if (dt >= 30) {
        uint8_t inv = ~kKb2;
        kRxLen = 0;
        kEcho[0] = inv; kEchoN = 1;
        KSer.write(inv); kTxLast = now;
        kSetState(KS_WAIT_CC);
      }
      break;
    case KS_WAIT_CC: {
      bool got = false;
      for (int i = 0; i < kRxLen; i++) if (kRxBuf[i] == 0xCC) got = true;
      if (got) {
        kProtoActive = (kKb2 == 0x8F) ? KP_KWP_SLOW : KP_9141;
        if (kProtoSel == KP_9141 || kProtoSel == KP_KWP_SLOW) kProtoActive = kProtoSel;
        Serial.printf("Linha K: init 5 baud OK (KB1 %02X KB2 %02X) -> %s\n", kKb1, kKb2, K_PROTO_NAMES[kProtoActive]);
        kFails = 0; kLastRx = now;
        kSetState(KS_READY);
      } else if (dt > 150) {
        kInitFailed();
      }
      break;
    }

    // ---------- init rapido KWP2000: 25 ms em 0, 25 ms em 1, StartCommunication ----------
    case KS_FAST_LOW:
      if (dt >= 25) {
        digitalWrite(PIN_K_TX, HIGH);
        kUartBegin();             // a UART deixa o TX em repouso (1)
        kSetState(KS_FAST_HIGH);
      }
      break;
    case KS_FAST_HIGH:
      if (dt >= 25) {
        uint8_t q[] = {0xC1, 0x33, 0xF1, 0x81};
        kSend(q, sizeof(q), KS_FAST_RESP);
      }
      break;
    case KS_FAST_RESP: {
      bool done = kRxLen && now - kLastByte > K_GAP_MS;
      if (done) {
        bool ok = false;
        for (int i = 3; i < kRxLen; i++) if (kRxBuf[i] == 0xC1 && kRxBuf[i - 2] == 0xF1) ok = true;
        if (ok) {
          kProtoActive = KP_KWP_FAST;
          Serial.println("Linha K: init rapido KWP2000 OK");
          kFails = 0; kLastRx = now;
          kSetState(KS_READY);
        } else kInitFailed();
      } else if (!kRxLen && dt > 300) {
        kInitFailed();
      }
      break;
    }

    // ---------- comunicacao ----------
    case KS_READY:                                  // P3: espera antes do proximo pedido
      if (dt >= K_P3_MS) kRequestNext();
      break;
    case KS_SENDING:
      if (kTxPos < kTxLen && now - kTxLast >= K_P4_MS) {
        uint8_t b = kTxBuf[kTxPos++];
        if (kEchoN < (int)sizeof(kEcho)) kEcho[kEchoN++] = b;
        KSer.write(b);
        kTxLast = now;
      }
      if (kTxPos >= kTxLen) { kRxLen = 0; kSetState(kAfterSend); }
      break;
    case KS_WAIT_RESP: {
      bool done = kRxLen && now - kLastByte > K_GAP_MS;
      if (done) {
        if (kParseResponse()) { kFails = 0; kLastRx = now; }
        else kFails++;
        kSetState(KS_READY);
      } else if (!kRxLen && dt > K_P2_MS) {
        kTimeouts++;
        kFails++;
        kSetState(KS_READY);
      }
      // 3 pedidos sem resposta ou mais de 5 s sem dados (P3 max): refaz o init
      if (kState == KS_READY && (kFails >= 3 || now - kLastRx > 5000)) {
        Serial.println("Linha K: ECU parou de responder, reiniciando");
        kInitFailed();
      }
      break;
    }
    case KS_RETRY:
      if (dt >= 3000) kStartInit();
      break;
  }
}

static void kStart() { kFails = 0; kStartInit(); }
static void kStop() { kUartEnd(); kProtoActive = 0; kState = KS_OFF; }
static bool kLinkOk() { return kProtoActive && kLastRx && millis() - kLastRx < 2000; }
static bool kIniting() { return kState != KS_OFF && kState != KS_RETRY && !kProtoActive; }
static void kSetProto(int p) {
  kProtoSel = ((p % KP_COUNT) + KP_COUNT) % KP_COUNT;
  kTryFast = false;
  if (kState != KS_OFF) kStart();
}
static const char* kProtoText() { return kProtoActive ? K_PROTO_NAMES[kProtoActive] : K_PROTO_NAMES[kProtoSel]; }
#endif
