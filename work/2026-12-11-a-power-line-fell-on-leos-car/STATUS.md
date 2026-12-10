# 2026-12-11-a-power-line-fell-on-leos-car — status: IN PROGRESS (rendering)
Slot: Fri 2026-12-11 16:00 America/New_York (claim pipeline/claims/2026-12-11-1600.txt). Format story.
Topic json: pipeline/topics/2026-12-11-a-power-line-fell-on-leos-car.json (durs final, 49.3 s, cap_y 0.70). Research: pipeline/research/2026-12-11-a-power-line-fell-on-leos-car.md.
Scene script: pipeline/scenes/2026-12-11-a-power-line-fell-on-leos-car/pline3d.py -> copy to /home/claude/b3d/pline3d.py (needs /home/claude/b3d kit + special/ + audio: run audio_prep.py on the topic json to recreate /home/claude/b3d/pline/mix.wav).
Overlays: copy pipeline/scenes/2026-12-11-a-power-line-fell-on-leos-car/meta/s<i>/meta.json to /home/claude/b3d/pline/s<i>/meta.json.
Render (540x960, 6 spp, motion blur, on twos, no Freestyle): cd /home/claude/b3d && python3 pline3d.py <lines...>
Done shots (encoded in work/2026-12-11-a-power-line-fell-on-leos-car/shots): 0 1 (to resume: extract frames with ffmpeg -i s<i>.mp4 /home/claude/b3d/pline/s<i>/f_%04d.png)
Remaining lines: 2 3 4 5 6 7 8 9 10 11 12 13 (render: cd /home/claude/b3d && python3 pline3d.py 2 3 4 5 6 7 8 9 10 11 12 13)
Then: quality gate, compose (python3 /home/claude/b3d/compose.py <topic json> <out.mp4>), publish.
