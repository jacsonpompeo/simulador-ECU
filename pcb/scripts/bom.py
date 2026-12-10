import csv, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import design as D
OUT = sys.argv[1]
parts = {}
for p in D.P:
    if p["ref"].startswith("H"): continue
    parts.setdefault(p["ref"], p)
def key(r):
    import re
    m = re.match(r"([A-Z]+)(\d+)", r); return (m.group(1), int(m.group(2)))
groups = collections.OrderedDict()
for ref in sorted(parts, key=key):
    p = parts[ref]
    k = (p["val"], p["fp"], p["mpn"])
    groups.setdefault(k, []).append(ref)
with open(os.path.join(OUT, "BOM_JLCPCB.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (val, fp, mpn), refs in groups.items():
        w.writerow([val, ",".join(refs), fp.split(":")[1], ""])
with open(os.path.join(OUT, "BOM_completa.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Qtde", "Referências", "Valor", "Peça sugerida / observação", "Footprint"])
    for (val, fp, mpn), refs in groups.items():
        w.writerow([len(refs), " ".join(refs), val, mpn, fp])
    w.writerow([2, "(A1)", "Barra fêmea 1x15 2,54 mm", "Soquete do ESP32", "-"])
    w.writerow([4, "(JP1-JP4)", "Jumper 2,54 mm", "Jumpers de configuração", "-"])
    w.writerow([4, "H1-H4", "Espaçador M3 + parafusos", "Fixação", "-"])
# CPL no formato JLCPCB
rows = list(csv.DictReader(open(os.path.join(OUT, "pos.csv"))))
with open(os.path.join(OUT, "CPL_JLCPCB.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in rows:
        if r["Ref"].startswith("H"): continue
        w.writerow([r["Ref"], f'{float(r["PosX"]):.3f}mm', f'{float(r["PosY"]):.3f}mm', "Top" if r["Side"] == "top" else "Bottom", f'{float(r["Rot"]):.0f}'])
print(len(groups), "linhas BOM,", len(rows), "posições")
