# 2026-12-13-what-if-the-moon-were-twice-as-close — status: DONE (video videos/2026-12-13-what-if-the-moon-were-twice-as-close.mp4, 48.6 s)
Slot: Sun 2026-12-13 16:00 America/New_York (claim pipeline/claims/2026-12-13-1600.txt). Format what-if.
Topic json: pipeline/topics/2026-12-13-what-if-the-moon-were-twice-as-close.json (durs final, 48.6 s, cap_y 0.68). Research: pipeline/research/2026-12-13-what-if-the-moon-were-twice-as-close.md.
Scene script: pipeline/scenes/2026-12-13-what-if-the-moon-were-twice-as-close/moon2_3d.py (writes its own meta.json overlays into /home/claude/b3d/moon2/s<i>/).
To resume: copy pipeline/kit.py, compose.py, audio_prep.py, undraco.py, faces.py + moon2_3d.py to /home/claude/b3d (engine.py, mg.py to /home/claude/pro), symlink /home/claude/b3d/assets -> pipeline/assets, then
  cd /home/claude/b3d && python3 audio_prep.py /home/claude/hypotheticool-videos/pipeline/topics/2026-12-13-what-if-the-moon-were-twice-as-close.json   (recreates moon2/mix.wav; durs must stay identical)
  python3 moon2_3d.py <remaining lines>      (540x960, 8 spp, motion blur, lines 0/12 on twos, others on threes)
  python3 /home/claude/hypotheticool-videos/pipeline/scenes/2026-12-13-what-if-the-moon-were-twice-as-close/encode_done.py   -> work/2026-12-13-what-if-the-moon-were-twice-as-close/shots/s<i>.mp4
  Restore encoded lines: ffmpeg -i work/2026-12-13-what-if-the-moon-were-twice-as-close/shots/s<i>.mp4 /home/claude/b3d/moon2/s<i>/f_%04d.png
Then: quality gate, compose (HC_BLOOM=0.5 python3 /home/claude/b3d/compose.py <topic json> <out.mp4>), publish.

All 13 lines rendered and encoded to work/2026-12-13-what-if-the-moon-were-twice-as-close/shots/s0-s12.mp4 (4a, 6a, 7b, 10a, 11b re-rendered after the quality gate); composed with HC_BLOOM=0.5 compose.py.
