# 2026-12-12-wyr-mountain-lion-or-wolf — status: DONE (video videos/2026-12-12-wyr-mountain-lion-or-wolf.mp4, 48.0 s)
Slot: Sat 2026-12-12 16:00 America/New_York (claim pipeline/claims/2026-12-12-1600.txt). Format would-you-rather.
Topic json: pipeline/topics/2026-12-12-wyr-mountain-lion-or-wolf.json (durs final, 48.0 s, cap_y 0.70). Research: pipeline/research/2026-12-12-wyr-mountain-lion-or-wolf.md.
Scene script: pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/lion3d.py (+ meta/ overlays -> copy each meta/s<i>/meta.json to /home/claude/b3d/lion/s<i>/). Uses kit.predator / kit.gait / kit.pose_key (new in pipeline/kit.py).
To resume: copy pipeline/kit.py, compose.py, audio_prep.py, lion3d.py to /home/claude/b3d (and engine.py, mg.py to /home/claude/pro), symlink assets, run
  python3 audio_prep.py pipeline/topics/2026-12-12-wyr-mountain-lion-or-wolf.json   (recreates /home/claude/b3d/lion/mix.wav)
  then for each remaining line L:  cd /home/claude/b3d && STEP=3 SAMPLES=6 python3 lion3d.py L   (lines 0 and 11: STEP=2)
  then python3 pipeline/scenes/2026-12-12-wyr-mountain-lion-or-wolf/encode_done.py  -> work/<slug>/shots/s<i>.mp4
  Already-encoded lines can be restored from work/<slug>/shots/s<i>.mp4 (ffmpeg -i s<i>.mp4 /home/claude/b3d/lion/s<i>/f_%04d.png).
Render: 540x960, 6 spp, motion blur, hook + loop on twos, the rest on threes (2-CPU budget), no Freestyle.

All 12 lines rendered and encoded to work/<slug>/shots/s0-s11.mp4 (line 0, 2a, line 3, 7b, 8b re-rendered after the quality gate; 7b/8b at FURM=.35 because 4 full-fur wolves ran out of memory); composed with HC_BLOOM=0.5 compose.py.
