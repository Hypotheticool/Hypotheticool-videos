#!/bin/bash
cd /home/claude/b3d
while ! grep -q "REDO DONE" lion/render.log; do sleep 15; done
SH=/home/claude/hypotheticool-videos/work/2026-12-12-wyr-mountain-lion-or-wolf/shots
for a in "7 7b" "8 8b"; do set -- $a
  echo "=== redo2 $2 start $(date +%T)" >> lion/render.log
  SHOTS=$2 STEP=3 FURM=.35 SAMPLES=6 OVERWRITE=1 python3 lion3d.py $1 2>&1 | grep -E "^rendered|Traceback" >> lion/render.log
done
rm -f $SH/s7.mp4 $SH/s8.mp4; python3 /home/claude/hypotheticool-videos/pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/encode_done.py >> lion/render.log 2>&1
echo "REDO2 DONE $(date +%T)" >> lion/render.log
