#!/bin/sh
# Watch V1 fit check: builds the case from enclosure.scad, models every part from the KiCad board,
# and checks that nothing collides, how much room each part has, and how thin the walls get.
# Needs: openscad, xvfb-run (on a computer with a screen you can drop "xvfb-run -a"), python3 with
#        manifold3d, trimesh, numpy, rtree   ->   python3 -m pip install manifold3d trimesh numpy rtree
# Usage:  sh enclosure/fit_check/run.sh            (default part sizes)
#         sh enclosure/fit_check/run.sh cell=25,12,5 smt=1.2 stand=4.5   (try other part sizes)
#         BOARD=/path/to/other.kicad_pcb sh enclosure/fit_check/run.sh   (check a board file other than hardware/kicad/watch_v1.kicad_pcb)
#         RADAR=1 sh enclosure/fit_check/run.sh   (the base with the radar bay)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
B="$HERE/build"; mkdir -p "$B"; cd "$B"
P="$HERE"
# lib.scad = enclosure.scad without its "if (part == ...)" lines, so other files can call its modules
L=$(grep -n '^if (part == "base")' "$HERE/../enclosure.scad" | cut -d: -f1)
head -n $((L - 1)) "$HERE/../enclosure.scad" > lib.scad
echo 'include <lib.scad>
base();' > base.scad
echo 'include <lib.scad>
lid();' > lid_asm.scad
echo 'include <lib.scad>
led_dome_in_place();' > dome_asm.scad
echo 'include <lib.scad>
translate(concat(at(led_center), [z_pcb + pcb[2]])) led_spacer();' > spacer_asm.scad
echo 'include <lib.scad>
battery_cover_in_place();' > cover_asm.scad
echo 'include <lib.scad>
translate([wall + gap, wall + gap, z_pcb + pcb[2]]) screen_stand();' > stand_asm.scad
# RADAR=1 checks the base with the radar bay (enclosure.scad radar_bay = true)
if [ -n "$RADAR" ]; then D="-D radar_bay=true"; else D=""; fi
for f in base lid_asm dome_asm spacer_asm cover_asm stand_asm; do xvfb-run -a openscad -q $D -o $f.stl $f.scad; done
python3 "$P/extract.py" $BOARD >/dev/null 2>&1                     # parts.json: every footprint's place and size (hardware/kicad/watch_v1.kicad_pcb)
echo "== clashes and tight spots";  python3 "$P/model.py" "$@"
echo "== clearances";               python3 "$P/gaps.py" "$@"
echo "== wall thickness";           python3 "$P/thick.py" base.stl lid_asm.stl dome_asm.stl spacer_asm.stl cover_asm.stl stand_asm.stl
if [ "$1" = "" ]; then echo "== pictures in $B/render"; PYTHONPATH="$P" python3 "$P/render.py"; fi
echo "== snap dome";                  PYTHONPATH="$P" python3 "$P/snap.py" | grep -v "^ *("
echo "== strength (hand sums)";       python3 "$P/strength.py"
echo "== 3D space viewer";              PYTHONPATH="$P" python3 "$P/export.py"
