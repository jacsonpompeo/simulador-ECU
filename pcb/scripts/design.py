"""Definição do circuito (fonte única para esquemático, PCB e BOM)."""

FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
FP_C = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
FP_CP63 = "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
FP_CP5 = "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"
FP_DZ = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
FP_D41 = "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal"
FP_TO92 = "Package_TO_SOT_THT:TO-92_Inline"
FP_H = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"

PROJECT = "ecu-simulador-pcb"

# ESP32 DevKit V1 (DOIT, 30 pinos). Pinos 1-15 = lado esquerdo (EN ... VIN),
# 16-30 = lado direito (D23 ... 3V3), vistos por cima com a USB para baixo.
ESP_LEFT = ["EN", "GPIO36/VP", "GPIO39/VN", "GPIO34", "GPIO35", "GPIO32", "GPIO33",
            "GPIO25/DAC1", "GPIO26/DAC2", "GPIO27", "GPIO14", "GPIO12", "GPIO13", "GND", "VIN"]
ESP_RIGHT = ["GPIO23", "GPIO22", "GPIO1/TX0", "GPIO3/RX0", "GPIO21", "GPIO19", "GPIO18",
             "GPIO5", "GPIO17/TX2", "GPIO16/RX2", "GPIO4", "GPIO2", "GPIO15", "GND", "3V3"]

esp_nets = {
    1: None, 2: "POT_TPS", 3: "POT_MAP", 4: "POT_RPM", 5: "K_RX", 6: "CAN_RX", 7: "O2_PWM",
    8: "TPS_DAC", 9: "MAP_DAC", 10: "CLT_PWM", 11: "RLAUX_IN", 12: "RL15_IN", 13: "K_TX",
    14: "GND", 15: "+5V",
    16: "SPI_MOSI", 17: "CAN_TX", 18: None, 19: None, 20: "TOUCH_CS", 21: "SPI_MISO",
    22: "SPI_SCK", 23: "IO5", 24: "CMP_GPIO", 25: "CKP_GPIO", 26: "TFT_RST", 27: "TFT_DC",
    28: "TFT_CS", 29: "GND", 30: "+3V3",
}

# (ref, lib_id, value, footprint, {pino: net}, unit, MPN/descrição, posição no esquemático)
P = []
def part(ref, lib, val, fp, pins, pos, unit=1, mpn="", desc=""):
    P.append(dict(ref=ref, lib=lib, val=val, fp=fp, pins=pins, pos=pos, unit=unit, mpn=mpn, desc=desc))

# ---------------- Alimentação ----------------
part("J1", "Connector:Screw_Terminal_01x02", "12V IN", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
     {1: "VIN_12V", 2: "GND"}, (40.64, 50.8), mpn="Borne KF301/MKDS 2 vias 5,08 mm")
part("D1", "Diode:1N5819", "1N5819", FP_D41, {1: "+12V", 2: "VIN_12V"}, (66.04, 50.8), mpn="1N5819", desc="Proteção contra inversão")
part("C1", "Device:C_Polarized", "100uF 25V", FP_CP63, {1: "+12V", 2: "GND"}, (88.9, 50.8), mpn="Eletrolítico 100 uF 25 V 6,3 mm")
part("C2", "Device:C", "100nF", FP_C, {1: "+12V", 2: "GND"}, (106.68, 50.8), mpn="Cerâmico 100 nF 50 V")
part("U1", "Regulator_Switching:R-78E5.0-1.0", "R-78E5.0-1.0", "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT",
     {1: "+12V", 2: "GND", 3: "+5V"}, (132.08, 50.8), mpn="RECOM R-78E5.0-1.0 (ou conversor 7805 chaveado compatível)")
part("C3", "Device:C_Polarized", "22uF 16V", FP_CP5, {1: "+5V", 2: "GND"}, (157.48, 50.8), mpn="Eletrolítico 22 uF 16 V 5 mm")
part("C4", "Device:C", "100nF", FP_C, {1: "+5V", 2: "GND"}, (175.26, 50.8), mpn="Cerâmico 100 nF 50 V")
part("R1", "Device:R", "2k2", FP_R, {1: "+5V", 2: "LED_A"}, (193.04, 50.8), mpn="Resistor 2,2 kΩ 1/4 W")
part("D2", "Device:LED", "LED verde", "LED_THT:LED_D3.0mm", {1: "GND", 2: "LED_A"}, (210.82, 50.8), mpn="LED 3 mm verde", desc="Indicador de 5 V")

# ---------------- ESP32 ----------------
part("A1", "ecu_sim:ESP32_DevKit_V1_30pin", "ESP32 DevKit V1 (30 pinos)", "ecu_sim:ESP32_DevKit_V1_30pin_Socket",
     esp_nets, (68.58, 142.24), mpn="ESP32 DevKit V1 DOIT 30 pinos + 2x barra fêmea 1x15")

# ---------------- Tela e expansão ----------------
part("J3", "Connector_Generic:Conn_01x14", "TFT 2.8 ILI9341+XPT2046", FP_H % 14,
     {1: "+3V3", 2: "GND", 3: "TFT_CS", 4: "TFT_RST", 5: "TFT_DC", 6: "SPI_MOSI", 7: "SPI_SCK",
      8: "+3V3", 9: "SPI_MISO", 10: "SPI_SCK", 11: "TOUCH_CS", 12: "SPI_MOSI", 13: "SPI_MISO", 14: None},
     (157.48, 132.08), mpn="Barra de pinos 1x14 macho 2,54 mm (cabo para a tela)")
part("J4", "Connector_Generic:Conn_01x10", "EXPANSAO", FP_H % 10,
     {1: "+3V3", 2: "GND", 3: "POT_RPM", 4: "K_RX", 5: "POT_TPS", 6: "POT_MAP", 7: "RLAUX_IN", 8: "RL15_IN", 9: "K_TX", 10: "IO5"},
     (203.2, 132.08), mpn="Barra de pinos 1x10 macho 2,54 mm")

# ---------------- CAN ----------------
part("U3", "Interface_CAN_LIN:SN65HVD230", "SN65HVD230", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {1: "CAN_TX", 2: "GND", 3: "+3V3", 4: "CAN_RX", 5: None, 6: "CANL", 7: "CANH", 8: "GND"},
     (259.08, 137.16), mpn="SN65HVD230DR (SOIC-8)")
part("C9", "Device:C", "100nF", FP_C, {1: "+3V3", 2: "GND"}, (287.02, 137.16), mpn="Cerâmico 100 nF 50 V")
part("R22", "Device:R", "120", FP_R, {1: "CANH", 2: "CAN_TERM"}, (304.8, 137.16), mpn="Resistor 120 Ω 1/4 W")
part("JP3", "Connector_Generic:Conn_01x02", "TERM 120R", FP_H % 2, {1: "CAN_TERM", 2: "CANL"}, (325.12, 137.16),
     mpn="Barra 1x2 + jumper", desc="Fechar para ligar a terminação de 120 Ω")

# ---------------- Linha K (ISO 9141-2 / KWP2000) ----------------
# L9637D alimentado em 3,3 V (VCC aceita 3 a 7 V): RX/TX ficam no nível do ESP32.
# LI (comparador da linha L) não é usado: ligado ao GND.
part("U4", "ecu_sim:L9637D", "L9637D", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {1: "K_RX", 2: None, 3: "+3V3", 4: "K_TX", 5: "GND", 6: "KLINE", 7: "+12V", 8: "GND"},
     (304.8, 180.34), mpn="STMicroelectronics L9637D013TR (SOIC-8)", desc="Transceptor da linha K (ISO 9141)")
part("C10", "Device:C", "100nF", FP_C, {1: "+3V3", 2: "GND"}, (327.66, 180.34), mpn="Cerâmico 100 nF 50 V")
part("C11", "Device:C", "100nF", FP_C, {1: "+12V", 2: "GND"}, (340.36, 180.34), mpn="Cerâmico 100 nF 50 V")
part("R23", "Device:R", "510", FP_R, {1: "+12V", 2: "K_PU"}, (355.6, 180.34), mpn="Resistor 510 Ω 0,6 W filme metálico",
     desc="Pull-up da linha K (lado do testador, ISO 9141)")
part("JP4", "Connector_Generic:Conn_01x02", "PULLUP K 510R", FP_H % 2, {1: "K_PU", 2: "KLINE"}, (373.38, 180.34),
     mpn="Barra 1x2 + jumper", desc="Fechar para ligar o pull-up de 510 Ω da linha K")

# ---------------- Relés (pós-chave 15 e saída auxiliar) ----------------
# Relé 12 V acionado por BC337; 10k base-GND mantém o relé desligado no boot
# (e o GPIO12 em nível baixo, como o ESP32 exige ao ligar).
def rele(k, q, rb, rpd, d, sig, coil, x, y, pins, mpn_note):
    part(f"R{rb}", "Device:R", "1k", FP_R, {1: f"{sig}_IN", 2: f"{sig}_B"}, (x, y), mpn="Resistor 1 kΩ 1/4 W")
    part(f"R{rpd}", "Device:R", "10k", FP_R, {1: f"{sig}_B", 2: "GND"}, (x + 15.24, y), mpn="Resistor 10 kΩ 1/4 W")
    part(q, "Transistor_BJT:BC337", "BC337", FP_TO92, {1: coil, 2: f"{sig}_B", 3: "GND"}, (x + 33.02, y), mpn="BC337-40")
    part(d, "Diode:1N4148", "1N4148", FP_DZ, {1: "+12V", 2: coil}, (x + 50.8, y), mpn="1N4148", desc="Diodo de roda livre da bobina")
    part(k, "Relay:SANYOU_SRD_Form_C", "SRD-12VDC-SL-C", "Relay_THT:Relay_SPDT_SANYOU_SRD_Series_Form_C",
         {2: "+12V", 5: coil, **pins}, (x + 76.2, y), mpn="Relé Songle SRD-12VDC-SL-C (12 V, 10 A)", desc=mpn_note)
rele("K1", "Q3", 24, 26, "D6", "RL15", "RL15_K", 292.1, 213.36, {1: "VIN_12V", 3: "OUT_15", 4: None},
     "Liga o +12 V da entrada no borne 15 (pós-chave da ECU)")
rele("K2", "Q4", 25, 27, "D7", "RLAUX", "RLAUX_K", 292.1, 236.22, {1: "AUX_C", 3: "AUX_NA", 4: "AUX_NF"},
     "Contato seco para carga auxiliar (bomba, ventoinha, lâmpada)")
part("J5", "Connector:Screw_Terminal_01x02", "15 / GND", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
     {1: "OUT_15", 2: "GND"}, (398.78, 213.36), mpn="Borne KF301/MKDS 2 vias 5,08 mm")
part("J6", "Connector:Screw_Terminal_01x03", "AUX NA/C/NF", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
     {1: "AUX_NA", 2: "AUX_C", 3: "AUX_NF"}, (398.78, 236.22), mpn="Borne KF301/MKDS 3 vias 5,08 mm")

# ---------------- Potenciômetros (controle físico de RPM, TPS e MAP) ----------------
for i, (rv, c, sig, lbl) in enumerate((("RV1", "C12", "POT_RPM", "RPM"), ("RV2", "C13", "POT_TPS", "TPS"), ("RV3", "C14", "POT_MAP", "MAP"))):
    x, y = 106.68, 124.46 + i * 22.86
    part(rv, "Device:R_Potentiometer", "10k " + lbl, "Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical",
         {1: "+3V3", 2: sig, 3: "GND"}, (x, y), mpn="Potenciômetro 10 kΩ linear Alps RK09K vertical (ou similar 9 mm)")
    part(c, "Device:C", "100nF", FP_C, {1: sig, 2: "GND"}, (x + 17.78, y), mpn="Cerâmico 100 nF 50 V")

# ---------------- Borne da ECU ----------------
part("J2", "Connector:Screw_Terminal_01x11", "ECU", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-11-5.08_1x11_P5.08mm_Horizontal",
     {1: "CANH", 2: "CANL", 3: "CKP", 4: "CMP", 5: "TPS", 6: "MAP", 7: "CLT", 8: "O2", 9: "GND", 10: "VIN_12V", 11: "KLINE"},
     (370.84, 139.7), mpn="Borne 11 vias 5,08 mm (ou KF301-2P/3P encaixados)")

# ---------------- CKP / CMP ----------------
def hall(n, ref0, sig, x, y, jp, q):
    part(f"R{ref0}", "Device:R", "1k", FP_R, {1: f"{sig}_GPIO", 2: f"{sig}_B"}, (x, y), mpn="Resistor 1 kΩ 1/4 W")
    part(f"R{ref0+1}", "Device:R", "10k", FP_R, {1: f"{sig}_B", 2: "GND"}, (x + 17.78, y), mpn="Resistor 10 kΩ 1/4 W")
    part(q, "Transistor_BJT:BC337", "BC337", FP_TO92, {1: sig, 2: f"{sig}_B", 3: "GND"}, (x + 38.1, y), mpn="BC337-40")
    part(f"R{ref0+2}", "Device:R", "1k", FP_R, {1: f"{sig}_PU", 2: sig}, (x + 58.42, y), mpn="Resistor 1 kΩ 1/4 W")
    part(jp, "Connector_Generic:Conn_01x03", f"PULLUP {sig} 5V/12V", FP_H % 3, {1: "+5V", 2: f"{sig}_PU", 3: "+12V"},
         (x + 83.82, y), mpn="Barra 1x3 + jumper", desc="Jumper 1-2 = pull-up 5 V, 2-3 = 12 V, sem jumper = sem pull-up")

hall(1, 2, "CKP", 30.48, 213.36, "JP1", "Q1")
hall(2, 5, "CMP", 30.48, 254.0, "JP2", "Q2")

# ---------------- Analógico (LM324) ----------------
OPA = "Amplifier_Operational:LM324"
FP_DIP = "Package_DIP:DIP-14_W7.62mm_Socket"
def amp(unit, pins_npo, sig, x, y, r0, dz, gain=True, rc=None):
    pp, pn, po = pins_npo
    inp = f"{sig}_IN" if rc else f"{sig}_DAC"
    fb = f"{sig}_FB" if gain else f"{sig}_AMP"
    part("U2", OPA, "LM324", FP_DIP, {pp: inp, pn: fb, po: f"{sig}_AMP"}, (x, y), unit=unit, mpn="LM324N (DIP-14) + soquete")
    r = r0
    if gain:
        part(f"R{r}", "Device:R", "10k", FP_R, {1: f"{sig}_AMP", 2: fb}, (x + 25.4, y), mpn="Resistor 10 kΩ 1/4 W"); r += 1
        part(f"R{r}", "Device:R", "20k", FP_R, {1: fb, 2: "GND"}, (x + 40.64, y), mpn="Resistor 20 kΩ 1/4 W (E24)"); r += 1
    part(f"R{r}", "Device:R", "100", FP_R, {1: f"{sig}_AMP", 2: sig}, (x + 55.88, y), mpn="Resistor 100 Ω 1/4 W"); r += 1
    if dz:
        part(dz, "Device:D_Zener", "5V1", FP_DZ, {1: sig, 2: "GND"}, (x + 71.12, y), mpn="BZX79-C5V1 / BZX55C5V1 (0,5 W)")
    return r

ax = 160.02
amp(1, (3, 2, 1), "TPS", ax, 198.12, 8, "D3")
amp(2, (5, 6, 7), "MAP", ax, 223.52, 11, "D4")
# CLT: filtro RC duplo antes do amplificador
part("R14", "Device:R", "10k", FP_R, {1: "CLT_PWM", 2: "CLT_F1"}, (ax - 63.5, 248.92), mpn="Resistor 10 kΩ 1/4 W")
part("C5", "Device:C", "1uF", FP_C, {1: "CLT_F1", 2: "GND"}, (ax - 48.26, 248.92), mpn="Cerâmico 1 uF 50 V (passo 5 mm)")
part("R15", "Device:R", "10k", FP_R, {1: "CLT_F1", 2: "CLT_IN"}, (ax - 33.02, 248.92), mpn="Resistor 10 kΩ 1/4 W")
part("C6", "Device:C", "1uF", FP_C, {1: "CLT_IN", 2: "GND"}, (ax - 17.78, 248.92), mpn="Cerâmico 1 uF 50 V (passo 5 mm)")
amp(3, (10, 9, 8), "CLT", ax, 248.92, 16, "D5", rc=True)
# O2: divisor + filtro + seguidor
part("R19", "Device:R", "22k", FP_R, {1: "O2_PWM", 2: "O2_IN"}, (ax - 63.5, 274.32), mpn="Resistor 22 kΩ 1/4 W")
part("R20", "Device:R", "10k", FP_R, {1: "O2_IN", 2: "GND"}, (ax - 48.26, 274.32), mpn="Resistor 10 kΩ 1/4 W")
part("C7", "Device:C", "4.7uF", FP_C, {1: "O2_IN", 2: "GND"}, (ax - 33.02, 274.32), mpn="Cerâmico 4,7 uF 25 V (passo 5 mm)")
amp(4, (12, 13, 14), "O2", ax, 274.32, 21, None, gain=False, rc=True)
part("U2", OPA, "LM324", FP_DIP, {4: "+12V", 11: "GND"}, (ax + 99.06, 198.12), unit=5)
part("C8", "Device:C", "100nF", FP_C, {1: "+12V", 2: "GND"}, (ax + 116.84, 198.12), mpn="Cerâmico 100 nF 50 V")

# ---------------- Mecânica ----------------
for i in range(4):
    part(f"H{i+1}", "Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {}, (279.4 + i * 12.7, 50.8))

# Faixa de cima da placa (v1.1): relés e potenciômetros. Coordenadas da placa (gen_pcb.py)
# continuam com a origem no canto da placa v1.0; a faixa nova fica em y negativo.
BOARD_TOP = -40.0

# PWR_FLAGs (refs gerados)
FLAGS = [("GND", (231.14, 50.8)), ("+12V", (243.84, 50.8)), ("VIN_12V", (256.54, 50.8))]

POWER_NETS = {"GND": "power:GND", "+12V": "power:+12V", "+5V": "power:+5V", "+3V3": "power:+3V3"}

TEXTS = [
    ("ALIMENTAÇÃO 12 V -> 5 V", (30.48, 30.48)),
    ("ESP32 DevKit V1 (30 pinos, soquete)", (30.48, 106.68)),
    ("TELA 2.8\" ILI9341 + TOUCH XPT2046 / EXPANSÃO", (139.7, 106.68)),
    ("CAN / OBD-II (SN65HVD230)", (238.76, 106.68)),
    ("BORNE DA ECU", (355.6, 106.68)),
    ("LINHA K / ISO 9141-2 e KWP2000 (L9637D) - pino 7 do OBD", (284.48, 160.02)),
    ("RELÉS: K1 = pós-chave (15) da ECU, K2 = saída auxiliar (contato seco)", (289.56, 196.85)),
    ("POTENCIÔMETROS (GPIO34/36/39)", (99.06, 110.49)),
    ("SAÍDAS CKP / CMP (coletor aberto, tipo Hall)", (20.32, 190.5)),
    ("SAÍDAS ANALÓGICAS 0-5 V (TPS, MAP, CLT) E SONDA 0-1 V (LM324 em 12 V)", (93.98, 186.69)),
    ("Ganho TPS/MAP/CLT = 1 + 10k/20k = 1,5   |   O2: divisor 22k/10k + seguidor", (93.98, 191.77)),
]
