# 2026-12-10-pick-where-to-run-from-a-tsunami — status: RENDERING
Slot: Thu 2026-12-10 16:00 America/New_York (claim pipeline/claims/2026-12-10-1600.txt). Format pick-a-scenario.
Topic json: pipeline/topics/2026-12-10-pick-where-to-run-from-a-tsunami.json (durs final, 49.5 s). Research: pipeline/research/2026-12-10-pick-where-to-run-from-a-tsunami.md.
Scene script: pipeline/scenes/2026-12-10-pick-where-to-run-from-a-tsunami/tsunami3d.py -> copy to /home/claude/b3d/tsunami3d.py; copy board.png to /home/claude/b3d/tsunami/board.png;
copy meta/s<i>/meta.json to /home/claude/b3d/tsunami/s<i>/meta.json; run audio_prep.py on the topic json first (recreates /home/claude/b3d/tsunami/mix.wav).
Render (540x960, 8 spp, 2 bounces, motion blur, on twos, Freestyle ink on cast close-ups): cd /home/claude/b3d/tsunami && python3 ../tsunami3d.py <lines>
Encode finished lines: python3 pipeline/scenes/2026-12-10-pick-where-to-run-from-a-tsunami/encode_done.py
Done shots (encoded in work/2026-12-10-pick-where-to-run-from-a-tsunami/shots): none yet
Remaining lines: 0 1 2 3 4 5 6 7 8 9 10 11 12
Then: quality gate (sheet.py contact sheet), compose (python3 /home/claude/b3d/compose.py <topic json> <out.mp4>), publish.
