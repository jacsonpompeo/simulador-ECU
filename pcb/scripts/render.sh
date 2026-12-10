#!/bin/bash
# render.sh <pcb> <out.png> [layers]
L=${3:-F.Cu,B.Cu,F.SilkS,Edge.Cuts,F.CrtYd}
kicad-cli pcb export svg --exclude-drawing-sheet --page-size-mode 2 -l $L -o /tmp/r.svg "$1" >/dev/null && python3 -c "import cairosvg,sys; cairosvg.svg2png(url='/tmp/r.svg', write_to=sys.argv[1], output_width=1400, background_color='white')" "$2"
