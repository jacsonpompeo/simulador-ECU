#pragma once
// =====================================================================
//  OBD-II - tabela de PIDs (modo 01) comum ao CAN e a linha K.
//  O simulador atua como scanner: pede estes PIDs para a ECU e mostra
//  o valor lido ao lado do valor simulado.
// =====================================================================
#if ENABLE_OBD

struct ObdPid {
  uint8_t pid;
  uint8_t len;      // bytes de dados na resposta (A, B, ...)
  const char* name;
  const char* unit;
  float value;
  uint32_t stamp;   // millis() da ultima resposta (0 = nunca)
};
static ObdPid OBD[] = {
  {0x0C, 2, "RPM",   "rpm", 0, 0},
  {0x11, 1, "TPS",   "%",   0, 0},
  {0x0B, 1, "MAP",   "kPa", 0, 0},
  {0x05, 1, "TEMP",  "C",   0, 0},
  {0x14, 2, "SONDA", "mV",  0, 0},
  {0x42, 2, "BAT",   "V",   0, 0},
};
static const int NUM_OBD = sizeof(OBD) / sizeof(OBD[0]);
enum { OBD_RPM, OBD_TPS, OBD_MAP, OBD_CLT, OBD_O2, OBD_BAT };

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

// Guarda a resposta "41 PID A B ..." (d aponta para A). Retorna o indice ou -1.
static int obdStore(uint8_t pid, const uint8_t* d) {
  for (int i = 0; i < NUM_OBD; i++) {
    if (OBD[i].pid == pid) {
      OBD[i].value = obdDecode(pid, d);
      OBD[i].stamp = millis();
      return i;
    }
  }
  return -1;
}

static void obdClearValues() { for (int i = 0; i < NUM_OBD; i++) OBD[i].stamp = 0; }
static bool obdFresh(int i) { return OBD[i].stamp && millis() - OBD[i].stamp < 2000; }
static String obdText(int i, int dec) { return obdFresh(i) ? String(OBD[i].value, dec) : String("--"); }

#endif
