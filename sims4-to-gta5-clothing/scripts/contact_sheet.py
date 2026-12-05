"""python3 contact_sheet.py checks/ checks/sheet.png  -> one image, a row per render series (clay, harsh, tex, pose)."""
import sys, glob, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
rows = []
for tag in ('clay', 'harsh', 'tex', 'pose'):
    fs = sorted(glob.glob(os.path.join(d, f'{tag}_*.png')), key=lambda p: [0, -40, -35, 90, 180, 160].index(int(p.rsplit('_', 1)[1][:-4])))
    if fs: rows.append((tag, [Image.open(f).convert('RGB') for f in fs]))
w, h = rows[0][1][0].size; s = 0.5; tw, th = int(w * s), int(h * s)
sheet = Image.new('RGB', (tw * 4, th * len(rows)), (30, 30, 34)); dr = ImageDraw.Draw(sheet)
for r, (tag, ims) in enumerate(rows):
    for c, im in enumerate(ims): sheet.paste(im.resize((tw, th), Image.LANCZOS), (c * tw, r * th))
    dr.text((8, r * th + 6), tag, fill=(255, 255, 255))
sheet.save(out); print(out, sheet.size)
