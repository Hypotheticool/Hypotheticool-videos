import json, sys, subprocess, os, numpy as np
topic, video, out, keep = sys.argv[1], sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4].split(',')]
d = json.load(open(topic)); durs = d['durs']; st = np.concatenate([[0], np.cumsum(durs)[:-1]])
tmp = out + '.parts'; os.makedirs(tmp, exist_ok=True); lst = []
for k, i in enumerate(keep):
    a, L = st[i], durs[i]; p = f'{tmp}/p{k:02d}.mp4'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{a:.3f}','-i',video,'-t',f'{L:.3f}','-af',f'afade=t=in:d=0.02,afade=t=out:st={L-0.03:.3f}:d=0.03',
        '-c:v','libx264','-crf','19','-preset','veryfast','-pix_fmt','yuv420p','-r','24','-c:a','aac','-b:a','160k','-ar','48000','-threads','1',p], check=True)
    lst.append(f"file '{p}'")
open(f'{tmp}/list.txt','w').write('\n'.join(lst))
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',f'{tmp}/list.txt','-c','copy','-movflags','+faststart',out], check=True)
print(out, round(sum(durs[i] for i in keep), 1))
