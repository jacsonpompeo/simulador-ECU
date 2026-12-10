#!/bin/bash
# Gera esquemático, netlist, placa e roteamento a partir de scripts/design.py.
# Uso (de dentro de pcb/):  scripts/build.sh      (NOROUTE=1 reaproveita o .ses existente)
# Precisa de KiCad 7 (kicad-cli + módulo Python pcbnew) e Freerouting em /opt/fr/freerouting.jar
set -e
cd "$(dirname "$0")/.."
P=ecu-simulador-pcb
export KICAD7_FOOTPRINT_DIR=/usr/share/kicad/footprints
python3 scripts/esp_fp.py . >/dev/null
python3 scripts/gen_pro.py . >/dev/null
python3 scripts/gen_sch.py .
kicad-cli sch export netlist -o /tmp/$P.net $P.kicad_sch >/dev/null
/usr/bin/python3 scripts/gen_pcb.py . /tmp/$P.net
/usr/bin/python3 scripts/route.py $P.kicad_pcb > /tmp/route.log 2>&1 || { tail -5 /tmp/route.log; exit 1; }
grep -E "importado|costura|^\*\* Found" /tmp/route.log
