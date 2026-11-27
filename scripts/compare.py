"""python3 compare.py <renders-map> <uitvoermap>  -> foto | render naast elkaar"""
import sys, os, glob
from PIL import Image, ImageDraw, ImageOps
import re
ref = os.path.join(os.path.dirname(__file__), "..", "reference")
rend, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
photos = {re.match(r"\d+", os.path.basename(p)).group().zfill(2): p for p in glob.glob(ref + "/*.JPG")}
H = 1000
tiles = []
for r in sorted(glob.glob(rend + "/*.png")):
    key = os.path.basename(r)[:2]
    p = photos.get(key)
    if not p: continue
    a = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); b = Image.open(r).convert("RGB")
    a = a.resize((int(a.width * H / a.height), H)); b = b.resize((int(b.width * H / b.height), H))
    im = Image.new("RGB", (a.width + b.width + 10, H), (30, 30, 30)); im.paste(a, (0, 0)); im.paste(b, (a.width + 10, 0))
    d = ImageDraw.Draw(im); d.text((10, 10), "FOTO " + key, fill=(255, 255, 0)); d.text((a.width + 20, 10), "RENDER " + key, fill=(255, 255, 0))
    f = os.path.join(out, f"vergelijk_{key}.jpg"); im.save(f, quality=88); tiles.append(f)
print("\n".join(tiles))
