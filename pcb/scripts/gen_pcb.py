"""Cria a placa (posicionamento, nets, contorno, textos). Rodar com /usr/bin/python3 (pcbnew)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
import design as D
from sexp import parse, find, findall

OUT = sys.argv[1]
NETFILE = sys.argv[2]
OX, OY = 100.0, 50.0
W, H = 110.0, 80.0
FPDIR = "/usr/share/kicad/footprints"

def mm(v): return pcbnew.FromMM(v)
def pt(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

# ---------- posicionamento: ref -> (x, y, rotação) em mm, origem no canto sup. esq. da placa ----------
V = 90  # vertical (pad 2 acima do pad 1)
PL = {
    "H1": (3.5, D.BOARD_TOP + 3.5, 0), "H2": (106.5, D.BOARD_TOP + 3.5, 0), "H3": (3.5, 76.5, 0), "H4": (106.5, 76.5, 0),
    "A1": (9.0, 39.4, 0),
    "J3": (12.0, 4.5, 90), "J4": (52.0, 4.5, 90),
    "J2": (48.0, 75.0, 0), "J1": (105.2, 62.0, 90),
    # alimentação
    "U1": (86.0, 20.0, 0), "D1": (86.0, 50.0, 0),
    "C1": (88.0, 42.0, 0), "C2": (95.0, 42.0, 0),
    "C3": (88.0, 30.0, 0), "C4": (94.0, 30.0, V),
    "R1": (100.5, 30.0, V), "D2": (105.0, 22.0, V),
    # analógico
    "U2": (64.0, 22.0, 0), "C8": (64.5, 15.5, 0),
    "R14": (38.5, 17.62, V), "C5": (42.0, 17.62, V), "R15": (45.5, 17.62, V), "C6": (49.0, 17.62, V),
    "R19": (52.5, 17.62, V), "R20": (56.0, 17.62, V), "C7": (59.5, 17.62, V),
    "R9": (55.0, 29.62, V), "R8": (58.5, 29.62, V),
    "R12": (55.0, 41.0, V), "R11": (58.5, 41.0, V),
    "R17": (80.0, 29.62, V), "R16": (76.5, 29.62, V),
    "D3": (68.32, 56.62, V), "D4": (73.4, 56.62, V), "D5": (78.48, 56.62, V),
    "R10": (68.32, 66.62, V), "R13": (73.4, 66.62, V), "R18": (78.48, 66.62, V), "R21": (83.56, 66.62, V),
    # CKP / CMP
    "R2": (47.0, 56.62, V), "R3": (50.0, 56.62, V), "Q1": (53.0, 53.0, 0), "R4": (59.0, 56.62, V), "JP1": (62.5, 50.0, 0),
    "R5": (47.0, 66.62, V), "R6": (50.0, 66.62, V), "Q2": (53.0, 63.0, 0), "R7": (59.0, 66.62, V), "JP2": (62.5, 60.0, 0),
    # CAN
    "U3": (40.5, 50.0, 0), "C9": (37.5, 57.5, 0), "R22": (39.0, 69.0, V), "JP3": (42.5, 62.0, 0),
    # linha K
    "U4": (91.0, 60.0, 0), "C10": (86.5, 55.0, 0), "C11": (86.5, 64.5, 0), "R23": (97.9, 63.62, V), "JP4": (94.5, 64.5, 0),
    # faixa de cima (y negativo): potenciômetros e relés
    "RV1": (7.5, -28.0, 0), "RV2": (22.5, -28.0, 0), "RV3": (37.5, -28.0, 0),
    "C12": (7.5, -14.0, 0), "C13": (22.5, -14.0, 0), "C14": (37.5, -14.0, 0),
    "J5": (67.0, -34.4, 180), "J6": (95.0, -34.4, 180),
    "R24": (52.5, -25.0, 0), "R26": (52.5, -21.0, 0), "Q3": (64.0, -24.0, 0), "D6": (67.5, -20.5, 0), "K1": (59.0, -10.0, 0),
    "R25": (77.5, -25.0, 0), "R27": (77.5, -21.0, 0), "Q4": (89.0, -24.0, 0), "D7": (92.5, -20.5, 0), "K2": (83.0, -10.0, 0),
}

# ---------- netlist ----------
t = parse(open(NETFILE).read())[0]
comps = {}
for c in findall(find(t, "components"), "comp"):
    ref = find(c, "ref")[1]
    comps[ref] = dict(fp=find(c, "footprint")[1], val=find(c, "value")[1], uuid=find(c, "tstamps")[1])
padnet = {}
netnames = []
for n in findall(find(t, "nets"), "net"):
    name = find(n, "name")[1]
    name = name.lstrip("/")
    if name.startswith("unconnected-"):
        continue
    netnames.append(name)
    for nd in findall(n, "node"):
        padnet[(find(nd, "ref")[1], find(nd, "pin")[1])] = name

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
nets = {}
for name in netnames:
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni

for ref, c in comps.items():
    lib, fpname = c["fp"].split(":")
    path = os.path.join(OUT, "lib", "ecu_sim.pretty") if lib == "ecu_sim" else os.path.join(FPDIR, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, fpname)
    fp.SetFPID(pcbnew.LIB_ID(lib, fpname))
    fp.SetReference(ref)
    fp.SetValue(c["val"])
    fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
    x, y, r = PL[ref]
    board.Add(fp)
    fp.SetPosition(pt(x, y))
    fp.SetOrientationDegrees(r)
    for pad in fp.Pads():
        key = (ref, pad.GetNumber())
        if key in padnet:
            pad.SetNet(nets[padnet[key]])
    # referência pequena
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.9), mm(0.9)))
    fp.Reference().SetTextThickness(mm(0.15))
    fp.Value().SetVisible(False)
    if r == V and ref[0] in "RCD" and not ref.startswith("D2"):
        pads = list(fp.Pads())
        cx = sum(p.GetPosition().x for p in pads) // len(pads)
        cy = sum(p.GetPosition().y for p in pads) // len(pads)
        fp.Reference().SetPosition(pcbnew.VECTOR2I(cx, cy))
        fp.Reference().SetTextAngleDegrees(90)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        fp.Reference().SetTextThickness(mm(0.12))

for ref in ("JP1", "JP2", "JP3", "JP4", "K1", "K2"):
    board.FindFootprintByReference(ref).Reference().SetVisible(False)
for pad in board.FindFootprintByReference("J3").Pads():
    if pad.GetNumber() == "2":
        pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
missing = set(comps) - set(PL)
if missing:
    print("SEM POSIÇÃO:", missing)

# ---------- contorno com cantos arredondados ----------
R = 3.0
def seg(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1, y1)); s.SetEnd(pt(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)
def arc(cx, cy, sx, sy, ang):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(pt(cx, cy)); s.SetStart(pt(sx, sy)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)
T = D.BOARD_TOP
seg(R, T, W - R, T); seg(W, T + R, W, H - R); seg(W - R, H, R, H); seg(0, H - R, 0, T + R)
arc(R, T + R, 0, T + R, 90); arc(W - R, T + R, W - R, T, 90); arc(W - R, H - R, W, H - R, 90); arc(R, H - R, R, H, 90)

# ---------- textos de serigrafia ----------
def txt(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False, just=0):
    tt = pcbnew.PCB_TEXT(board)
    tt.SetText(s); tt.SetPosition(pt(x, y)); tt.SetLayer(layer)
    tt.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); tt.SetTextThickness(mm(size * 0.15 if not bold else size * 0.2))
    tt.SetTextAngleDegrees(rot)
    if just < 0: tt.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if just > 0: tt.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if layer == pcbnew.B_SilkS: tt.SetMirrored(True)
    board.Add(tt)

ecu = ["CANH", "CANL", "CKP", "CMP", "TPS", "MAP", "CLT", "O2", "GND", "+12V", "K"]
for i, n in enumerate(ecu):
    txt(n, 48.0 + i * 5.08, 68.6, 0.8)
txt("ECU", 44.2, 75.0, 1.0, rot=90)
txt("+12V", 101.0, 66.4, 0.8); txt("GND", 101.0, 53.0, 0.8)
txt("12V IN", 104.6, 51.2, 0.8)
tft = ["VCC", "GND", "CS", "RST", "DC", "MOSI", "SCK", "LED", "MISO", "TCLK", "TCS", "TDIN", "TDO", "IRQ"]
for i, n in enumerate(tft):
    txt(n, 12.0 + i * 2.54, 7.0, 0.8, rot=90, just=1)
txt("TELA 2.8\" ILI9341 / XPT2046", 28.5, 1.6, 0.8)
exp = ["3V3", "GND", "34", "KRX", "36", "39", "14", "12", "KTX", "5"]
for i, n in enumerate(exp):
    txt(n, 52.0 + i * 2.54, 7.9, 0.8, rot=90, just=1)
txt("EXPANSAO", 63.5, 1.6, 0.8)
txt("5V", 64.0, 50.0, 0.8, just=-1); txt("12V", 64.0, 55.08, 0.8, just=-1); txt("JP1 CKP", 62.5, 47.6, 0.8)
txt("5V", 64.0, 60.0, 0.8, just=-1); txt("12V", 64.0, 65.08, 0.8, just=-1); txt("JP2 CMP", 62.5, 57.6, 0.8)
txt("TERM", 42.5, 67.4, 0.8); txt("JP3 120R", 45.0, 63.3, 0.8, rot=90)
txt("JP4 K", 92.85, 65.8, 0.8, rot=90)
for x, n in ((7.5, "RPM"), (22.5, "TPS"), (37.5, "MAP")):
    txt(n, x + 6.0, -17.2, 1.0, bold=True)
txt("POTENCIOMETROS", 28.0, -37.6, 1.0)
txt("15", 67.0, -30.4, 0.9); txt("GND", 61.92, -30.4, 0.9)
txt("NA", 95.0, -30.4, 0.9); txt("C", 89.92, -30.4, 0.9); txt("NF", 84.84, -30.4, 0.9)
txt("K1 POS-CHAVE", 68.0, -1.2, 0.9); txt("K2 AUX", 92.0, -1.2, 0.9)
txt("SIMULADOR DE ECU ESP32", 90.5, 4.2, 1.2, bold=True)
txt("v1.1  2026-12", 90.5, 6.4, 0.8)
txt("Teste as saidas com multimetro antes de ligar na ECU", 72.0, 46.4, 0.8, layer=pcbnew.B_SilkS)
txt("SIMULADOR DE ECU ESP32 v1.1", 72.0, 41.8, 1.0, layer=pcbnew.B_SilkS)
txt("CERN-OHL-P v2", 72.0, 44.0, 0.8, layer=pcbnew.B_SilkS)

# ---------- regras (JLCPCB/PCBWay: folga 0,2 mm, trilha mín. 0,25 mm, via 0,6/0,3) ----------
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.2)
ds.m_MinClearance = mm(0.2)
ds.m_ViasMinSize = mm(0.6)
ds.m_MinThroughDrill = mm(0.3)
ds.m_CopperEdgeClearance = mm(0.5)
ds.m_HoleToHoleMin = mm(0.5)
ds.m_HoleClearance = mm(0.25)
ds.m_MinSilkTextHeight = mm(0.8)
ds.m_MinSilkTextThickness = mm(0.12)

pcbnew.SaveBoard(os.path.join(OUT, D.PROJECT + ".kicad_pcb"), board)
print("placa salva", len(comps), "componentes", len(netnames), "nets")
