#!/bin/bash
# Gera os arquivos de fabricação em out/ a partir da placa e do esquemático.
# Uso (de dentro de pcb/):  scripts/export.sh
set -e
cd "$(dirname "$0")/.."
P=ecu-simulador-pcb
G=out/gerbers
rm -rf $G && mkdir -p $G
kicad-cli pcb export gerbers -o $G/ --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask $P.kicad_pcb >/dev/null
kicad-cli pcb export drill -o $G/ --format excellon --excellon-separate-th --generate-map --map-format gerberx2 $P.kicad_pcb >/dev/null
(cd $G && rm -f ../gerbers_jlcpcb.zip && zip -q ../gerbers_jlcpcb.zip *)
kicad-cli pcb export pos -o out/pos.csv --format csv --units mm $P.kicad_pcb >/dev/null
python3 scripts/bom.py out
kicad-cli sch export pdf -o out/esquematico.pdf $P.kicad_sch >/dev/null
pdftoppm -png -r 110 -f 1 -l 1 out/esquematico.pdf out/esquematico
bash scripts/render.sh $P.kicad_pcb out/placa_frente.png
bash scripts/render.sh $P.kicad_pcb out/placa_verso.png B.Cu,B.SilkS,Edge.Cuts
L=F.SilkS,F.Fab,Edge.Cuts
kicad-cli pcb export svg --exclude-drawing-sheet --page-size-mode 2 -l $L -o /tmp/m.svg $P.kicad_pcb >/dev/null
python3 -c "import cairosvg; cairosvg.svg2png(url='/tmp/m.svg', write_to='out/montagem.png', output_width=1600, background_color='white')"
ls out
