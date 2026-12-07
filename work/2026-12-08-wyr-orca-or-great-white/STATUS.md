# 2026-12-08-wyr-orca-or-great-white — status: DONE (video videos/2026-12-08-wyr-orca-or-great-white.mp4, 49.3 s)
Slot: Tue 2026-12-08 16:00 America/New_York (claim pipeline/claims/2026-12-08-1600.txt). Format would-you-rather.
Topic json: pipeline/topics/2026-12-08-wyr-orca-or-great-white.json (durs final, 49.35 s). Research: pipeline/research/2026-12-08-wyr-orca-or-great-white.md.
Scene script: pipeline/scenes/2026-12-08-wyr-orca-or-great-white/orca3d.py -> copy to /home/claude/b3d/orca3d.py (expects /home/claude/b3d kit + audio; run audio_prep.py on the topic json first to recreate /home/claude/b3d/orca/mix.wav).
Render (540x960, 12 spp (8 spp from line 2a on), motion blur, on twos), started 2026-12-07 ~8:15 AM ET in two processes:
  cd /home/claude/b3d/orca && python3 ../orca3d.py 0 1 2 3 4 5 ; python3 ../orca3d.py 6 7 8 9 10 11
Each line also needs /home/claude/b3d/orca/s<i>/meta.json (overlays) - see pipeline/scenes/2026-12-08-wyr-orca-or-great-white/meta/.
Done shots (encoded in work/2026-12-08-wyr-orca-or-great-white/shots):
Remaining lines: 0 1 2 3 4 5 6 7 8 9 10 11 (render: cd /home/claude/b3d/orca && python3 ../orca3d.py 0 1 2 3 4 5 6 7 8 9 10 11)
Then: quality gate, compose (python3 /home/claude/b3d/compose.py <topic json> <out.mp4>), publish.
