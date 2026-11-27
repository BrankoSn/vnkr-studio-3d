"""Texturen voor de set-voorbeelden: houtnerf, linnen, jute-vlecht, vilt, whiteboard met tekst."""
import numpy as np, random, math, os
from PIL import Image, ImageFilter, ImageDraw, ImageFont
random.seed(3); np.random.seed(3)
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")

def blur(a, r):
    return np.array(Image.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255
def noise(h, w, cx, cy=None):
    cy = cy or cx
    n = np.random.rand(h//cy + 3, w//cx + 3).astype(np.float32)
    return np.array(Image.fromarray((n*255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32)/255
def normal_from_height(hm, strength):
    gx = np.roll(hm, -1, 1) - np.roll(hm, 1, 1); gy = np.roll(hm, 1, 0) - np.roll(hm, -1, 0)
    n = np.stack([-gx*strength, -gy*strength, np.ones_like(hm)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(((n*0.5+0.5)*255).astype(np.uint8))
def save(arr, name): Image.fromarray((np.clip(arr, 0, 1)*255).astype(np.uint8)).save(os.path.join(T, name))

# ---------- houtnerf (tegelbaar, nerf langs x) ----------
def wood(name, c1, c2, S=1024, vertical=False):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    warp = noise(S, S, 220, 40)*18 + noise(S, S, 90, 12)*5
    ring = 0.5 + 0.5*np.sin(yy*0.22 + warp)             # jaarringen
    streak = noise(S, S, 160, 2); fine = noise(S, S, 60, 1)
    pores = (np.random.rand(S, S) > 0.992).astype(np.float32); pores = blur(pores, 1.0)*3
    t = np.clip(0.35 + 0.35*ring + 0.5*(streak - 0.5) + 0.2*(fine-0.5), 0, 1)
    c1, c2 = np.array(c1, np.float32), np.array(c2, np.float32)
    col = c1[None, None, :]*(1-t[..., None]) + c2[None, None, :]*t[..., None]
    col *= (1 - 0.25*np.clip(pores, 0, 1))[..., None]
    h = 0.5*ring + 0.5*streak - 0.3*np.clip(pores, 0, 1)
    if vertical: col = np.rot90(col); h = np.rot90(h)
    save(np.ascontiguousarray(col), name + ".png"); normal_from_height(blur(np.ascontiguousarray(h), 0.6), 2.5).save(os.path.join(T, name + "_n.png"))
wood("oak_grain", (0.36, 0.22, 0.10), (0.62, 0.42, 0.22))
wood("oak_grain_v", (0.36, 0.22, 0.10), (0.62, 0.42, 0.22), vertical=True)
wood("walnut_grain", (0.10, 0.055, 0.03), (0.26, 0.15, 0.08))
wood("oak_light", (0.52, 0.36, 0.2), (0.80, 0.62, 0.40))

# ---------- linnen (tegelbaar) ----------
S = 1024; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
weave = 0.5 + 0.25*np.sin(xx*1.1)*np.sin(yy*1.1) + 0.25*np.sin(xx*0.37 + noise(S, S, 30, 30)*6)
slub = noise(S, S, 2, 70)                          # verticale slubs
t = 0.55*weave + 0.45*slub
base = np.array([0.80, 0.72, 0.58], np.float32)
save(base[None, None, :]*(0.80 + 0.35*t)[..., None], "linen_weave.png")
normal_from_height(blur(weave*0.7 + slub*0.3, 0.5), 2.0).save(os.path.join(T, "linen_weave_n.png"))

# ---------- jute vlecht-kleed (rond, UV over de hele cirkel) ----------
S = 1024; c = S/2; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
r = np.sqrt((xx-c)**2 + (yy-c)**2)/c; th = np.arctan2(yy-c, xx-c)
Nr = 26; k = np.floor(r*Nr); f = r*Nr - k
braid = 0.5 + 0.5*np.sin(th*(70 + 2*k) + k*1.9 + f*4.6)
ringshade = 0.75 + 0.25*np.sin(f*math.pi)
n1 = noise(S, S, 5, 5)
dark = np.array([0.34, 0.24, 0.12], np.float32); light = np.array([0.66, 0.52, 0.32], np.float32)
col = dark[None, None, :]*(1-braid[..., None]) + light[None, None, :]*braid[..., None]
col *= (0.78 + 0.35*n1)[..., None]*ringshade[..., None]
save(col, "jute_braid.png"); normal_from_height(blur(braid*ringshade, 0.7), 3.0).save(os.path.join(T, "jute_braid_n.png"))

# ---------- grijs vilt ----------
S = 1024; fib = noise(S, S, 2, 2); fib2 = noise(S, S, 8, 8); big = noise(S, S, 120, 120)
g = 0.30 + 0.10*fib + 0.06*fib2 + 0.04*big
save(np.stack([g, g, g*1.02], -1), "felt_grey.png"); normal_from_height(blur(fib*0.7 + fib2*0.3, 0.6), 2.0).save(os.path.join(T, "felt_grey_n.png"))

# ---------- whiteboard met handschrift ----------
W, H = 1536, 1024
im = Image.new("RGB", (W, H), (231, 238, 238)); d = ImageDraw.Draw(im)
# lichte glans/gradient
for y in range(H): d.line([(0, y), (W, y)], fill=(231 - y//40, 238 - y//45, 238 - y//45))
fp = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"
def F(sz):
    try: return ImageFont.truetype(fp, sz)
    except Exception: return ImageFont.truetype("/System/Library/Fonts/Supplemental/Comic Sans MS Bold.ttf", sz)
blue, black, red = (28, 52, 130), (30, 30, 34), (190, 40, 40)
def line(xy, col, w=7):
    pts = [(x + random.uniform(-2, 2), y + random.uniform(-2, 2)) for x, y in xy]; d.line(pts, fill=col, width=w, joint="curve")
d.text((120, 70), "Workshop plan", font=F(110), fill=blue)
line([(120, 205), (520, 215), (900, 200)], blue, 8)
d.text((120, 270), "1  Brief the team", font=F(84), fill=black)
d.text((120, 380), "2  Shoot  (2 cams)", font=F(84), fill=black)
d.text((120, 490), "3  Edit + review", font=F(84), fill=black)
line([(90, 640), (700, 650)], red, 8)
d.text((120, 680), "Deadline:  Friday", font=F(90), fill=red)
# kader + pijl
line([(900, 290), (1400, 285), (1410, 560), (905, 570), (900, 290)], blue, 8)
d.text((960, 320), "KPIs", font=F(100), fill=blue); d.text((960, 440), "reach  +30%", font=F(66), fill=black)
line([(740, 400), (830, 392), (880, 420)], black, 8); line([(850, 400), (885, 422), (850, 445)], black, 8)
im = im.filter(ImageFilter.GaussianBlur(0.6)); im.save(os.path.join(T, "whiteboard.png"))
print("sets-texturen klaar")
