"""Roteia com Freerouting, cria planos de GND e roda DRC. /usr/bin/python3 route.py <pcb> <passes>"""
import os, re, subprocess, sys
import pcbnew

PCB = sys.argv[1]
# Alterações feitas depois do roteamento salvo no .ses (v1.1: linha K):
# nets renomeadas (nome antigo no .ses -> nome novo) e componentes novos,
# cujas colisões são removidas e cujas ligações são completadas por maze_route.py.
NET_RENAME = {"IO35": "K_RX", "IO13": "K_TX", "IO34": "POT_RPM", "IO36": "POT_TPS", "IO39": "POT_MAP",
              "IO14": "RLAUX_IN", "IO12": "RL15_IN"}
NEW_REFS = ["U4", "C10", "C11", "R23", "JP4", "H1", "H2", "RV1", "RV2", "RV3", "C12", "C13", "C14",
            "J5", "J6", "R24", "R25", "R26", "R27", "Q3", "Q4", "D6", "D7", "K1", "K2"]
PASSES = sys.argv[2] if len(sys.argv) > 2 else "40"
base = os.path.splitext(PCB)[0]
dsn, ses = base + ".dsn", base + ".ses"

def mm(v): return pcbnew.FromMM(v)

b = pcbnew.LoadBoard(PCB)
# remove trilhas/zonas antigas
for t in list(b.GetTracks()):
    b.Remove(t)
for z in [b.GetArea(i) for i in range(b.GetAreaCount())]:
    b.Remove(z)
pcbnew.SaveBoard(PCB, b)
b = pcbnew.LoadBoard(PCB)
assert pcbnew.ExportSpecctraDSN(b, dsn), "falha DSN"

# ---- classes no DSN: larguras de alimentação ----
s = open(dsn).read()
m = re.search(r"\(resolution um (\d+)\)", s)
res = int(m.group(1)) if m else 10
def u(v_mm): return int(round(v_mm * 1000))  # DSN da KiCad usa um
print("resolution", res)
s = s.replace("Via[0-1]_600:300_um", "Via[0-1]_800:400_um").replace("(circle F.Cu 600)", "(circle F.Cu 800)").replace("(circle B.Cu 600)", "(circle B.Cu 800)")
m = re.search(r"\(class kicad_default \"\"(.*?)\(circuit", s, re.S)
allnets = m.group(1).split()
groups = {"power": (["+12V", "VIN_12V", "+5V"], 800, 250), "gnd": (["GND"], 500, 250), "s3v3": (["+3V3"], 500, 200.1)}
special = sum((g[0] for g in groups.values()), [])
sig = [n for n in allnets if n not in special]
def cl(name, nets, w, c):
    return f'(class {name} "" {" ".join(nets)}\n      (circuit (use_via Via[0-1]_800:400_um))\n      (rule (width {w}) (clearance {c}))\n    )'
start = s.index("(class kicad_default")
end = s.index("  (wiring")
block = cl("kicad_default", sig, 300, 200.1) + "\n    " + "\n    ".join(cl(k, *v) for k, v in groups.items()) + "\n  )\n"
s = s[:start] + block + s[end:]
open(dsn, "w").write(s)

jar = "/opt/fr/freerouting.jar"
cmd = ["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", PASSES, "-mt", "1", "--gui.enabled=false", "--usage_and_diagnostic_data.disable_analytics=true"]
print(" ".join(cmd))
r = subprocess.run(cmd, capture_output=True, text=True, timeout=1500) if os.environ.get("NOROUTE") != "1" else subprocess.CompletedProcess(cmd, 0, "", "")
tail = (r.stdout + r.stderr).strip().splitlines()[-15:]
print("\n".join(tail))
assert os.path.exists(ses), "sem SES"

b = pcbnew.LoadBoard(PCB)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexp import parse as sparse, find as sfind, findall as sfindall
st = sparse(open(ses).read())[0]
routes = sfind(st, "routes")
resn = sfind(routes, "resolution")
scale = 1000.0 * float(resn[2]) if resn[1] == "um" else None  # unidades por mm
def P(x, y): return pcbnew.VECTOR2I(mm(float(x) / scale), mm(-float(y) / scale))
seen = set(); ntr = nvia = 0
for net in sfindall(sfind(routes, "network_out"), "net"):
    ni = b.FindNet(NET_RENAME.get(net[1], net[1]))
    for w in sfindall(net, "wire"):
        path = sfind(w, "path")
        layer = pcbnew.F_Cu if path[1] == "F.Cu" else pcbnew.B_Cu
        width = float(path[2]) / scale
        c = path[3:]
        pts = [(c[i], c[i + 1]) for i in range(0, len(c) - 1, 2)]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            key = (layer, net[1]) + tuple(sorted([(x1, y1), (x2, y2)]))
            if key in seen or (x1, y1) == (x2, y2):
                continue
            seen.add(key)
            tr = pcbnew.PCB_TRACK(b)
            tr.SetStart(P(x1, y1)); tr.SetEnd(P(x2, y2)); tr.SetWidth(mm(width)); tr.SetLayer(layer); tr.SetNet(ni)
            b.Add(tr); ntr += 1
    for v in sfindall(net, "via"):
        m2 = re.search(r"_(\d+):(\d+)_um", v[1])
        vd, dr = (int(m2.group(1)) / 1000.0, int(m2.group(2)) / 1000.0) if m2 else (0.8, 0.4)
        via = pcbnew.PCB_VIA(b)
        via.SetPosition(P(v[2], v[3])); via.SetWidth(mm(vd)); via.SetDrill(mm(dr)); via.SetNet(ni)
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        b.Add(via); nvia += 1
print("importado", ntr, "trilhas", nvia, "vias")
# ---- ajustes manuais sobre o roteamento (posições alteradas depois do Freerouting) ----
def _near(a, c): return abs(a - c) < 0.03
def del_seg(net, p1, p2, layer=None):
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetname() != net: continue
        if layer is not None and t.GetLayer() != layer: continue
        s_ = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y))
        e_ = (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))
        for a_, c_ in ((s_, e_), (e_, s_)):
            if _near(a_[0], p1[0]) and _near(a_[1], p1[1]) and _near(c_[0], p2[0]) and _near(c_[1], p2[1]):
                b.Remove(t); print("removido", net, t.GetLayerName(), p1, p2); break
def add_seg(net, layer, w, p1, p2):
    tr = pcbnew.PCB_TRACK(b)
    tr.SetStart(pcbnew.VECTOR2I(mm(p1[0]), mm(p1[1]))); tr.SetEnd(pcbnew.VECTOR2I(mm(p2[0]), mm(p2[1])))
    tr.SetWidth(mm(w)); tr.SetLayer(layer); tr.SetNet(b.FindNet(net)); b.Add(tr)
FIX = os.path.join(os.path.dirname(PCB) or ".", "route_fixups.py")
if os.path.exists(FIX):
    exec(open(FIX).read())
# remove trechos soltos (pontas sem conexão)
def remove_dangling():
  for _ in range(10):
      tracks = list(b.GetTracks())
      pads = list(b.GetPads())
      def connected(t, p):
          for o in tracks:
              if o is t or o.GetNetCode() != t.GetNetCode(): continue
              if o.Type() == pcbnew.PCB_VIA_T:
                  if o.HitTest(p): return True
              elif o.GetLayer() == t.GetLayer() and o.HitTest(p): return True
          for pd in pads:
              if pd.GetNetCode() == t.GetNetCode() and pd.IsOnLayer(t.GetLayer()) and pd.HitTest(p): return True
          return False
      dang = [t for t in tracks if t.Type() == pcbnew.PCB_TRACE_T and not (connected(t, t.GetStart()) and connected(t, t.GetEnd()))]
      if not dang:
          break
      for t in dang:
          b.Remove(t)
      print("removidos", len(dang), "trechos soltos")

remove_dangling()
from maze_route import ripup_colliding, complete
ripup_colliding(b, [r for r in NEW_REFS if b.FindFootprintByReference(r)])
remove_dangling()
print("maze_route:", complete(b), "ligações roteadas")

# ---- vias de costura de GND nas áreas livres ----
import math
gnd_code = b.FindNet("GND").GetNetCode()
items_tr = [t for t in b.GetTracks()]
pads_all = list(b.GetPads())
fps_bb = []
for fp in b.GetFootprints():
    if fp.GetReference() in ("A1",) or fp.GetReference().startswith("H"):
        continue
    bbx = fp.GetBoundingBox(False, False)
    fps_bb.append(bbx)
holes = [fp.GetPosition() for fp in b.GetFootprints() if fp.GetReference().startswith("H")]
def segdist(p, a, c):
    ax, ay, cx, cy, px, py = a.x, a.y, c.x, c.y, p.x, p.y
    dx, dy = cx - ax, cy - ay
    L = dx * dx + dy * dy
    tt = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + tt * dx), py - (ay + tt * dy))
nst = 0
VR = mm(0.4)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
for gx in range(4, 108, 4):
    for gy in range(int(D.BOARD_TOP) + 4, 78, 4):
        x, y = 100.0 + gx, 50.0 + gy
        p = pcbnew.VECTOR2I(mm(x), mm(y))
        if gx < 3 or gx > 107 or gy < D.BOARD_TOP + 3 or gy > 77: continue
        if 7.0 <= gx <= 36.5 and 28.5 <= gy <= 38.0: continue  # antena
        if any(math.hypot(p.x - h.x, p.y - h.y) < mm(5.0) for h in holes): continue
        if any(bx.Contains(p) for bx in fps_bb): continue
        ok = True
        for pd in pads_all:
            bx = pd.GetBoundingBox(); bx.Inflate(VR + mm(0.45))
            if bx.Contains(p): ok = False; break
        if not ok: continue
        for t in items_tr:
            if t.Type() == pcbnew.PCB_VIA_T:
                if math.hypot(p.x - t.GetPosition().x, p.y - t.GetPosition().y) < t.GetWidth() / 2 + VR + mm(0.6): ok = False; break
            else:
                if segdist(p, t.GetStart(), t.GetEnd()) < t.GetWidth() / 2 + VR + mm(0.45): ok = False; break
        if not ok: continue
        v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4)); v.SetNet(b.FindNet("GND"))
        v.SetViaType(pcbnew.VIATYPE_THROUGH); b.Add(v); nst += 1
print("vias de costura", nst)

# ---- planos de GND nas duas faces ----
gnd = b.FindNet("GND")
bb = b.GetBoardEdgesBoundingBox()
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom())):
        ol.Append(x, y)
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName("GND_" + ("F" if layer == pcbnew.F_Cu else "B"))
    b.Add(z)

# área sem cobre sob a antena do ESP32 (módulo acima da placa)
OX, OY = 100.0, 50.0
ka = pcbnew.ZONE(b)
ka.SetIsRuleArea(True)
ka.SetDoNotAllowCopperPour(True)
ka.SetDoNotAllowTracks(False)
ka.SetDoNotAllowVias(False)
ka.SetDoNotAllowPads(False)
ka.SetDoNotAllowFootprints(False)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
ka.SetLayerSet(ls)
o = ka.Outline(); o.NewOutline()
for x, y in ((7.55, 29.0), (35.85, 29.0), (35.85, 37.6), (7.55, 37.6)):
    o.Append(mm(OX + x), mm(OY + y))
ka.SetZoneName("ANTENA_ESP32")
b.Add(ka)

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)

# ---- DRC ----
b = pcbnew.LoadBoard(PCB)
rpt = base + "-drc.rpt"
pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open(rpt).read()
for line in txt.splitlines():
    if line.startswith("**"):
        print(line)
