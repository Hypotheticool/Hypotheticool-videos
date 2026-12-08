# 2026-12-09-what-if-earth-had-rings — status: RENDERING
Slot: Wed 2026-12-09 16:00 America/New_York (claim pipeline/claims/2026-12-09-1600.txt). Format what-if.
Topic json: pipeline/topics/2026-12-09-what-if-earth-had-rings.json (durs final, 49.4 s). Research: pipeline/research/2026-12-09-what-if-earth-had-rings.md.
Scene script: pipeline/scenes/2026-12-09-what-if-earth-had-rings/rings3d.py -> copy to /home/claude/b3d/rings3d.py (expects the /home/claude/b3d kit + /home/claude/pro engine;
run `python3 /home/claude/b3d/audio_prep.py <topic json>` first to recreate /home/claude/b3d/rings/mix.wav). The script writes each line's meta.json itself.
Render (540x960, 12 spp, motion blur, on twos), started 2026-12-08 ~5:58 AM ET in one process:
  cd /home/claude/b3d/rings && python3 ../rings3d.py            (all lines; or list lines: python3 ../rings3d.py 7 8 9)
Encode finished lines: python3 /home/claude/b3d/encode_done.py  -> work/2026-12-09-what-if-earth-had-rings/shots/s<i>.mp4
Done shots: lines 0-7 rendered + encoded (1a, 2a, 2b, 3b, 4a, 4b queued for re-render with fixes)
Remaining lines: 8-12 in progress (8a, 8b done); then re-render: cd /home/claude/b3d/rings && SHOTS=1a,2a,2b,3b,4a,4b,10a OVERWRITE=1 python3 ../rings3d.py 1 2 3 4 10
Then: quality gate, compose (python3 /home/claude/b3d/compose.py <topic json> <out.mp4>), publish.
