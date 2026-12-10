import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import design as D

def esp_footprint():
    L = []
    a = L.append
    a('(footprint "ESP32_DevKit_V1_30pin_Socket" (version 20221018) (generator ecu_sim_gen) (layer "F.Cu")')
    a('  (descr "Soquete para ESP32 DevKit V1 DOIT 30 pinos (2x15, passo 2,54 mm, fileiras a 25,4 mm). Use barras fêmea 1x15.")')
    a('  (tags "ESP32 DevKit DOIT 30pin")')
    a('  (attr through_hole)')
    a('  (fp_text reference "REF**" (at 12.7 -11.6) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
    a('  (fp_text value "ESP32_DevKit_V1_30pin" (at 12.7 43) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))')
    a('  (fp_poly (pts (xy -1.45 40.3) (xy -1.45 -10.4) (xy 26.85 -10.4) (xy 26.85 40.3)) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))')
    a('  (fp_rect (start -1.45 -10.4) (end 26.85 41.1) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))')
    a('  (fp_rect (start -1.7 -10.65) (end 27.1 41.35) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))')
    a('  (fp_poly (pts (xy 8.7 40.3) (xy 8.7 37.6) (xy 16.7 37.6) (xy 16.7 40.3)) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))')
    a('  (fp_text user "USB" (at 12.7 36.2) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
    a('  (fp_text user "ANTENA" (at 12.7 -6.5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
    a('  (fp_text user "ESP32 DEVKIT V1 30P" (at 12.7 -3.6) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.13))))')
    a('  (fp_text user "${REFERENCE}" (at 12.7 17.8) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))')
    for i, n in enumerate(D.ESP_LEFT):
        y = i * 2.54
        shape = "rect" if i == 0 else "circle"
        a(f'  (pad "{i+1}" thru_hole {shape} (at 0 {y:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
        a(f'  (fp_text user "{n.split("/")[0].replace("GPIO", "")}" (at 1.6 {y:.2f}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12)) (justify left)))')
    for i, n in enumerate(D.ESP_RIGHT):
        y = i * 2.54
        a(f'  (pad "{i+16}" thru_hole circle (at 25.4 {y:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
        a(f'  (fp_text user "{n.split("/")[0].replace("GPIO", "")}" (at 23.8 {y:.2f}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12)) (justify right)))')
    a(')')
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(os.path.join(out, "lib", "ecu_sim.pretty"), exist_ok=True)
    open(os.path.join(out, "lib", "ecu_sim.pretty", "ESP32_DevKit_V1_30pin_Socket.kicad_mod"), "w").write(esp_footprint())
    open(os.path.join(out, "sym-lib-table"), "w").write('(sym_lib_table\n  (lib (name "ecu_sim")(type "KiCad")(uri "${KIPRJMOD}/lib/ecu_sim.kicad_sym")(options "")(descr "Simulador de ECU"))\n)\n')
    open(os.path.join(out, "fp-lib-table"), "w").write('(fp_lib_table\n  (lib (name "ecu_sim")(type "KiCad")(uri "${KIPRJMOD}/lib/ecu_sim.pretty")(options "")(descr "Simulador de ECU"))\n)\n')
    print("ok")
