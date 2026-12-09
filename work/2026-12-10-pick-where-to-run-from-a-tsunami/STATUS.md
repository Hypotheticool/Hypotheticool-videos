# 2026-12-10-pick-where-to-run-from-a-tsunami — status: RENDERING
Slot: Thu 2026-12-10 16:00 America/New_York (claim pipeline/claims/2026-12-10-1600.txt). Format pick-a-scenario.
Topic json: pipeline/topics/2026-12-10-pick-where-to-run-from-a-tsunami.json (durs final, 49.5 s). Research: pipeline/research/2026-12-10-pick-where-to-run-from-a-tsunami.md.
Scene script: pipeline/scenes/2026-12-10-pick-where-to-run-from-a-tsunami/tsunami3d.py -> copy to /home/claude/b3d/tsunami3d.py; copy board.png to /home/claude/b3d/tsunami/board.png;
copy meta/s<i>/meta.json to /home/claude/b3d/tsunami/s<i>/meta.json; run audio_prep.py on the topic json first (recreates /home/claude/b3d/tsunami/mix.wav).
Render (540x960, 6 spp (line 0 at 8), adaptive .12, 2 bounces, motion blur, on twos, Freestyle ink on face close-ups 2a 4a 8a 9b):
  cd /home/claude/b3d/tsunami && SAMPLES=6 THR=.12 python3 ../tsunami3d.py <remaining lines>
Compose with HC_BLOOM=0.3 (bright sunset; topic json has cap_y 0.72).
Encode finished lines: python3 pipeline/scenes/2026-12-10-pick-where-to-run-from-a-tsunami/encode_done.py
Done shots (encoded in work/2026-12-10-pick-where-to-run-from-a-tsunami/shots): 0 1 2 3 4 5 6 7 8 (5a, 6a, 6b to re-render with the patched script: SHOTS=5a,6a,6b OVERWRITE=1)
Remaining lines: 9 10 11 12 (render running; updated 09:30 ET)
Then: quality gate (sheet.py contact sheet), compose (python3 /home/claude/b3d/compose.py <topic json> <out.mp4>), publish.
