#!/bin/bash
# final renders, line by line in shot order; encode each finished line
cd /home/claude/b3d
for L in ${LINES:-0 1 2 3 4 5 6 7 8 9 10 11}; do
  ST=3; [ "$L" = "0" ] && ST=2; [ "$L" = "11" ] && ST=2
  echo "=== line $L start $(date +%T) step $ST" >> lion/render.log
  STEP=$ST SAMPLES=6 python3 lion3d.py $L 2>&1 | grep -E "^rendered|Traceback|Error:.*[^d]$" >> lion/render.log
  python3 /home/claude/hypotheticool-videos/pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/encode_done.py >> lion/render.log 2>&1
done
cd /home/claude/b3d; rm -f lion/s0/f_*.png /home/claude/hypotheticool-videos/work/2026-12-12-wyr-mountain-lion-or-wolf/shots/s0.mp4; echo "=== line 0 redo $(date +%T)" >> lion/render.log; STEP=2 SAMPLES=6 python3 lion3d.py 0 2>&1 | grep -E "^rendered|Traceback" >> lion/render.log; python3 /home/claude/hypotheticool-videos/pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/encode_done.py >> lion/render.log 2>&1
echo "ALL DONE $(date +%T)" >> lion/render.log
