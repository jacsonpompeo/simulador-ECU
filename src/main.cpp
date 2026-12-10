// =====================================================================
//  Simulador de sinais para teste de ECU - ESP32 + tela touch (+ web)
//  - Roda fonica (CKP) 60-2 / 36-1 + sensor de fase (CMP)
//  - TPS, MAP, temperatura (CLT) e sonda lambda (O2)
//  - Scanner OBD-II por CAN ou linha K (ISO 9141-2 / KWP2000)
// =====================================================================
#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <math.h>
#include "soc/gpio_reg.h"
#include "config.h"
#if ENABLE_WEB
#include "web_page.h"
#endif

#ifndef ESP_ARDUINO_VERSION_MAJOR
#define ESP_ARDUINO_VERSION_MAJOR 2
#endif

// ------------------------- Estado / configuracao ----------------------
struct WheelType { const char* name; uint8_t teeth; uint8_t missing; };
static const WheelType WHEELS[] = {
  {"60-2", 60, 2},
  {"36-1", 36, 1},
};
static const int NUM_WHEELS = sizeof(WHEELS) / sizeof(WHEELS[0]);

struct Settings {
  bool     running   = false;
  float    rpm       = 900;
  int      wheel     = 0;       // indice em WHEELS
  bool     invertCkp = false;
  bool     invertCmp = false;
  bool     camOn     = true;
  float    camPos    = 0;       // graus de virabrequim (0-719) apos o 1o dente pos-falha
  float    camWidth  = 30;      // largura do pulso de fase (graus de virabrequim)
  // varredura de rotacao
  bool     sweep     = false;
  float    sweepMin  = 800;
  float    sweepMax  = 6000;
  float    sweepRate = 1000;    // rpm por segundo
  // sensores
  float    tpsPct    = 0;
  float    mapKpa    = 35;
  float    cltC      = 85;
  float    o2mV      = 450;
  bool     o2Osc     = false;   // oscila rico/pobre
  float    o2Hz      = 1.0;
};
static Settings S;
static float sweepDir = 1;

// ------------------------- Gerador da roda fonica ---------------------
// Um ciclo completo = 720 graus (2 voltas). Cada dente = 2 meios-passos
// (nivel alto / nivel baixo). Bit0 = CKP, bit1 = CMP.
static const int MAX_STEPS = 60 * 2 * 2;
static uint8_t patBuf[2][MAX_STEPS];
static volatile uint8_t* patActive = patBuf[0];
static volatile uint16_t patLen = 0;
static int patWhich = 0;

static volatile uint16_t stepIdx = 0;
static volatile uint32_t pendingTicks = 0;   // novo periodo pedido pelo loop
static volatile uint32_t revCount = 0;
static hw_timer_t* timer = nullptr;
static bool timerRunning = false;
static const uint32_t TIMER_HZ = 10000000;    // 0,1 us por tick

static const uint32_t MASK_CKP = 1UL << PIN_CKP;
static const uint32_t MASK_CMP = 1UL << PIN_CMP;

void IRAM_ATTR onTimer() {
  uint16_t i = stepIdx + 1;
  if (i >= patLen) i = 0;
  stepIdx = i;
  uint8_t v = patActive[i];
  uint32_t set = 0, clr = 0;
  if (v & 1) set |= MASK_CKP; else clr |= MASK_CKP;
  if (v & 2) set |= MASK_CMP; else clr |= MASK_CMP;
  REG_WRITE(GPIO_OUT_W1TS_REG, set);
  REG_WRITE(GPIO_OUT_W1TC_REG, clr);
  if (i == 0) revCount++;
  uint32_t p = pendingTicks;
  if (p) {
    pendingTicks = 0;
    // o contador acabou de recarregar em 0, entao trocar o alarme aqui e seguro
#if ESP_ARDUINO_VERSION_MAJOR >= 3
    timerAlarm(timer, p, true, 0);
#else
    timerAlarmWrite(timer, p, true);
#endif
  }
}

static void buildPattern() {
  const WheelType& w = WHEELS[S.wheel];
  const int steps = w.teeth * 4;               // 2 voltas * 2 meios-passos
  const float degPerStep = 720.0f / steps;
  uint8_t* buf = patBuf[patWhich ^ 1];
  float camEnd = S.camPos + S.camWidth;
  for (int s = 0; s < steps; s++) {
    int tooth = (s / 2) % w.teeth;             // dente dentro da volta
    bool present = tooth < (w.teeth - w.missing);
    bool high = present && (s % 2 == 0);       // dente = primeira metade
    float ang = s * degPerStep;
    bool cam = false;
    if (S.camOn) {
      cam = (ang >= S.camPos && ang < camEnd) || (ang + 720 >= S.camPos && ang + 720 < camEnd);
    }
    if (S.invertCkp) high = !high;
    if (S.invertCmp) cam = !cam;
    buf[s] = (high ? 1 : 0) | (cam ? 2 : 0);
  }
  portDISABLE_INTERRUPTS();
  patActive = buf;
  patLen = steps;
  if (stepIdx >= steps) stepIdx = 0;
  portENABLE_INTERRUPTS();
  patWhich ^= 1;
}

static uint32_t ticksForRpm(float rpm) {
  const WheelType& w = WHEELS[S.wheel];
  double stepsPerSec = rpm / 60.0 * w.teeth * 2.0;
  return (uint32_t)(TIMER_HZ / stepsPerSec);
}

static void applyRpm() {
  bool shouldRun = S.running && S.rpm >= 30;
  if (!shouldRun) {
    if (timerRunning) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
      timerStop(timer);
#else
      timerAlarmDisable(timer);
#endif
      timerRunning = false;
    }
    uint8_t idle = (S.invertCkp ? 1 : 0) | (S.invertCmp ? 2 : 0);
    digitalWrite(PIN_CKP, idle & 1);
    digitalWrite(PIN_CMP, (idle & 2) ? 1 : 0);
    return;
  }
  uint32_t t = ticksForRpm(S.rpm);
  if (!timerRunning) {
    timerWrite(timer, 0);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
    timerAlarm(timer, t, true, 0);
    timerStart(timer);
#else
    timerAlarmWrite(timer, t, true);
    timerAlarmEnable(timer);
#endif
    timerRunning = true;
  } else {
    pendingTicks = t;   // aplicado pela interrupcao, sem glitch
  }
}

// ------------------------- Saidas analogicas --------------------------
static const float VMAX_ESP = 3.3f;

#if ESP_ARDUINO_VERSION_MAJOR >= 3
static void pwmInit(int pin, int ch) { (void)ch; ledcAttach(pin, PWM_FREQ, PWM_BITS); }
static void pwmWriteCh(int pin, int ch, uint32_t d) { (void)ch; ledcWrite(pin, d); }
#else
static void pwmInit(int pin, int ch) { ledcSetup(ch, PWM_FREQ, PWM_BITS); ledcAttachPin(pin, ch); }
static void pwmWriteCh(int pin, int ch, uint32_t d) { (void)pin; ledcWrite(ch, d); }
#endif

static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

static void dacOut(int pin, float vTarget, float gain) {
  float v = clampf(vTarget / gain, 0, VMAX_ESP);
  dacWrite(pin, (uint8_t)lroundf(v / VMAX_ESP * 255.0f));
}
static void pwmOut(int pin, int ch, float vTarget, float gain) {
  const uint32_t maxd = (1UL << PWM_BITS) - 1;
  float v = clampf(vTarget / gain, 0, VMAX_ESP);
  pwmWriteCh(pin, ch, (uint32_t)lroundf(v / VMAX_ESP * maxd));
}

static float tpsVolts() { return TPS_V_0PCT + (TPS_V_100PCT - TPS_V_0PCT) * S.tpsPct / 100.0f; }
static float mapVolts() {
  return MAP_V_LOW + (S.mapKpa - MAP_KPA_LOW) * (MAP_V_HIGH - MAP_V_LOW) / (MAP_KPA_HIGH - MAP_KPA_LOW);
}
static float cltOhms() {
  float tk = S.cltC + 273.15f, t0 = CLT_T_REF + 273.15f;
  return CLT_R_REF * expf(CLT_BETA * (1.0f / tk - 1.0f / t0));
}
static float cltVolts() { float r = cltOhms(); return CLT_V_REF * r / (r + CLT_R_PULLUP); }
static float o2Now = 450;
static float o2Volts() { return o2Now / 1000.0f; }

static void updateAnalog() {
  if (S.o2Osc) {
    // onda quadrada rico (800 mV) / pobre (150 mV)
    float period = 1000.0f / max(0.1f, S.o2Hz);
    o2Now = (fmodf(millis(), period) < period / 2) ? 800 : 150;
  } else {
    o2Now = S.o2mV;
  }
  dacOut(PIN_TPS, tpsVolts(), GAIN_TPS);
  dacOut(PIN_MAP, mapVolts(), GAIN_MAP);
  pwmOut(PIN_CLT, 0, cltVolts(), GAIN_CLT);
  pwmOut(PIN_O2, 1, o2Volts(), GAIN_O2);
}

// Aplica mudancas feitas pela tela ou pela web
static void applyChanges(bool rebuild, bool rpmChange) {
  if (rebuild) buildPattern();
  if (rebuild || rpmChange) applyRpm();
  updateAnalog();
}

#include "obd.h"
#include "ui.h"

// ------------------------- Servidor web -------------------------------
#if ENABLE_WEB
WebServer server(80);

static String stateJson() {
  String j;
  j.reserve(700);
  j += "{\"running\":";  j += S.running ? "true" : "false";
  j += ",\"rpm\":";      j += String(S.rpm, 0);
  j += ",\"wheel\":";    j += S.wheel;
  j += ",\"wheels\":[";
  for (int i = 0; i < NUM_WHEELS; i++) { if (i) j += ","; j += "\""; j += WHEELS[i].name; j += "\""; }
  j += "]";
  j += ",\"invertCkp\":"; j += S.invertCkp ? "true" : "false";
  j += ",\"invertCmp\":"; j += S.invertCmp ? "true" : "false";
  j += ",\"camOn\":";     j += S.camOn ? "true" : "false";
  j += ",\"camPos\":";    j += (int)S.camPos;
  j += ",\"camWidth\":";  j += (int)S.camWidth;
  j += ",\"sweep\":";     j += S.sweep ? "true" : "false";
  j += ",\"sweepMin\":";  j += String(S.sweepMin, 0);
  j += ",\"sweepMax\":";  j += String(S.sweepMax, 0);
  j += ",\"sweepRate\":"; j += String(S.sweepRate, 0);
  j += ",\"tpsPct\":";    j += String(S.tpsPct, 1);
  j += ",\"mapKpa\":";    j += String(S.mapKpa, 1);
  j += ",\"cltC\":";      j += String(S.cltC, 1);
  j += ",\"o2mV\":";      j += String(S.o2mV, 0);
  j += ",\"o2Osc\":";     j += S.o2Osc ? "true" : "false";
  j += ",\"o2Hz\":";      j += String(S.o2Hz, 2);
  j += ",\"vTps\":";      j += String(tpsVolts(), 2);
  j += ",\"vMap\":";      j += String(mapVolts(), 2);
  j += ",\"vClt\":";      j += String(cltVolts(), 2);
  j += ",\"rClt\":";      j += String(cltOhms(), 0);
  j += ",\"vO2\":";       j += String(o2Volts(), 3);
  j += ",\"cycles\":";    j += revCount;
#if ENABLE_OBD
  uint32_t ctx, crx, cto;
  obdCounters(ctx, crx, cto);
  j += ",\"obd\":{\"on\":"; j += obdOn ? "true" : "false";
  j += ",\"bus\":\"";    j += obdBusName(); j += "\"";
  j += ",\"buses\":[";
#if ENABLE_CAN
  j += "\"CAN\"";
#endif
#if ENABLE_CAN && ENABLE_KLINE
  j += ",";
#endif
#if ENABLE_KLINE
  j += "\"K\"";
#endif
  j += "]";
#if ENABLE_CAN
  j += ",\"kbps\":";      j += canKbps;
#endif
#if ENABLE_KLINE
  j += ",\"kproto\":";    j += kProtoSel;
  j += ",\"kprotoName\":\""; j += kProtoText(); j += "\"";
#endif
  j += ",\"status\":\""; j += obdStatus(); j += "\"";
  j += ",\"link\":";      j += obdLinkOk() ? "true" : "false";
  j += ",\"tx\":";        j += ctx;
  j += ",\"rx\":";        j += crx;
  j += ",\"timeouts\":";  j += cto;
  j += ",\"pids\":{";
  for (int i = 0; i < NUM_OBD; i++) {
    if (i) j += ",";
    j += "\""; j += OBD[i].name; j += "\":";
    j += obdFresh(i) ? String(OBD[i].value, 2) : String("null");
  }
  j += "}}";
#endif
  j += "}";
  return j;
}

static bool argBool(const String& v) { return v == "1" || v == "true" || v == "on"; }

static void handleSet() {
  bool rebuild = false, rpmChange = false;
  for (int i = 0; i < server.args(); i++) {
    String k = server.argName(i), v = server.arg(i);
    if (k == "running")        { S.running = argBool(v); rpmChange = true; }
    else if (k == "rpm")       { S.rpm = clampf(v.toFloat(), 0, 12000); rpmChange = true; }
    else if (k == "wheel")     { int w = v.toInt(); if (w >= 0 && w < NUM_WHEELS) S.wheel = w; rebuild = rpmChange = true; }
    else if (k == "invertCkp") { S.invertCkp = argBool(v); rebuild = rpmChange = true; }
    else if (k == "invertCmp") { S.invertCmp = argBool(v); rebuild = rpmChange = true; }
    else if (k == "camOn")     { S.camOn = argBool(v); rebuild = true; }
    else if (k == "camPos")    { S.camPos = constrain(v.toInt(), 0, 719); rebuild = true; }
    else if (k == "camWidth")  { S.camWidth = constrain(v.toInt(), 1, 360); rebuild = true; }
    else if (k == "sweep")     { S.sweep = argBool(v); }
    else if (k == "sweepMin")  { S.sweepMin = clampf(v.toFloat(), 50, 12000); }
    else if (k == "sweepMax")  { S.sweepMax = clampf(v.toFloat(), 50, 12000); }
    else if (k == "sweepRate") { S.sweepRate = clampf(v.toFloat(), 10, 20000); }
    else if (k == "tpsPct")    { S.tpsPct = clampf(v.toFloat(), 0, 100); }
    else if (k == "mapKpa")    { S.mapKpa = clampf(v.toFloat(), 10, 300); }
    else if (k == "cltC")      { S.cltC = clampf(v.toFloat(), -40, 150); }
    else if (k == "o2mV")      { S.o2mV = clampf(v.toFloat(), 0, 1000); }
    else if (k == "o2Osc")     { S.o2Osc = argBool(v); }
    else if (k == "o2Hz")      { S.o2Hz = clampf(v.toFloat(), 0.1f, 10); }
#if ENABLE_OBD
    else if (k == "obdOn" || k == "canOn") { obdSetEnabled(argBool(v)); }
    else if (k == "obdBus")    { obdSetBus(v == "K" || v == "1"); }
#endif
#if ENABLE_CAN
    else if (k == "canKbps")   { canSetKbps(v.toInt()); }
#endif
#if ENABLE_KLINE
    else if (k == "kProto")    { kSetProto(v.toInt()); }
#endif
  }
  applyChanges(rebuild, rpmChange);
  server.send(200, "application/json", stateJson());
}

#endif  // ENABLE_WEB

// ------------------------- Setup / loop -------------------------------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_CKP, OUTPUT);
  pinMode(PIN_CMP, OUTPUT);
  pwmInit(PIN_CLT, 0);
  pwmInit(PIN_O2, 1);

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  timer = timerBegin(TIMER_HZ);
  timerAttachInterrupt(timer, &onTimer);
  timerStop(timer);
#else
  timer = timerBegin(0, 80000000 / TIMER_HZ, true);   // APB 80 MHz / 8 = 10 MHz
  timerAttachInterrupt(timer, &onTimer, true);
#endif

  buildPattern();
  applyRpm();
  updateAnalog();

  uiBegin();
#if ENABLE_OBD
  obdBegin();
#endif

#if ENABLE_WEB
  WiFi.mode(WIFI_AP);
  WiFi.softAP(WIFI_AP_SSID, WIFI_AP_PASS);
  WiFi.setSleep(false);
  Serial.printf("\nSimulador ECU pronto. Wi-Fi: %s  ->  http://%s\n",
                WIFI_AP_SSID, WiFi.softAPIP().toString().c_str());

  server.on("/", HTTP_GET, []() { server.send_P(200, "text/html", INDEX_HTML); });
  server.on("/api/state", HTTP_GET, []() { server.send(200, "application/json", stateJson()); });
  server.on("/api/set", HTTP_ANY, handleSet);
  server.onNotFound([]() { server.send(404, "text/plain", "nao encontrado"); });
  server.begin();
#endif
}

void loop() {
#if ENABLE_WEB
  server.handleClient();
#endif
  uiLoop();
#if ENABLE_OBD
  obdLoop();
#endif

  static uint32_t last = 0;
  uint32_t now = millis();
  if (now - last >= 20) {
    float dt = (now - last) / 1000.0f;
    last = now;
    if (S.sweep && S.running) {
      float lo = min(S.sweepMin, S.sweepMax), hi = max(S.sweepMin, S.sweepMax);
      S.rpm += sweepDir * S.sweepRate * dt;
      if (S.rpm >= hi) { S.rpm = hi; sweepDir = -1; }
      if (S.rpm <= lo) { S.rpm = lo; sweepDir = 1; }
      applyRpm();
    }
    updateAnalog();
  }
}
