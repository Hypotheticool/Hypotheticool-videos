"""encode every fully rendered line of the tsunami Short to work/<slug>/shots/s<i>.mp4 (skips ones already encoded)"""
import json, math, os, subprocess
SL = '2026-12-10-pick-where-to-run-from-a-tsunami'
CFG = json.load(open(f'/home/claude/hypotheticool-videos/pipeline/topics/{SL}.json'))
OUT = f'/home/claude/hypotheticool-videos/work/{SL}/shots'; ROOT = CFG['root']; os.makedirs(OUT, exist_ok=True)
done = []
for i, d in enumerate(CFG['durs']):
    nf = int(math.ceil((d + .75) * 24))
    if all(os.path.exists(f'{ROOT}/s{i}/f_{f:04d}.png') for f in range(1, nf + 1)):
        done.append(i); o = f'{OUT}/s{i}.mp4'
        if not os.path.exists(o):
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', f'{ROOT}/s{i}/f_%04d.png', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', o], check=True)
print('done lines:', done, 'remaining:', [i for i in range(len(CFG['durs'])) if i not in done])
