"""encode every fully rendered line of the Moon Short to work/<slug>/shots/s<i>.mp4 (skips ones already encoded)"""
import json, math, os, subprocess
CFG = json.load(open('/home/claude/hypotheticool-videos/pipeline/topics/2026-12-13-what-if-the-moon-were-twice-as-close.json'))
OUT = '/home/claude/hypotheticool-videos/work/2026-12-13-what-if-the-moon-were-twice-as-close/shots'; ROOT = CFG['root']
done = []
for i, d in enumerate(CFG['durs']):
    nf = int(math.ceil((d + .75) * 24))
    if all(os.path.exists(f'{ROOT}/s{i}/f_{f:04d}.png') for f in range(1, nf + 1)):
        done.append(i); o = f'{OUT}/s{i}.mp4'
        if not os.path.exists(o):
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', f'{ROOT}/s{i}/f_%04d.png', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', o], check=True)
print('done lines:', done, 'remaining:', [i for i in range(len(CFG['durs'])) if i not in done])
