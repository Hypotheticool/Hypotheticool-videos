#!/bin/bash
cd /home/claude/b3d
while ! grep -q "ALL DONE" lion/render.log; do sleep 20; done
ENC=/home/claude/hypotheticool-videos/pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/encode_done.py
SH=/home/claude/hypotheticool-videos/work/2026-12-12-wyr-mountain-lion-or-wolf/shots
run() {  # line shotname step furm
  echo "=== redo $2 start $(date +%T)" >> lion/render.log
  SHOTS=$2 STEP=$3 FURM=$4 SAMPLES=6 OVERWRITE=1 python3 lion3d.py $1 2>&1 | grep -E "^rendered|Traceback" >> lion/render.log
}
run 7 7b 3 .35; run 8 8b 3 .35
rm -f $SH/s7.mp4 $SH/s8.mp4; python3 $ENC >> lion/render.log 2>&1
run 0 0a 2 1; run 2 2a 3 1; run 3 3a 3 1; run 3 3b 3 1
rm -f $SH/s0.mp4 $SH/s2.mp4 $SH/s3.mp4; python3 $ENC >> lion/render.log 2>&1
echo "REDO DONE $(date +%T)" >> lion/render.log
