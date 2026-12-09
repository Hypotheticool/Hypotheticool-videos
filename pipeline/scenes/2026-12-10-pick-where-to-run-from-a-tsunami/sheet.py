import sys, glob, os
from PIL import Image, ImageDraw
fs = sorted(glob.glob(sys.argv[1]), key=lambda p: (int(os.path.basename(p).split('_')[0][1:]), os.path.basename(p)))
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6; w, h = 180, 320
rows = (len(fs) + cols - 1) // cols; im = Image.new('RGB', (cols * w, rows * (h + 16)), (20, 20, 20)); d = ImageDraw.Draw(im)
for k, f in enumerate(fs):
    t = Image.open(f).convert('RGB').resize((w, h)); x, y = k % cols * w, k // cols * (h + 16)
    im.paste(t, (x, y + 16)); d.text((x + 3, y + 2), os.path.basename(f)[:28], fill=(255, 255, 0))
im.save(sys.argv[2], quality=85); print(len(fs))
