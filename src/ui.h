#pragma once
// =====================================================================
//  Interface touch - tela 2.8" ILI9341 320x240 + XPT2046 (TFT_eSPI)
//  Incluido por main.cpp depois das funcoes do simulador.
// =====================================================================
#include <TFT_eSPI.h>
#include <Preferences.h>

static TFT_eSPI tft;
static Preferences prefs;

// ---------- cores ----------
#define C_BG      TFT_BLACK
#define C_BTN     0x2124   // cinza escuro
#define C_BORDER  0x52AA
#define C_TXT     TFT_WHITE
#define C_DIM     0x9CD3
#define C_ACCENT  0xFD20   // laranja
#define C_ON      0x0560   // verde
#define C_OFF     0xA000   // vermelho

// ---------- widgets ----------
enum { K_BTN, K_VAL };
struct Widget {
  int16_t x, y, w, h;
  uint8_t kind;
  uint8_t font;
  bool repeat;                 // repete enquanto segura o dedo
  String (*text)();
  uint16_t (*color)();
  void (*action)();
  String cache;                // ultimo texto desenhado
  uint16_t ccache;             // ultima cor desenhada
};

// Paginas: MOTOR, SENSORES, AJUSTES, OBD (CAN / linha K), E/S (reles e potenciometros)
enum { PG_MOTOR, PG_SENS, PG_CFG,
#if ENABLE_OBD
       PG_OBD,
#endif
#if ENABLE_IO
       PG_IO,
#endif
       PG_COUNT };
#define TAB_W (320 / PG_COUNT)
#define TAB(n) ((n) * TAB_W)
static int page = 0;
static bool needFull = true;
static float accel = 1;        // multiplicador do passo ao segurar

static uint16_t cBtn() { return C_BTN; }
static uint16_t cAccent() { return C_ACCENT; }
static uint16_t cBg() { return C_BG; }
static String fmt(float v, int d) { return String(v, d); }

static void bump(float& v, float step, float lo, float hi, bool rebuild, bool rpm) {
  v = clampf(v + step * accel, lo, hi);
  applyChanges(rebuild, rpm);
}

static void setPage(int p) { if (p != page) { page = p; needFull = true; } }

// ---------- barra de abas (comum) ----------
#define TABW(n, label) {(int16_t)TAB(n), 0, (int16_t)(TAB_W - 1), 36, K_BTN, 2, false, []() -> String { return String(label); }, \
  []{ return (uint16_t)(page == n ? C_ACCENT : C_BTN); }, []{ setPage(n); }}
static Widget TABS[] = {
  TABW(PG_MOTOR, "MOTOR"),
  TABW(PG_SENS, "SENSOR"),
  TABW(PG_CFG, "AJUSTES"),
#if ENABLE_OBD
  TABW(PG_OBD, "OBD"),
#endif
#if ENABLE_IO
  TABW(PG_IO, "E/S"),
#endif
};

// ---------- pagina MOTOR ----------
static Widget P_MOTOR[] = {
  {4,   44, 210, 56, K_VAL, 7, false, []() -> String { return String((int)lroundf(S.rpm)); }, cBg, nullptr},
  {4,  102, 210, 16, K_VAL, 2, false, []() -> String { return String("RPM   roda ") + WHEELS[S.wheel].name + (S.sweep ? "   VARRENDO" : "") + (S.pots ? "   POT" : ""); }, cBg, nullptr},
  {220, 44, 96, 72, K_BTN, 4, false, []() -> String { return String(S.running ? "PARAR" : "LIGAR"); },
      []{ return (uint16_t)(S.running ? C_OFF : C_ON); }, []{ S.running = !S.running; applyChanges(false, true); }},
  {4,   124, 75, 48, K_BTN, 4, true, []() -> String { return String("-1000"); }, cBtn, []{ S.sweep = false; bump(S.rpm, -1000, 0, 12000, false, true); }},
  {83,  124, 75, 48, K_BTN, 4, true, []() -> String { return String("-100"); },  cBtn, []{ S.sweep = false; bump(S.rpm, -100, 0, 12000, false, true); }},
  {162, 124, 75, 48, K_BTN, 4, true, []() -> String { return String("+100"); },  cBtn, []{ S.sweep = false; bump(S.rpm, 100, 0, 12000, false, true); }},
  {241, 124, 75, 48, K_BTN, 4, true, []() -> String { return String("+1000"); }, cBtn, []{ S.sweep = false; bump(S.rpm, 1000, 0, 12000, false, true); }},
  {4,   178, 154, 58, K_BTN, 4, false, []() -> String { return String("RODA ") + WHEELS[S.wheel].name; }, cBtn,
      []{ S.wheel = (S.wheel + 1) % NUM_WHEELS; applyChanges(true, true); }},
  {162, 178, 154, 58, K_BTN, 4, false, []() -> String { return String(S.sweep ? "VARRER: ON" : "VARRER: OFF"); },
      []{ return (uint16_t)(S.sweep ? C_ON : C_BTN); }, []{ S.sweep = !S.sweep; }},
};

// ---------- pagina SENSORES ----------
// Cada linha: [-]  valor / tensao  [+]
#define ROW(y, txtFn, minusFn, plusFn) \
  {4,   y, 54, 44, K_BTN, 4, true, []() -> String { return String("-"); }, cBtn, minusFn}, \
  {62,  y, 196, 44, K_VAL, 2, false, txtFn, cBg, nullptr}, \
  {262, y, 54, 44, K_BTN, 4, true, []() -> String { return String("+"); }, cBtn, plusFn}

static Widget P_SENS[] = {
  ROW(42,  []() -> String { return "TPS  " + fmt(S.tpsPct, 0) + " %   (" + fmt(tpsVolts(), 2) + " V)"; },
           []{ bump(S.tpsPct, -1, 0, 100, false, false); }, []{ bump(S.tpsPct, 1, 0, 100, false, false); }),
  ROW(91,  []() -> String { return "MAP  " + fmt(S.mapKpa, 0) + " kPa   (" + fmt(mapVolts(), 2) + " V)"; },
           []{ bump(S.mapKpa, -1, 10, 300, false, false); }, []{ bump(S.mapKpa, 1, 10, 300, false, false); }),
  ROW(140, []() -> String { return "TEMP  " + fmt(S.cltC, 0) + " C   (" + fmt(cltVolts(), 2) + " V)"; },
           []{ bump(S.cltC, -1, -40, 150, false, false); }, []{ bump(S.cltC, 1, -40, 150, false, false); }),
  // sonda: [-] valor [+] [OSC]
  {4,   189, 54, 47, K_BTN, 4, true, []() -> String { return String("-"); }, cBtn, []{ S.o2Osc = false; bump(S.o2mV, -10, 0, 1000, false, false); }},
  {62,  189, 134, 47, K_VAL, 2, false, []() -> String { return String("SONDA ") + (S.o2Osc ? "OSC " : "") + fmt(o2Volts() * 1000, 0) + " mV"; }, cBg, nullptr},
  {200, 189, 54, 47, K_BTN, 4, true, []() -> String { return String("+"); }, cBtn, []{ S.o2Osc = false; bump(S.o2mV, 10, 0, 1000, false, false); }},
  {258, 189, 58, 47, K_BTN, 2, false, []() -> String { return String("OSC"); }, []{ return (uint16_t)(S.o2Osc ? C_ON : C_BTN); }, []{ S.o2Osc = !S.o2Osc; }},
};

// ---------- pagina AJUSTES ----------
static void runCalibration();
static Widget P_CFG[] = {
  {4,   42, 101, 36, K_BTN, 2, false, []() -> String { return String(S.camOn ? "FASE: ON" : "FASE: OFF"); },
      []{ return (uint16_t)(S.camOn ? C_ON : C_BTN); }, []{ S.camOn = !S.camOn; applyChanges(true, false); }},
  {109, 42, 101, 36, K_BTN, 2, false, []() -> String { return String("INV CKP"); },
      []{ return (uint16_t)(S.invertCkp ? C_ON : C_BTN); }, []{ S.invertCkp = !S.invertCkp; applyChanges(true, false); }},
  {214, 42, 102, 36, K_BTN, 2, false, []() -> String { return String("INV CMP"); },
      []{ return (uint16_t)(S.invertCmp ? C_ON : C_BTN); }, []{ S.invertCmp = !S.invertCmp; applyChanges(true, false); }},
  ROW(82,  []() -> String { return "Fase em " + fmt(S.camPos, 0) + " graus"; },
           []{ bump(S.camPos, -6, 0, 714, true, false); }, []{ bump(S.camPos, 6, 0, 714, true, false); }),
  ROW(128, []() -> String { return "Varrer min " + fmt(S.sweepMin, 0) + " rpm"; },
           []{ bump(S.sweepMin, -100, 100, 12000, false, false); }, []{ bump(S.sweepMin, 100, 100, 12000, false, false); }),
  ROW(174, []() -> String { return "Varrer max " + fmt(S.sweepMax, 0) + " rpm"; },
           []{ bump(S.sweepMax, -100, 100, 12000, false, false); }, []{ bump(S.sweepMax, 100, 100, 12000, false, false); }),
  {4,  222, 210, 18, K_VAL, 1, false, []() -> String {
#if ENABLE_WEB
      return String("Wi-Fi " WIFI_AP_SSID "  http://192.168.4.1");
#else
      return String("Painel web desligado");
#endif
    }, cBg, nullptr},
  {218, 220, 98, 20, K_BTN, 1, false, []() -> String { return String("CALIBRAR TOQUE"); }, cBtn, []{ runCalibration(); }},
};

// ---------- pagina OBD: valor simulado x valor que a ECU informa (CAN ou linha K) ----------
#if ENABLE_OBD
static uint16_t cEcu(int i) { return obdFresh(i) ? (uint16_t)TFT_GREEN : (uint16_t)C_DIM; }
#define CROW(y, label, simFn, idx, dec) \
  {4,   y, 70,  26, K_VAL, 4, false, []() -> String { return String(label); }, cBg, nullptr}, \
  {78,  y, 116, 26, K_VAL, 4, false, simFn, cBg, nullptr}, \
  {198, y, 118, 26, K_VAL, 4, false, []() -> String { return obdText(idx, dec); }, []{ return cEcu(idx); }, nullptr}

static Widget P_CAN[] = {
  {78,  40, 116, 20, K_VAL, 2, false, []() -> String { return String("SIMULADO"); }, []{ return (uint16_t)C_DIM; }, nullptr},
  {198, 40, 118, 20, K_VAL, 2, false, []() -> String { return String("LIDO NA ECU"); }, []{ return (uint16_t)C_DIM; }, nullptr},
  CROW(62,  "RPM",  []() -> String { return S.running ? fmt(S.rpm, 0) : String("0"); }, OBD_RPM, 0),
  CROW(88,  "TPS",  []() -> String { return fmt(S.tpsPct, 0); }, OBD_TPS, 0),
  CROW(114, "MAP",  []() -> String { return fmt(S.mapKpa, 0); }, OBD_MAP, 0),
  CROW(140, "TEMP", []() -> String { return fmt(S.cltC, 0); }, OBD_CLT, 0),
  CROW(166, "O2",   []() -> String { return fmt(o2Volts() * 1000, 0); }, OBD_O2, 0),
  // [liga/desliga] [barramento CAN/K] [velocidade CAN ou protocolo K] estado
  {4,   198, 62, 40, K_BTN, 2, false, []() -> String { return String(obdOn ? "ON" : "OFF"); },
      []{ return (uint16_t)(obdOn ? C_ON : C_BTN); }, []{ obdSetEnabled(!obdOn); }},
  {70,  198, 70, 40, K_BTN, 2, false, []() -> String { return String(obdBus == BUS_K ? "LINHA K" : "CAN"); }, cBtn,
      []{ obdSetBus(obdBus == BUS_K ? BUS_CAN : BUS_K); }},
  {144, 198, 82, 40, K_BTN, 2, false, []() -> String { return obdOptText(); }, cBtn, []{ obdNextOpt(); }},
  {230, 198, 86, 40, K_VAL, 2, false, []() -> String { return obdStatus(); },
    []{ return (uint16_t)(obdLinkOk() ? TFT_GREEN : (obdOn ? C_OFF : C_DIM)); }, nullptr},
};
#endif

// ---------- pagina E/S: reles e potenciometros ----------
#if ENABLE_IO
static Widget P_IO[] = {
#if ENABLE_RELAYS
  {4,   44, 154, 60, K_BTN, 2, false, []() -> String { return String(S.relay15 ? "POS-CHAVE 15: ON" : "POS-CHAVE 15: OFF"); },
      []{ return (uint16_t)(S.relay15 ? C_ON : C_BTN); }, []{ S.relay15 = !S.relay15; applyRelays(); }},
  {162, 44, 154, 60, K_BTN, 2, false, []() -> String { return String(S.relayAux ? "AUX: ON" : "AUX: OFF"); },
      []{ return (uint16_t)(S.relayAux ? C_ON : C_BTN); }, []{ S.relayAux = !S.relayAux; applyRelays(); }},
#endif
#if ENABLE_POTS
  {4,  112, 154, 50, K_BTN, 2, false, []() -> String { return String(S.pots ? "POTENCIOM.: ON" : "POTENCIOM.: OFF"); },
      []{ return (uint16_t)(S.pots ? C_ON : C_BTN); }, []{ S.pots = !S.pots; applyChanges(false, true); }},
  {162, 112, 154, 50, K_VAL, 1, false, []() -> String {
      return String(S.pots ? "RPM, TPS e MAP pelos botoes" : "Valores pela tela / web"); }, []{ return (uint16_t)C_DIM; }, nullptr},
  {4,  172, 312, 26, K_VAL, 2, false, []() -> String {
      return "POT  RPM " + fmt(potRpm(), 0) + "   TPS " + fmt(potTps(), 1) + " %   MAP " + fmt(potMap(), 0) + " kPa"; }, cBg, nullptr},
#endif
  {4,  208, 312, 26, K_VAL, 1, false, []() -> String { return String("K1 = borne 15 (+12 V)   K2 = borne NA/C/NF"); }, []{ return (uint16_t)C_DIM; }, nullptr},
};
#endif

struct Page { Widget* w; int n; };
static Page PAGES[] = {
  {P_MOTOR, sizeof(P_MOTOR) / sizeof(Widget)},
  {P_SENS,  sizeof(P_SENS) / sizeof(Widget)},
  {P_CFG,   sizeof(P_CFG) / sizeof(Widget)},
#if ENABLE_OBD
  {P_CAN,   sizeof(P_CAN) / sizeof(Widget)},
#endif
#if ENABLE_IO
  {P_IO,    sizeof(P_IO) / sizeof(Widget)},
#endif
};

// ---------- desenho ----------
static void drawWidget(Widget& w, bool force, bool pressed = false) {
  String t = w.text();
  uint16_t c = pressed ? C_ACCENT : w.color();
  if (!force && t == w.cache && c == w.ccache) return;
  w.cache = t; w.ccache = c;
  if (w.kind == K_BTN) {
    tft.fillRoundRect(w.x, w.y, w.w, w.h, 6, c);
    tft.drawRoundRect(w.x, w.y, w.w, w.h, 6, C_BORDER);
    tft.setTextColor(C_TXT, c);
  } else {
    tft.fillRect(w.x, w.y, w.w, w.h, C_BG);
    tft.setTextColor(w.font == 7 ? C_ACCENT : (c == C_BG ? C_TXT : c), C_BG);
  }
  tft.setTextDatum(MC_DATUM);
  tft.drawString(t, w.x + w.w / 2, w.y + w.h / 2 + 1, w.font);
}

static void drawAll(bool force) {
  if (force) tft.fillScreen(C_BG);
  for (auto& w : TABS) drawWidget(w, force);
  Page& p = PAGES[page];
  for (int i = 0; i < p.n; i++) drawWidget(p.w[i], force);
}

// ---------- calibracao do toque ----------
static void runCalibration() {
  uint16_t cal[5];
  // para o motor antes: a gravacao na flash pausa o cache e pode travar a interrupcao
  S.running = false; S.sweep = false;
  applyChanges(false, true);
  tft.fillScreen(C_BG);
  tft.setTextDatum(MC_DATUM);
  tft.setTextColor(C_TXT, C_BG);
  tft.drawString("Toque nas pontas das setas", 160, 110, 2);
  tft.calibrateTouch(cal, C_ACCENT, C_BG, 15);
  tft.setTouch(cal);
  prefs.putBytes("cal", cal, sizeof(cal));
  needFull = true;
}

// ---------- API usada por main.cpp ----------
static void uiBegin() {
  tft.init();
  tft.setRotation(1);   // paisagem 320x240
  prefs.begin("ecusim", false);
  uint16_t cal[5];
  bool haveCal = prefs.getBytes("cal", cal, sizeof(cal)) == sizeof(cal);
  if (haveCal) tft.setTouch(cal);
  // Sem calibracao salva, ou tela tocada ao ligar -> calibrar
  uint16_t tx, ty;
  if (!haveCal || (tft.getTouchRaw(&tx, &ty) && tft.getTouchRawZ() > 600)) runCalibration();
  needFull = true;
}

static Widget* findHit(int16_t x, int16_t y) {
  for (auto& w : TABS)
    if (w.kind == K_BTN && x >= w.x && x < w.x + w.w && y >= w.y && y < w.y + w.h) return &w;
  Page& p = PAGES[page];
  for (int i = 0; i < p.n; i++) {
    Widget& w = p.w[i];
    if (w.kind == K_BTN && x >= w.x && x < w.x + w.w && y >= w.y && y < w.y + w.h) return &w;
  }
  return nullptr;
}

static void uiLoop() {
  static uint32_t lastPoll = 0, lastRefresh = 0, pressStart = 0, lastRepeat = 0;
  static Widget* held = nullptr;
  uint32_t now = millis();

  if (now - lastPoll >= 30) {
    lastPoll = now;
    uint16_t x, y;
    bool touched = tft.getTouch(&x, &y);
    if (touched && !held) {
      Widget* w = findHit(x, y);
      if (w) {
        held = w; pressStart = lastRepeat = now; accel = 1;
        drawWidget(*w, true, true);
        w->action();
      }
    } else if (touched && held) {
      // auto-repeticao: comeca em 400 ms, acelera depois de 2 s
      if (held->repeat && now - pressStart > 400 && now - lastRepeat > 90) {
        lastRepeat = now;
        accel = (now - pressStart > 2000) ? 10 : 1;
        held->action();
      }
    } else if (!touched && held) {
      Widget* w = held; held = nullptr; accel = 1;
      if (!needFull) drawWidget(*w, true);
    }
  }

  if (needFull) { needFull = false; drawAll(true); lastRefresh = now; }
  else if (now - lastRefresh >= 100) { lastRefresh = now; drawAll(false); }
}
