#!/bin/bash
# Gera tudo a partir de design.py. Uso: gen/build.sh   (NOROUTE=1 reaproveita o .ses existente)
set -e
cd "$(dirname "$0")/.."
P=ecu-simulador-pcb
export KICAD7_FOOTPRINT_DIR=/usr/share/kicad/footprints
python3 gen/esp_fp.py $P >/dev/null
python3 gen/gen_pro.py $P >/dev/null
python3 gen/gen_sch.py $P
kicad-cli sch export netlist -o $P/$P.net $P/$P.kicad_sch >/dev/null
/usr/bin/python3 gen/gen_pcb.py $P $P/$P.net
cd $P && /usr/bin/python3 ../gen/route.py $P.kicad_pcb > /tmp/route.log 2>&1 || { tail -5 /tmp/route.log; exit 1; }
grep -E "importado|costura|^\*\* Found" /tmp/route.log
