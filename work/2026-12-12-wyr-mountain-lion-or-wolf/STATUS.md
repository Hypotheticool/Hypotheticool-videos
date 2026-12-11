# 2026-12-12-wyr-mountain-lion-or-wolf — status: RENDERING (started Fri 2026-12-11 06:17 ET)
Slot: Sat 2026-12-12 16:00 America/New_York (claim pipeline/claims/2026-12-12-1600.txt). Format would-you-rather.
Topic json: pipeline/topics/2026-12-12-wyr-mountain-lion-or-wolf.json (durs final, 48.0 s, cap_y 0.70). Research: pipeline/research/2026-12-12-wyr-mountain-lion-or-wolf.md.
Scene script: pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/lion3d.py (+ meta/ overlays -> copy each meta/s<i>/meta.json to /home/claude/b3d/lion/s<i>/). Uses kit.predator / kit.gait / kit.pose_key (new in pipeline/kit.py).
To resume: copy pipeline/kit.py, compose.py, audio_prep.py, lion3d.py to /home/claude/b3d (and engine.py, mg.py to /home/claude/pro), symlink assets, run
  python3 audio_prep.py pipeline/topics/2026-12-12-wyr-mountain-lion-or-wolf.json   (recreates /home/claude/b3d/lion/mix.wav)
  then for each remaining line L:  cd /home/claude/b3d && STEP=3 SAMPLES=6 python3 lion3d.py L   (lines 0 and 11: STEP=2)
  then python3 pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/encode_done.py  -> work/<slug>/shots/s<i>.mp4
  Already-encoded lines can be restored from work/<slug>/shots/s<i>.mp4 (ffmpeg -i s<i>.mp4 /home/claude/b3d/lion/s<i>/f_%04d.png).
Render: 540x960, 6 spp, motion blur, hook + loop on twos, the rest on threes (2-CPU budget), no Freestyle.
Done lines: 0-6, 9 (encoded); 7a and 8a rendered, 7b + 8b were OOM-killed (4 furred wolves) -> re-render with FURM=.35 (see pipeline lion/redo.sh logic). AFTER the main pass: re-render ALL of line 0 (STEP=2), shot 2a (SHOTS=2a STEP=3 ... lion3d.py 2) and ALL of line 3 (STEP=3), then re-encode s0 s2 s3 (delete their mp4s first).
