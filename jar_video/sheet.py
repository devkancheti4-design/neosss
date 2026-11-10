"""Contact sheet of rendered test frames:  python3 sheet.py <dir> [cols] [out.jpg]"""
import os, sys
from PIL import Image, ImageDraw
d = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 4
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(d, "_sheet.jpg")
fs = sorted(x for x in os.listdir(d) if x[0].isdigit() and x.endswith((".jpg", ".png")))
ims = [Image.open(os.path.join(d, x)).convert("RGB") for x in fs]
w, h = 640, 360
rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * w, rows * h), (40, 40, 40))
dr = ImageDraw.Draw(S)
for k, (im, name) in enumerate(zip(ims, fs)):
    x, y = (k % cols) * w, (k // cols) * h
    S.paste(im.resize((w, h)), (x, y))
    dr.rectangle([x, y, x + 70, y + 18], fill=(0, 0, 0)); dr.text((x + 4, y + 3), name.split(".")[0], fill=(255, 255, 0))
S.save(out, quality=88); print(out)
