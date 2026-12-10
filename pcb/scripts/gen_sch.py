import copy, math, os, sys, uuid
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, dump, Sym, find, findall, q, fmt
import design as D

OUT = sys.argv[1]
os.makedirs(os.path.join(OUT, "lib"), exist_ok=True)
SYMDIR = "/usr/share/kicad/symbols"
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, "ecu-sim-root"))
_n = [0]
def U():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "ecu-sim-%d" % _n[0]))

# ---------- biblioteca própria (ESP32 DevKit) ----------
def esp_symbol_text():
    pins = []
    for i, name in enumerate(D.ESP_LEFT):
        y = 17.78 - i * 2.54
        t = "power_in" if name in ("GND", "VIN") else "bidirectional"
        pins.append(f'(pin {t} line (at -15.24 {fmt(y)} 0) (length 5.08) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{i+1}" (effects (font (size 1.27 1.27)))))')
    for i, name in enumerate(D.ESP_RIGHT):
        y = 17.78 - i * 2.54
        t = {"GND": "power_in", "3V3": "power_out"}.get(name, "bidirectional")
        pins.append(f'(pin {t} line (at 15.24 {fmt(y)} 180) (length 5.08) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{i+16}" (effects (font (size 1.27 1.27)))))')
    return f'''(symbol "ESP32_DevKit_V1_30pin" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
  (property "Reference" "A" (at 0 22.86 0) (effects (font (size 1.27 1.27))))
  (property "Value" "ESP32_DevKit_V1_30pin" (at 0 -22.86 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "ecu_sim:ESP32_DevKit_V1_30pin_Socket" (at 0 -25.4 0) (effects (font (size 1.27 1.27)) hide))
  (property "Datasheet" "https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (property "ki_description" "Placa ESP32 DevKit V1 (DOIT) de 30 pinos, fileiras a 25,4 mm" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (symbol "ESP32_DevKit_V1_30pin_0_1" (rectangle (start -10.16 20.32) (end 10.16 -20.32) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "ESP32_DevKit_V1_30pin_1_1" {" ".join(pins)})
)'''

def l9637_symbol_text():
    E = "(effects (font (size 1.27 1.27)))"
    def pin(t, x, y, a, name, num):
        return f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name "{name}" {E}) (number "{num}" {E}))'
    pins = [
        pin("input", -10.16, 2.54, 0, "TX", 4), pin("output", -10.16, 0, 0, "RX", 1),
        pin("input", -10.16, -2.54, 0, "LI", 8), pin("output", -10.16, -5.08, 0, "LO", 2),
        pin("bidirectional", 10.16, 0, 180, "K", 6),
        pin("power_in", -5.08, 10.16, 270, "VCC", 3), pin("power_in", 5.08, 10.16, 270, "VS", 7),
        pin("power_in", 0, -10.16, 90, "GND", 5),
    ]
    return f'''(symbol "L9637D" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at -7.62 8.89 0) (effects (font (size 1.27 1.27))))
  (property "Value" "L9637D" (at 5.08 -8.89 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm" (at 0 -12.7 0) (effects (font (size 1.27 1.27)) hide))
  (property "Datasheet" "https://www.st.com/resource/en/datasheet/l9637.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (property "ki_description" "Transceptor ISO 9141 (linha K + comparador linha L), SOIC-8" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (symbol "L9637D_0_1" (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "L9637D_1_1" {" ".join(pins)})
)'''

lib_text = "(kicad_symbol_lib (version 20220914) (generator ecu_sim_gen)\n" + esp_symbol_text() + "\n" + l9637_symbol_text() + "\n)\n"
open(os.path.join(OUT, "lib", "ecu_sim.kicad_sym"), "w").write(lib_text)

# ---------- carregar símbolos ----------
_libcache = {}
def load_lib(name):
    if name not in _libcache:
        if name == "ecu_sim":
            path = os.path.join(OUT, "lib", "ecu_sim.kicad_sym")
        else:
            path = os.path.join(SYMDIR, name + ".kicad_sym")
        tree = parse(open(path).read())[0]
        _libcache[name] = {s[1]: s for s in findall(tree, "symbol")}
    return _libcache[name]

def flat_symbol(lib_id):
    lib, name = lib_id.split(":")
    syms = load_lib(lib)
    s = syms[name]
    ext = find(s, "extends")
    if ext:
        parent = copy.deepcopy(syms[ext[1]])
        pname = ext[1]
        new = [Sym("symbol"), name]
        for x in parent[2:]:
            if isinstance(x, list) and x[0] == "symbol":
                x[1] = x[1].replace(pname + "_", name + "_", 1)
            new.append(x)
        # sobrescreve propriedades
        for prop in findall(s, "property"):
            for i, x in enumerate(new):
                if isinstance(x, list) and x[0] == "property" and x[1] == prop[1]:
                    new[i] = copy.deepcopy(prop); break
            else:
                new.append(copy.deepcopy(prop))
        s = new
    else:
        s = copy.deepcopy(s)
    s[1] = lib_id
    return s

def sym_pins(sym, unit):
    """pinos (num -> (x, y, ang, type)) para a unidade."""
    base = sym[1].split(":")[1]
    res = {}
    for sub in findall(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        u = int(parts[1])
        if u not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            num = find(p, "number")[1]
            res[num] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0, str(p[1]))
    return res

lib_symbols = {}
def need(lib_id):
    if lib_id not in lib_symbols:
        lib_symbols[lib_id] = flat_symbol(lib_id)
    return lib_symbols[lib_id]

items = []
pwr_count = [0]

def prop(name, val, x, y, hide=False, ang=0, justify=None):
    eff = "(effects (font (size 1.27 1.27))" + (f" (justify {justify})" if justify else "") + (" hide" if hide else "") + ")"
    return f'(property {q(name)} {q(val)} (at {fmt(x)} {fmt(y)} {ang}) {eff})'

def place_symbol(lib_id, ref, value, fp, x, y, unit=1, rot=0, extra=None, pins_list=None, ref_pos=None, val_pos=None, hide_ref=False, hide_val=False):
    sym = need(lib_id)
    u = U()
    props = [
        prop("Reference", ref, *(ref_pos or (x, y - 2.54)), hide=hide_ref),
        prop("Value", value, *(val_pos or (x, y + 2.54)), hide=hide_val),
        prop("Footprint", fp, x, y, hide=True),
        prop("Datasheet", "", x, y, hide=True),
    ]
    for k, v in (extra or {}).items():
        props.append(prop(k, v, x, y, hide=True))
    pins = "".join(f'(pin {q(n)} (uuid {U()}))' for n in (pins_list or []))
    inbom = "no" if ref.startswith("#") else "yes"
    items.append(f'''(symbol (lib_id {q(lib_id)}) (at {fmt(x)} {fmt(y)} {rot}) (unit {unit}) (in_bom {inbom}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp no)
  (uuid {u})
  {" ".join(props)}
  {pins}
  (instances (project {q(D.PROJECT)} (path "/{ROOT_UUID}" (reference {q(ref)}) (unit {unit}))))
)''')
    return u

def place_power(net, x, y, outward):
    pwr_count[0] += 1
    ref = "#PWR%03d" % pwr_count[0]
    lib = D.POWER_NETS[net]
    ox, oy = outward
    if net == "GND":
        rot = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[(ox, oy)]
    else:
        rot = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[(ox, oy)]
    # texto do valor afastado
    vx, vy = x + ox * 5.5, y + oy * 5.5
    place_symbol(lib, ref, net, "", x, y, rot=rot, pins_list=["1"], hide_ref=True, val_pos=(vx, vy))

def wire(x1, y1, x2, y2):
    items.append(f'(wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) (stroke (width 0) (type default)) (uuid {U()}))')

def label(name, x, y, outward):
    ang = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[outward]
    just = "left bottom" if ang in (0, 90) else "right bottom"
    items.append(f'(label {q(name)} (at {fmt(x)} {fmt(y)} {ang}) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify {just})) (uuid {U()}))')

def noconn(x, y):
    items.append(f'(no_connect (at {fmt(x)} {fmt(y)}) (uuid {U()}))')

def text(t, x, y, size=2.0):
    items.append(f'(text {q(t)} (at {fmt(x)} {fmt(y)} 0) (effects (font (size {size} {size}) bold) (justify left bottom)) (uuid {U()}))')

def connect_pins(lib_id, x, y, unit, pinmap, all_pins):
    pins = sym_pins(need(lib_id), unit)
    for num, (px, py, ang, ptype) in pins.items():
        sx, sy = x + px, y - py
        a = math.radians(ang)
        dx, dy = round(math.cos(a)), -round(math.sin(a))
        ox, oy = -dx, -dy
        n = int(num) if num.isdigit() else num
        if n not in pinmap:
            continue
        net = pinmap[n]
        if net is None:
            noconn(sx, sy)
            continue
        ex, ey = sx + ox * 2.54, sy + oy * 2.54
        wire(sx, sy, ex, ey)
        if net in D.POWER_NETS:
            place_power(net, ex, ey, (ox, oy))
        else:
            label(net, ex, ey, (ox, oy))
    return list(pins.keys())

for p in D.P:
    x, y = p["pos"]
    sym = need(p["lib"])
    pins = sym_pins(sym, p["unit"])
    # campos: referência acima-direita, valor abaixo-direita
    ys = [-py for (px, py, a, t) in pins.values()] or [0]
    xs = [px for (px, py, a, t) in pins.values()] or [0]
    big = (max(xs) - min(xs)) > 8 or (max(ys) - min(ys)) > 8
    if p["lib"] == "Device:R" or p["lib"].startswith("Device:C") or p["lib"].startswith("Device:D") or p["lib"] in ("Diode:1N5819", "Device:LED"):
        vertical = abs(max(ys) - min(ys)) > 1
        if vertical:
            rp, vp = (x + 2.54, y - 1.27), (x + 2.54, y + 1.27)
        else:
            rp, vp = (x, y - 3.81), (x, y + 3.81)
    else:
        rp = (x, y + min(ys) - 3.81 if big else y - 5.08)
        vp = (x, y + max(ys) + 3.81 if big else y + 5.08)
        if p["lib"].startswith("Connector"):
            rp = (x, y + min(ys) - 2.54); vp = (x, y + max(ys) + 2.54)
    extra = {"MPN": p["mpn"]}
    if p["desc"]:
        extra["Descricao"] = p["desc"]
    place_symbol(p["lib"], p["ref"], p["val"], p["fp"], x, y, unit=p["unit"], extra=extra,
                 pins_list=[k for k in pins.keys()], ref_pos=rp, val_pos=vp)
    connect_pins(p["lib"], x, y, p["unit"], p["pins"], None)

for i, (net, (x, y)) in enumerate(D.FLAGS):
    ref = "#FLG%02d" % (i + 1)
    place_symbol("power:PWR_FLAG", ref, "PWR_FLAG", "", x, y, pins_list=["1"], hide_ref=True, val_pos=(x, y - 3.81))
    pins = sym_pins(need("power:PWR_FLAG"), 1)
    connect_pins("power:PWR_FLAG", x, y, 1, {1: net}, None)

for t, (x, y) in D.TEXTS:
    text(t, x, y)

notes = [
    "Simulador de ECU com ESP32 - placa principal. Firmware: pasta ecu-simulador/src (pinos em config.h).",
    "Todas as ligações são feitas por rótulos (labels): pinos com o mesmo nome estão conectados.",
    "JP1/JP2: jumper 1-2 = pull-up 5 V, 2-3 = pull-up 12 V, sem jumper = sem pull-up (ECU com pull-up interno).",
    "JP3: fechado = terminação CAN de 120 ohms ligada (use quando só a ECU tiver terminação).",
    "JP4: fechado = pull-up de 510 ohms da linha K para 12 V (o scanner normalmente fornece este pull-up).",
]
for i, t in enumerate(notes):
    items.append(f'(text {q(t)} (at 228.6 {fmt(73.66 + 5.08*i)} 0) (effects (font (size 1.5 1.5)) (justify left bottom)) (uuid {U()}))')

libsyms = "\n".join(dump(s, 1) for s in lib_symbols.values())
sch = f'''(kicad_sch (version 20230121) (generator eeschema)
  (uuid {ROOT_UUID})
  (paper "A3")
  (title_block
    (title "Simulador de ECU com ESP32 - placa principal")
    (date "2026-12-10")
    (rev "1.1")
    (comment 1 "ESP32 DevKit V1 + tela ILI9341/XPT2046 + CAN SN65HVD230 + linha K L9637D + LM324")
    (comment 2 "Licença: CERN-OHL-P v2")
  )
  (lib_symbols
{libsyms}
  )
{chr(10).join(items)}
  (sheet_instances (path "/" (page "1")))
)
'''
open(os.path.join(OUT, D.PROJECT + ".kicad_sch"), "w").write(sch)
print("ok", len(items), "items,", len(lib_symbols), "lib symbols")
