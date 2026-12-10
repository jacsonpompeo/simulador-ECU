import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import design as D
OUT = sys.argv[1]

def cls(name, w, clr=0.2, via=0.8, drill=0.4):
    return {"name": name, "clearance": clr, "track_width": w, "via_diameter": via, "via_drill": drill,
            "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}

POWER = ["GND", "+12V", "VIN_12V", "+5V"]
pro = {
    "board": {"design_settings": {"defaults": {}, "rules": {
        "min_clearance": 0.2, "min_track_width": 0.2, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3,
        "min_copper_edge_clearance": 0.5, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.5,
        "min_silk_clearance": 0.0, "min_text_height": 0.6, "min_text_thickness": 0.1}}},
    "meta": {"filename": D.PROJECT + ".kicad_pro", "version": 1},
    "net_settings": {
        "classes": [cls("Default", 0.3), cls("Power", 1.0, 0.25, 1.0, 0.5), cls("Supply3V3", 0.5)],
        "meta": {"version": 3},
        "net_colors": None,
        "netclass_assignments": None,
        "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in POWER] +
                             [{"netclass": "Supply3V3", "pattern": "+3V3"}],
    },
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
    "sheets": [],
    "text_variables": {},
}
open(os.path.join(OUT, D.PROJECT + ".kicad_pro"), "w").write(json.dumps(pro, indent=2))
print("pro ok")
