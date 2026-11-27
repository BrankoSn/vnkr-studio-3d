import numpy as np, random
from PIL import Image, ImageFilter, ImageDraw
random.seed(11); np.random.seed(11)

def blur(a, r):
    im = Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.array(im).astype(np.float32)/255

def noise(h, w, cell):
    n = np.random.rand(h//cell+2, w//cell+2).astype(np.float32)
    return np.array(Image.fromarray((n*255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32)/255

def normal_from_height(hm, strength):
    gx = np.roll(hm, -1, 1) - np.roll(hm, 1, 1)
    gy = np.roll(hm, 1, 0) - np.roll(hm, -1, 0)
    n = np.stack([-gx*strength, -gy*strength, np.ones_like(hm)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8))

# ---------- houtvloer (vinyl, planken) ----------
PPM = 340; W, D = 6.0, 3.9
Wp, Hp = int(W*PPM), int(D*PPM)
PL, PW = 1.2, 0.18
cols = [np.array(c, np.float32) for c in [(128,92,56),(110,76,45),(142,104,66),(100,70,41),(120,84,51),(134,98,62)]]
img = np.zeros((Hp, Wp, 3), np.float32); height = np.zeros((Hp, Wp), np.float32)
yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
warp = noise(Hp, Wp, 90) * 14
grainA = 0.5 + 0.5*np.sin((yy*0.9 + warp*3.0))          # nerf, loopt langs x
grainB = noise(Hp, Wp//16+4, 3); grainB = np.array(Image.fromarray((grainB*255).astype(np.uint8)).resize((Wp, Hp), Image.BILINEAR)).astype(np.float32)/255
fine = np.random.rand(Hp, Wp).astype(np.float32)
rows = int(np.ceil(D/PW))
plank_id = np.zeros((Hp, Wp), np.int32); pid = 0
for r in range(rows):
    y0 = int(r*PW*PPM); y1 = min(Hp, int((r+1)*PW*PPM))
    x = -random.random()*PL
    while x < W:
        x0 = max(0, int(x*PPM)); x1 = min(Wp, int((x+PL)*PPM))
        base = random.choice(cols)*(0.9+0.2*random.random())
        pid += 1; shift = random.random()*60
        g = 0.5 + 0.5*np.sin((yy[y0:y1, x0:x1]*1.3 + warp[y0:y1, x0:x1]*0.5 + shift))
        img[y0:y1, x0:x1] = base*(0.93 + 0.10*g)[..., None]
        plank_id[y0:y1, x0:x1] = pid
        # kleine kwast/vlek per plank
        if random.random() < 0.10:
            cx, cy = random.randint(x0, max(x0+1, x1-1)), random.randint(y0+8, max(y0+9, y1-8))
            rr = random.randint(6, 12)
            ys, xs = np.ogrid[:Hp, :Wp]
            m = (((xs-cx)/(rr*2.2))**2 + ((ys-cy)/rr)**2) < 1
            img[m] *= 0.86
        x += PL
img *= (0.9 + 0.13*grainB + 0.06*fine)[..., None]
# naden + afschuining
edge = np.zeros((Hp, Wp), np.float32)
edge[:, 1:] += (plank_id[:, 1:] != plank_id[:, :-1]); edge[1:, :] += (plank_id[1:, :] != plank_id[:-1, :])
edge = np.clip(edge, 0, 1)
edge_b = np.clip(blur(edge, 1.2)*2.2, 0, 1)
img *= (1 - 0.55*edge_b)[..., None]
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save("textures/wood_planks.png")
height = 0.65 - 0.5*edge_b + 0.12*grainA*(plank_id % 3 == 0) + 0.08*fine
normal_from_height(blur(np.clip(height,0,1), 0.8), 6.0).save("textures/wood_planks_n.png")

# ---------- zwart tapijt (tegelbaar, 0.5 m) ----------
S = 1024
f = np.random.rand(S, S).astype(np.float32)
fibre = blur(f, 0.7); fibre2 = noise(S, S, 4); clump = noise(S, S, 40)
c = 0.045 + 0.05*fibre + 0.03*fibre2 + 0.025*clump
Image.fromarray((np.stack([c, c, c*1.05], -1).clip(0,1)*255).astype(np.uint8)).save("textures/carpet_black.png")
normal_from_height(blur(0.6*fibre + 0.4*fibre2, 0.6), 3.0).save("textures/carpet_black_n.png")

# ---------- ruw zwart geschilderd beton (kolommen) ----------
S = 1024
big = noise(S, S, 120); mid = noise(S, S, 20); sm = np.random.rand(S, S).astype(np.float32)
pits = (np.random.rand(S, S) > 0.9985).astype(np.float32); pits = blur(pits, 2.2)*6
c = 0.05 + 0.04*big + 0.035*mid + 0.02*sm - 0.05*np.clip(pits, 0, 1)
Image.fromarray((np.stack([c, c, c*1.03], -1).clip(0,1)*255).astype(np.uint8)).save("textures/concrete_dark.png")
normal_from_height(blur(0.5*mid + 0.3*sm + 0.3*np.clip(pits,0,1)*-1+0.3, 1.0), 4.0).save("textures/concrete_dark_n.png")

# ---------- witte wand (lichte pleister) ----------
c = 0.90 + 0.025*noise(S, S, 60) + 0.015*noise(S, S, 6) + 0.01*np.random.rand(S, S)
Image.fromarray((np.stack([c, c, c*0.99], -1).clip(0,1)*255).astype(np.uint8)).save("textures/plaster_white.png")

# ---------- grid ----------
G = 256; g = Image.new("RGB", (G, G), (245,242,235)); dg = ImageDraw.Draw(g)
for i in range(0, G+1, G//2): dg.line([(i,0),(i,G)], fill=(25,25,25), width=14); dg.line([(0,i),(G,i)], fill=(25,25,25), width=14)
g.save("textures/grid.png")

# ---------- lamp-afbeeldingen uit het lampenplan (lokale reserve) ----------
src = Image.open("reference/11 lampen layout.png").convert("RGBA"); k = 1.0275
crops = {"60x":(240,205,420,360),"T4c":(193,388,227,576),"F24x":(400,825,615,980),"F22x":(860,385,1135,615),"P300c":(825,878,1170,1092)}
for name,(a,b,c_,d) in crops.items():
    cr = src.crop((int(a*k),int(b*k),int(c_*k),int(d*k)))
    if name=="P300c": ImageDraw.Draw(cr).rectangle([int((1100-825)*k),int((1050-878)*k),cr.width,cr.height], fill=(255,255,255,255))
    bg = Image.new("RGBA", cr.size, (255,255,255,255)); bg.alpha_composite(cr)
    pad=24; out = Image.new("RGB",(cr.width+2*pad,cr.height+2*pad),(255,255,255)); out.paste(bg.convert("RGB"),(pad,pad)); out.save(f"web/lamps/{name}.png")
print("klaar")
