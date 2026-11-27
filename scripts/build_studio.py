"""VNKR studio 3D. Gebruik:
Blender -b --python build_studio.py -- <versie 1|2> <uitvoer.blend>
Assen: X = rechts (gezien vanaf de voorkant), Y = diepte (achterwand = +Y), Z = omhoog. Meters.
Versie 1 = hele studio. Versie 2 = enkel de witte box + plafondrig.
"""
import bpy, bmesh, math, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["1", "/tmp/studio.blend"]
VERSION = int(argv[0]); OUT = argv[1]
FLAGS = set(argv[2:]); WEB = "web" in FLAGS
import os
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, "..", "textures"); WEBDIR = os.path.join(HERE, "..", "web")
LAMP_ROOTS = []
GRIDPARENT = []
random.seed(7)

# ---------- maten (aannames staan in README.md) ----------
CEIL = 3.4          # plafondhoogte (schatting)
WALL_H = 2.7        # hoogte witte wanden
BOX_W = 6.0         # breedte box
BOX_Y0, BOX_Y1 = 0.5, 3.5   # rechterwand (3 m) van y=0.5..3.5, linkerwand (2.5 m) van y=1.0..3.5
FLOOR_Y0 = -0.4     # voorrand houtvloer

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
coll = scn.collection

# ---------- helpers ----------
def link(o, parent=None):
    coll.objects.link(o)
    if parent: o.parent = parent
    return o

def mesh_obj(name, verts, faces, mat=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    if mat: me.materials.append(mat)
    return link(o)

CUBE_F = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
def box(name, loc, size, mat, rot=(0, 0, 0)):
    sx, sy, sz = [s / 2 for s in size]
    v = [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),(-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]
    o = mesh_obj(name, v, CUBE_F, mat, loc)
    o.rotation_euler = rot
    me = o.data; uvl = me.uv_layers.new(name="UVMap"); half = (sx, sy, sz)
    for poly in me.polygons:
        n = poly.normal
        ax = (0, 1) if abs(n.z) > 0.5 else ((0, 2) if abs(n.y) > 0.5 else (1, 2))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = tuple((co[a] + half[a]) / (2 * half[a]) for a in ax)
    return o

def cyl(name, p1, p2, r, mat, seg=16):
    p1, p2 = Vector(p1), Vector(p2)
    L = (p2 - p1).length
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=L)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = (p1 + p2) / 2
    d = (p2 - p1).normalized()
    if abs(d.z) < 0.999:
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    elif d.z < 0:
        o.rotation_euler = (math.pi, 0, 0)
    return link(o)

def curtain(name, a, b, z0, z1, mat, amp=0.045, freq=0.17):
    """Gordijn tussen punt a en b (x,y), verticaal; plooien loodrecht op de lijn."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a; L = d.length; d.normalize()
    n = Vector((-d.y, d.x, 0))
    nx = max(2, int(L / 0.04)); nz = 6
    verts, faces = [], []
    for i in range(nx + 1):
        t = i / nx * L
        off = amp * math.sin(t * 2 * math.pi / freq) + amp * 0.4 * math.sin(t * 2 * math.pi / (freq * 2.7) + 1.3)
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            p = a + d * t + n * off
            verts.append((p.x, p.y, z))
    for i in range(nx):
        for j in range(nz):
            k = i * (nz + 1) + j
            faces.append((k, k + nz + 1, k + nz + 2, k + 1))
    o = mesh_obj(name, verts, faces, mat)
    for p in o.data.polygons: p.use_smooth = True
    return o

def look_at(o, target, track='-Z', up='Y'):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat(track, up).to_euler()

# ---------- materialen ----------
_mats = {}
def principled(name, color=(0.5,0.5,0.5,1), rough=0.6, metal=0.0, spec=0.5):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = spec
    _mats[name] = m
    return m

def uv_nodes(m, plane):
    """Object-coördinaten naar (u,v) volgens vlak: 'xy' vloer, 'yz' wand die naar X kijkt, 'xz' wand die naar Y kijkt."""
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    pairs = {"xy": ("X", "Y"), "yz": ("Y", "Z"), "xz": ("X", "Z")}[plane]
    nt.links.new(sep.outputs[pairs[0]], com.inputs["X"]); nt.links.new(sep.outputs[pairs[1]], com.inputs["Y"])
    return com.outputs[0]

def wood_floor():
    return tex_mat("wood", "wood_planks.png", "wood_planks_n.png", rough=0.42, nstrength=0.8)

def tex_mat(name, base, normal=None, rough=0.8, scale=(1, 1), nstrength=1.0, metal=0.0):
    if name in _mats: return _mats[name]
    m = principled(name, (1, 1, 1, 1), rough, metal); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale[0], scale[1], 1)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, base)); nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if normal:
        t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = bpy.data.images.load(os.path.join(TEX, normal)); t2.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], t2.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstrength
        nt.links.new(t2.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    _mats[name] = m
    return m

def concrete():
    if "concrete" in _mats: return _mats["concrete"]
    m = principled("concrete", rough=0.85); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    vec = uv_nodes(m, "xy")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 2.5; n1.inputs["Detail"].default_value = 8
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 9; n2.inputs["Detail"].default_value = 10; n2.inputs["Roughness"].default_value = 0.7
    for n in (n1, n2): nt.links.new(vec, n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.30, 0.30, 0.28, 1); ramp.color_ramp.elements[1].color = (0.56, 0.56, 0.53, 1); ramp.color_ramp.elements[0].position = 0.30; ramp.color_ramp.elements[1].position = 0.62
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = 'ADD'
    nt.links.new(n1.outputs["Fac"], mix.inputs[0]); nt.links.new(n2.outputs["Fac"], mix.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.5
    nt.links.new(mix.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.05
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def black_brick(plane="yz"):
    key = "brick_" + plane
    if key in _mats: return _mats[key]
    m = principled(key, rough=0.8); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    vec = uv_nodes(m, plane)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs["Color1"].default_value = (0.022, 0.022, 0.024, 1)
    br.inputs["Color2"].default_value = (0.040, 0.040, 0.042, 1)
    br.inputs["Mortar"].default_value = (0.012, 0.012, 0.012, 1)
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 0.40; br.inputs["Row Height"].default_value = 0.20
    nt.links.new(vec, br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8; bump.inputs["Distance"].default_value = 0.01
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(br.outputs["Fac"], inv.inputs[1]); nt.links.new(inv.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def carpet():
    if "carpet" in _mats: return _mats["carpet"]
    m = principled("carpet", rough=1.0); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    vec = uv_nodes(m, "xy")
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 300; n.inputs["Detail"].default_value = 3
    nt.links.new(vec, n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.045, 1); ramp.color_ramp.elements[1].color = (0.16, 0.16, 0.17, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m

def oak():
    if "oak" in _mats: return _mats["oak"]
    m = principled("oak", rough=0.4); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    vec = uv_nodes(m, "xy")
    br = nt.nodes.new("ShaderNodeTexBrick")  # lamellen van een butcher-block blad
    br.offset = 0.0
    br.inputs["Color1"].default_value = (0.50, 0.28, 0.09, 1); br.inputs["Color2"].default_value = (0.42, 0.22, 0.07, 1)
    br.inputs["Mortar"].default_value = (0.25, 0.13, 0.04, 1); br.inputs["Mortar Size"].default_value = 0.003
    br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.045
    nt.links.new(vec, br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m

def emissive(name, color=(1, 1, 1, 1), strength=20):
    key = f"{name}_{strength}"
    if key in _mats: return _mats[key]
    m = principled(key, (0, 0, 0, 1), 0.5)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = color; b.inputs["Emission Strength"].default_value = strength
    return m

def emissive_unique(color=(1, 1, 1, 1), strength=2.0):
    """Eigen materiaal per lamp (niet gedeeld), zodat de kijker elke lamp apart aan/uit en in kleur kan zetten."""
    m = bpy.data.materials.new("LAMPEM"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Roughness"].default_value = 0.5
    b.inputs["Emission Color"].default_value = color; b.inputs["Emission Strength"].default_value = strength
    return m

def grid_emissive(strength=2.2):
    if "gridemit" in _mats: return _mats["gridemit"]
    m = principled("gridemit", (1, 1, 1, 1), 0.6); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    img = bpy.data.images.load(os.path.join(TEX, "grid.png"))
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3, 3, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    _mats["gridemit"] = m
    return m

def glass():
    if "glass" in _mats: return _mats["glass"]
    m = principled("glass", color=(0.15, 0.17, 0.2, 1), rough=0.05)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.7; b.inputs["IOR"].default_value = 1.45
    return m

WHITE = tex_mat("wall_white", "plaster_white.png", None, rough=0.75, scale=(2, 1))
BLACK = principled("black", (0.012, 0.012, 0.013, 1), 0.7, 0.0, 0.25)
BLACKM = principled("black_metal", (0.02, 0.02, 0.022, 1), 0.35, 0.6)
CHROME = principled("rig_black", (0.025, 0.025, 0.028, 1), 0.45, 0.3) if WEB else principled("chrome", (0.85, 0.86, 0.88, 1), 0.12, 1.0)
CURT = principled("curtain", (0.008, 0.008, 0.010, 1), 0.95, 0.0, 0.1)
CEILM = principled("ceiling", (0.006, 0.006, 0.007, 1), 0.95, 0.0, 0.1)
CONC_COL = tex_mat("column", "concrete_dark.png", "concrete_dark_n.png", rough=0.9, scale=(1, 4), nstrength=0.7)
PAPER = principled("paper", (0.9, 0.9, 0.9, 1), 0.8)
DOORBLUE = principled("door_bluegrey", (0.11, 0.15, 0.20, 1), 0.5)
RED = principled("red", (0.6, 0.02, 0.02, 1), 0.4)
YELLOW = principled("yellow", (0.8, 0.6, 0.0, 1), 0.5)
GLASSM = glass()
SCREEN = principled("screen", (0.005, 0.005, 0.006, 1), 0.1)
WATER = principled("water", (0.7, 0.8, 0.9, 1), 0.05)
SILVER = principled("silver", (0.55, 0.55, 0.57, 1), 0.3, 1.0)

# ---------- ruimte: vloeren ----------
HALL = dict(x0=-3.0, x1=10.6, y0=-5.5, y1=3.7)
if VERSION == 1:
    # betonvloer buiten de box (hal + gang)
    box("FLOOR_concrete", ((HALL['x0']+HALL['x1'])/2, (HALL['y0']+HALL['y1'])/2, -0.025),
        (HALL['x1']-HALL['x0'], HALL['y1']-HALL['y0'], 0.05), concrete())
else:
    box("FLOOR_concrete", (3, 1.5, -0.025), (10, 9, 0.05), concrete())

# houtlook-vinylvloer van de box (iets uitstekend aan de voorkant)
box("FLOOR_wood", (BOX_W/2, (FLOOR_Y0 + BOX_Y1)/2, 0.004), (BOX_W, BOX_Y1 - FLOOR_Y0, 0.008), wood_floor())

# ---------- witte box ----------
T = 0.06
box("WALL_back", (BOX_W/2, BOX_Y1 + T/2, WALL_H/2), (BOX_W + 2*T, T, WALL_H), WHITE)
box("WALL_left", (-T/2, (1.0 + BOX_Y1)/2, WALL_H/2), (T, BOX_Y1 - 1.0, WALL_H), WHITE)      # 2,5 m
box("WALL_right", (BOX_W + T/2, (BOX_Y0 + BOX_Y1)/2, WALL_H/2), (T, BOX_Y1 - BOX_Y0, WALL_H), WHITE)  # 3 m
for n, (x, y0, y1) in {"left": (0, 1.0, BOX_Y1), "right": (BOX_W, BOX_Y0, BOX_Y1)}.items():
    pass
# plint
box("PLINTH_back", (BOX_W/2, BOX_Y1 - 0.01, 0.045), (BOX_W, 0.02, 0.09), principled("plinth", (0.85,0.85,0.83,1), 0.6))

# ---------- zwarte betonkolommen aan de voorhoeken ----------
for n, x in (("L", -0.05), ("R", BOX_W + 0.05)):
    box(f"COLUMN_{n}", (x, 0.15 if n == "L" else 0.0, CEIL/2), (0.42, 0.42, CEIL), CONC_COL)

# ---------- plafond, balken, akoestische panelen ----------
cx0, cx1 = (-3.0, 10.6) if VERSION == 1 else (-1.5, 7.5)
cy0, cy1 = (-5.5, 3.7) if VERSION == 1 else (-2.0, 4.0)
box("CEILING", ((cx0+cx1)/2, (cy0+cy1)/2, CEIL + 0.05), (cx1-cx0, cy1-cy0, 0.1), CEILM)
for i, y in enumerate([ -4.4, -2.2, 0.0, 1.9, 3.6 ]):
    if cy0 <= y <= cy1:
        box(f"BEAM_x{i}", ((cx0+cx1)/2, y, CEIL - 0.17), (cx1-cx0, 0.26, 0.34), CEILM)
for i, x in enumerate([-2.9, -1.2, 0.0, 1.5, 3.0, 4.5, 6.0, 7.6, 9.1, 10.5]):
    if cx0 <= x <= cx1:
        box(f"BEAM_y{i}", (x, (cy0+cy1)/2, CEIL - 0.14), (0.24, cy1-cy0, 0.28), CEILM)
# akoestische panelen (hangend tussen de balken)
pi = 0
for x in [-1.9, 0.7, 2.25, 3.75, 5.3, 6.8, 8.3, 9.8]:
    for y in [-3.3, -1.1, 0.9, 2.75]:
        if cx0 + 0.6 <= x <= cx1 - 0.6 and cy0 + 0.6 <= y <= cy1 - 0.4:
            box(f"ACOUSTIC_{pi}", (x, y, CEIL - 0.3), (1.0, 1.4, 0.07), principled("acoustic", (0.012,0.012,0.013,1), 1.0, 0.0, 0.1)); pi += 1

# ---------- rig met verchroomde buizen ----------
def pipe(p1, p2, r=0.024): return cyl("RIG_pipe", p1, p2, r, CHROME, 12)
for x in (0.9, 3.0, 5.1):
    pipe((x, -0.6, CEIL - 0.45), (x, BOX_Y1, CEIL - 0.45))
    for y in (0.0, 1.8, 3.3):
        pipe((x, y, CEIL - 0.45), (x, y, CEIL - 0.03), 0.012)        # ophangstangen
for y in (0.2, 3.0):
    pipe((-0.4, y, CEIL - 0.5), (BOX_W + 0.4, y, CEIL - 0.5))
for x in (-0.3, BOX_W + 0.3):
    pipe((x, -0.6, CEIL - 0.52), (x, BOX_Y1, CEIL - 0.52))

# ---------- lampen volgens lampenplan ----------
def plan_xy(px, py):
    return (px - 70) * BOX_W / 1870.0, BOX_Y1 - (py - 70) * BOX_W / 1870.0
GRID = principled("softbox_grid", (0.02, 0.02, 0.02, 1), 0.8)
FABRIC = principled("softbox_fabric", (0.02, 0.02, 0.022, 1), 0.9)
LGT_Z = CEIL - 0.75

def add_area(name, loc, size, power, color=(1, 0.93, 0.85), parent=None, shape='RECTANGLE'):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = shape
    ld.size = size[0];
    if shape == 'RECTANGLE': ld.size_y = size[1]
    ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc
    link(o, parent)
    return o

BLUE = principled("piping_blue", (0.02, 0.18, 0.75, 1), 0.5)
def frustum(name, w, h, d, k, bulge, mat, M=7, rings=8):
    """Taps toelopende softbox-body: voor (z=0) w x h, achter (z=d) k * groter; zijden bol."""
    pts = []
    for m in range(M): pts.append((-1 + 2*m/M, -1))
    for m in range(M): pts.append((1, -1 + 2*m/M))
    for m in range(M): pts.append((1 - 2*m/M, 1))
    for m in range(M): pts.append((-1, 1 - 2*m/M))
    P = len(pts); verts = []; faces = []
    for ri in range(rings + 1):
        t = ri / rings; sc = 1 + (k - 1) * t; b = bulge * math.sin(math.pi * t)
        for (u, v) in pts:
            if abs(u) == 1: uu, vv = u * (1 + b * (1 - v*v)), v
            else: uu, vv = u, v * (1 + b * (1 - u*u))
            verts.append((uu * w/2 * sc, vv * h/2 * sc, t * d))
    for ri in range(rings):
        for pi_ in range(P):
            a = ri*P + pi_; b2 = ri*P + (pi_+1) % P
            faces.append((a, b2, b2 + P, a + P))
    faces.append(tuple(range(rings*P + P - 1, rings*P - 1, -1)))
    o = mesh_obj(name, verts, faces, mat)
    for pl in o.data.polygons: pl.use_smooth = True
    return o

def softbox(name, loc, w, h, d, target, power, grid=True, k=0.4, bulge=0.08, piping=True, emit=2.0):
    """Softbox: taps toelopende, licht bolle body, witte diffuser, blauwe rand en grid; front kijkt (lokaal -Z) naar target."""
    root = bpy.data.objects.new(name, None); root.location = loc; link(root)
    frustum(name + "_body", w, h, d, k, bulge, FABRIC).parent = root
    box(name + "_diffuser", (0, 0, 0.012), (w*0.96, h*0.96, 0.006), emissive_unique((1, 0.95, 0.88, 1), emit)).parent = root
    if piping:
        t_ = 0.016
        for nm, loc_, sz in (("top", (0, h/2, 0), (w + t_, t_, 0.014)), ("bot", (0, -h/2, 0), (w + t_, t_, 0.014)),
                             ("l", (-w/2, 0, 0), (t_, h, 0.014)), ("r", (w/2, 0, 0), (t_, h, 0.014))):
            box(f"{name}_pipe_{nm}", loc_, sz, BLUE).parent = root
    if grid:
        cell = 0.065; nx = max(2, round(w / cell)); ny = max(2, round(h / cell)); gd = 0.07
        for i in range(1, nx):
            box(f"{name}_gv{i}", (-w/2 + w*i/nx, 0, -gd/2), (0.003, h*0.97, gd), GRID).parent = root
        for j in range(1, ny):
            box(f"{name}_gh{j}", (0, -h/2 + h*j/ny, -gd/2), (w*0.97, 0.003, gd), GRID).parent = root
    LAMP_ROOTS.append(root)
    cyl(name + "_yoke", (0, 0, d*1.0), (0, 0, d + 0.25), 0.012, BLACKM, 8).parent = root
    add_area(name + "_light", (0, 0, -0.06), (w*0.9, h*0.9), power, parent=root)
    look_at(root, target)
    return root

targets_floor = lambda x, y: (x * 0.5 + 3.0 * 0.5, y * 0.4 + 1.6 * 0.6, 0.5)

lights_def = []
# Amaran 60x met softbox-grid: 6 stuks, zijkanten
for px, py in [(350, 270), (1640, 270), (330, 490), (1640, 490), (330, 770), (1640, 770)]:
    x, y = plan_xy(px, py)
    softbox(f"LGT_60x_{int(px)}_{int(py)}", (x, y, LGT_Z), 0.62, 0.62, 0.45, targets_floor(x, y), 70, grid=True, k=0.36, bulge=0.10)
# Amaran F24x paneel met grid, voor
for px, py in [(510, 900), (1395, 900)]:
    x, y = plan_xy(px, py)
    softbox(f"LGT_F24x_{px}", (x, y, LGT_Z - 0.1), 0.65, 0.45, 0.10, (3.0, 2.0, 1.2), 40, grid=True, k=0.92, bulge=0.0, piping=False)
# Amaran F22x hangend softbox-scherm midden
x, y = plan_xy(1000, 500)
softbox("LGT_F22x", (x, y, LGT_Z + 0.1), 0.85, 0.85, 0.5, (x, y, 0), 65, grid=False, k=0.55, bulge=0.16)
# Grote grid-strip achteraan (plan: bovenaan)
x, y = plan_xy(958, 150)
softbox("LGT_back_strip", (x, y, LGT_Z + 0.1), 1.7, 0.45, 0.35, (x, y - 1.2, 0.6), 60, grid=True, k=0.55, bulge=0.07)
# P300c paneel met barndoors vooraan
x, y = plan_xy(1000, 1000)
p = softbox("LGT_P300c", (x, y, LGT_Z - 0.05), 0.5, 0.28, 0.09, (3.0, 2.2, 1.2), 35, grid=False, k=0.95, bulge=0.0, piping=False)
for s in (-1, 1):
    box(f"LGT_P300c_door{s}", (s*0.3, 0, -0.02), (0.01, 0.28, 0.14), BLACK, rot=(0, s*0.7, 0)).parent = p

# Amaran T4c buislampen: emissieve buizen (RGB, hier warm wit)
def tube(name, p1, p2, r=0.03, color=(1, 0.96, 0.9, 1), strength=30, power=60, light_size=None):
    t = cyl(name, p1, p2, r, emissive_unique(color, strength) if name.startswith("LGT_") else emissive("tube", color, strength), 12)
    if name.startswith("LGT_"): LAMP_ROOTS.append(t)
    if name.startswith("LGT_T4c"):
        dd = Vector(p2) - Vector(p1); Lt = dd.length; ax = 'x' if abs(dd.x) > abs(dd.y) else 'y'; c0 = (Vector(p1) + Vector(p2)) / 2
        n = int(Lt / 0.04); zc = c0.z - r - 0.035
        for i in range(n + 1):
            off = -Lt/2 + Lt*i/n
            loc_ = (c0.x + off, c0.y, zc) if ax == 'x' else (c0.x, c0.y + off, zc)
            sz = (0.004, 0.08, 0.07) if ax == 'x' else (0.08, 0.004, 0.07)
            GRIDPARENT.append((box(f"{name}_fin{i}", loc_, sz, GRID), t))
        for sgn in (-1, 1):
            loc_ = (c0.x, c0.y + sgn*0.04, zc) if ax == 'x' else (c0.x + sgn*0.04, c0.y, zc)
            sz = (Lt, 0.004, 0.07) if ax == 'x' else (0.004, Lt, 0.07)
            GRIDPARENT.append((box(f"{name}_rail{sgn}", loc_, sz, GRID), t))
    mid = ((p1[0]+p2[0])/2, (p1[1]+p2[1])/2, (p1[2]+p2[2])/2 - 0.1)
    L = (Vector(p2) - Vector(p1)).length
    ld = bpy.data.lights.new(name + "_l", 'AREA'); ld.shape = 'RECTANGLE'
    ld.size = L; ld.size_y = 0.12; ld.energy = power; ld.color = color[:3]
    lo = bpy.data.objects.new(name + "_l", ld); lo.location = mid
    d = Vector(p2) - Vector(p1)
    lo.rotation_euler = (0, 0, math.atan2(d.y, d.x))   # rechthoek lang langs buis, licht naar beneden (-Z)
    link(lo)
    return t
for px, py in [(375, 160), (1620, 160)]:
    x, y = plan_xy(px, py)
    tube(f"LGT_T4c_h_{px}", (x - 0.6, y, LGT_Z + 0.1), (x + 0.6, y, LGT_Z + 0.1), 0.03, (0.75, 0.85, 1, 1), 15, 25)
for px, py in [(210, 480), (595, 485), (1400, 485), (1785, 485)]:
    x, y = plan_xy(px, py)
    tube(f"LGT_T4c_v_{px}", (x, y - 0.6, LGT_Z), (x, y + 0.6, LGT_Z), 0.03, (0.8, 0.9, 1, 1), 15, 25)

# lange witte buis-LED's aan het plafond (fotos: 1 lange diagonaal + rij achteraan)
(not WEB) and tube("LED_long_1", (1.3, -2.6, CEIL - 0.18), (1.3, 3.4, CEIL - 0.18), 0.022, (1, 1, 1, 1), 40, 70)
(not WEB) and tube("LED_long_2", (4.7, -1.8, CEIL - 0.18), (4.7, 3.4, CEIL - 0.18), 0.022, (1, 1, 1, 1), 40, 60)
(not WEB) and tube("LED_long_front", (-1.0, -0.9, CEIL - 0.12), (7.2, -0.9, CEIL - 0.12), 0.022, (1, 1, 1, 1), 40, 80)
if VERSION == 1:
    tube("LED_long_corridor", (-1.5, -3.4, CEIL - 0.18), (-1.5, 3.2, CEIL - 0.18), 0.022, (1, 1, 1, 1), 40, 150)
    tube("LED_long_prod", (6.8, 3.0, CEIL - 0.12), (10.2, 3.0, CEIL - 0.12), 0.022, (1, 1, 1, 1), 40, 350)

# zachte vulverlichting zodat de renders leesbaar zijn (geen echte lamp)
add_area("FILL_hall", (3.5, -1.5, CEIL - 0.05), (8, 6), 90 if VERSION == 1 else 12, color=(0.9, 0.93, 1))
if VERSION == 1:
    add_area("FILL_corridor", (-1.5, 0, CEIL - 0.05), (2.2, 7), 150, color=(1, 0.95, 0.9))
    add_area("FILL_prod", (8.3, 1.5, CEIL - 0.05), (3.5, 3.5), 450, color=(0.95, 0.95, 1))

# ---------- vanaf hier alleen versie 1 ----------
def build_v1():
    # --- hal: buitenwanden zwart, gordijnen ---
    box("WALL_hall_front", (3.8, HALL['y0'] - 0.05, CEIL/2), (HALL['x1'] - HALL['x0'], 0.1, CEIL), CEILM)
    box("WALL_hall_right", (HALL['x1'] + 0.05, -0.9, CEIL/2), (0.1, HALL['y1'] - HALL['y0'], CEIL), CEILM)
    box("WALL_hall_back", (3.8, HALL['y1'] + 0.05, CEIL/2), (HALL['x1'] - HALL['x0'], 0.1, CEIL), CEILM)
    # --- gang links van de box ---
    GX0 = -2.8
    # bakstenen muur (zwart geschilderd) rechts van de gang, vlucht met de witte linkerwand
    box("WALL_brick_corridor", (0.1, (-3.5 + 1.0)/2, CEIL/2), (0.2, 1.0 + 3.5, CEIL - 0.0), black_brick("yz"))
    curtain("CURTAIN_hall_left", (0.3, -5.0), (0.3, 0.1), 0.0, CEIL - 0.15, CURT)
    # kolommen/muur tegenover: zwarte houten paneelwand met rek
    box("WALL_panel_left", (GX0 - 0.05, (-3.5 + 3.5)/2, CEIL/2), (0.1, 7.0, CEIL), BLACK)
    for i, y in enumerate([-3.2, -2.2, -1.2, -0.2, 0.8, 1.8, 2.8]):
        box(f"PANEL_frame_v{i}", (GX0 + 0.02, y, 1.2), (0.05, 0.07, 2.4), BLACK)
    for z in (0.4, 1.2, 2.0):
        box(f"PANEL_frame_h{int(z*10)}", (GX0 + 0.02, 0, z), (0.05, 7.0, 0.07), BLACK)
    # einde gang: zwart gordijn
    curtain("CURTAIN_corridor_end", (GX0, 3.5), (0.0, 3.5), 0.0, CEIL - 0.15, CURT)
    # ingang: wand met zwarte dubbele deur
    box("WALL_entrance", (-1.4, -3.55, CEIL/2), (2.8, 0.2, CEIL), black_brick("xz"))
    for i, xx in enumerate((-2.05, -0.75)):
        box(f"DOOR_double_{i}", (xx, -3.6, 1.1), (1.25, 0.06, 2.2), principled("door_black", (0.015,0.015,0.017,1), 0.6))
        for z in (0.7, 1.6):
            box(f"DOOR_bar_{i}_{int(z*10)}", (xx, -3.64, z), (0.55, 0.02, 0.04), BLACKM)
    box("DOOR_stripe", (-1.4, -3.9, 0.012), (2.4, 0.25, 0.024), principled("stripe", (0.7, 0.55, 0.0, 1), 0.6))
    # --- koffiehoekje: zwart kastje met eiken blad ---
    cx, cy = -0.38, -0.8
    box("COFFEE_cab_L", (cx, cy - 0.7, 0.45), (0.5, 0.04, 0.82), BLACK)
    box("COFFEE_cab_R", (cx, cy + 0.7, 0.45), (0.5, 0.04, 0.82), BLACK)
    box("COFFEE_cab_back", (cx + 0.24, cy, 0.45), (0.02, 1.44, 0.82), BLACK)
    box("COFFEE_cab_bottom", (cx, cy, 0.08), (0.5, 1.44, 0.03), BLACK)
    box("COFFEE_cab_shelf", (cx, cy + 0.2, 0.45), (0.5, 0.9, 0.03), BLACK)
    box("COFFEE_cab_div", (cx, cy - 0.28, 0.25), (0.5, 0.03, 0.4), BLACK)
    box("COFFEE_top", (cx, cy, 0.89), (0.58, 1.54, 0.04), oak())
    # koelkast (glazen deur), links in het kastje
    box("FRIDGE_body", (cx - 0.02, cy - 0.5, 0.45), (0.46, 0.46, 0.8), BLACK)
    box("FRIDGE_glass", (cx - 0.255, cy - 0.5, 0.45), (0.015, 0.4, 0.7), principled("fridge_glass", (0.02, 0.03, 0.04, 1), 0.04, 0.0, 1.0))
    for i in range(3):
        for j in range(2):
            cyl(f"FRIDGE_can_{i}{j}", (cx - 0.15, cy - 0.62 + j*0.12, 0.25 + i*0.17), (cx - 0.15, cy - 0.62 + j*0.12, 0.34 + i*0.17), 0.03, principled("can", (0.7,0.6,0.1,1), 0.3, 0.8), 10)
    # flessen in de vakken
    for k in range(8):
        for z in (0.12, 0.52):
            xb = cx - 0.05 + 0.1 * ((k % 2) - 0.5)
            yb = cy + 0.05 + (k // 2) * 0.1
            cyl(f"BOTTLE_{k}_{int(z*100)}", (xb, yb, z), (xb, yb, z + 0.21), 0.03, WATER, 10)
    box("BOX_tea_orange", (cx - 0.02, cy + 0.55, 0.14), (0.1, 0.16, 0.2), principled("box_orange", (0.8, 0.3, 0.05, 1), 0.6))
    box("BOX_tea_red", (cx - 0.02, cy + 0.38, 0.12), (0.1, 0.12, 0.16), principled("box_red", (0.45, 0.05, 0.05, 1), 0.6))
    # Nespresso, capsulerek, keukenrol, theedoos, glazen
    box("NESPRESSO_body", (cx + 0.1, cy - 0.45, 1.03), (0.12, 0.2, 0.24), BLACKM)
    box("NESPRESSO_base", (cx + 0.04, cy - 0.45, 0.92), (0.2, 0.2, 0.02), BLACKM)
    cyl("NESPRESSO_milk", (cx + 0.03, cy - 0.3, 0.91), (cx + 0.03, cy - 0.3, 1.05), 0.045, SILVER, 14)
    box("CAPSULE_rack", (cx + 0.12, cy - 0.15, 1.0), (0.1, 0.22, 0.2), BLACKM)
    cyl("PAPERROLL", (cx + 0.12, cy + 0.08, 0.91), (cx + 0.12, cy + 0.08, 1.12), 0.06, PAPER, 14)
    box("TEABOX", (cx + 0.1, cy + 0.45, 0.95), (0.14, 0.3, 0.1), principled("bamboo", (0.55, 0.38, 0.15, 1), 0.5))
    for i in range(5):
        for j in range(2):
            cyl(f"GLASS_{i}{j}", (cx - 0.12 + j*0.08, cy + 0.62 + i*0.0, 0.91), (cx - 0.12 + j*0.08, cy + 0.62, 1.02), 0.035, GLASSM, 12)
    # prullenbak + klein bakje
    box("BIN_big", (-0.22, cy + 1.2, 0.33), (0.28, 0.4, 0.66), BLACK)
    box("BIN_small", (-0.3, cy + 0.92, 0.2), (0.14, 0.2, 0.4), BLACK)
    # ingelijste cartoon aan de bakstenen muur
    box("FRAME_cartoon", (-0.005, cy + 0.38, 1.78), (0.03, 0.5, 0.62), principled("frame", (0.03, 0.03, 0.03, 1), 0.5))
    box("FRAME_cartoon_paper", (-0.022, cy + 0.38, 1.78), (0.01, 0.4, 0.52), PAPER)
    for i,(dy_,dz_,sy_,sz_) in enumerate([(-0.1,0.05,0.12,0.14),(0.08,0.12,0.1,0.1),(0.0,-0.12,0.3,0.05)]):
        box(f"CARTOON_art{i}", (-0.03, cy + 0.38 + dy_, 1.78 + dz_), (0.01, sy_, sz_), BLACK)
    # --- YT-set: bureau met 2 monitoren + stoel tegen de witte muur ---
    dx, dy = -0.45, 2.15
    box("DESK_top", (dx, dy, 0.74), (0.75, 1.6, 0.035), BLACK)
    for yy in (dy - 0.7, dy + 0.7):
        box(f"DESK_leg_{int(yy*10)}", (dx, yy, 0.37), (0.06, 0.06, 0.72), BLACKM)
        box(f"DESK_foot_{int(yy*10)}", (dx, yy, 0.03), (0.6, 0.06, 0.05), BLACKM)
    for i, yy in enumerate((dy - 0.3, dy + 0.35)):
        box(f"MONITOR_{i}", (dx + 0.22, yy, 1.05), (0.03, 0.62, 0.38), SCREEN)
        cyl(f"MONITOR_arm_{i}", (dx + 0.3, yy, 0.75), (dx + 0.25, yy, 0.9), 0.015, BLACKM, 8)
    box("KEYBOARD", (dx + 0.05, dy, 0.765), (0.14, 0.42, 0.015), BLACK)
    box("DESK_mat", (dx + 0.05, dy, 0.76), (0.5, 0.9, 0.006), principled("deskmat", (0.05, 0.05, 0.05, 1), 0.9))
    sx, sy = dx - 0.75, dy + 0.05
    box("CHAIR_seat", (sx, sy, 0.48), (0.5, 0.5, 0.08), BLACK)
    box("CHAIR_back", (sx - 0.24, sy, 0.85), (0.06, 0.45, 0.62), BLACK)
    box("CHAIR_head", (sx - 0.27, sy, 1.27), (0.06, 0.26, 0.2), BLACK)
    cyl("CHAIR_stem", (sx, sy, 0.1), (sx, sy, 0.45), 0.025, BLACKM, 8)
    for i in range(5):
        a = i * 2 * math.pi / 5
        cyl(f"CHAIR_leg_{i}", (sx, sy, 0.08), (sx + 0.3*math.cos(a), sy + 0.3*math.sin(a), 0.06), 0.02, BLACKM, 8)
    # --- rek met spullen (links, tegen paneelwand) en rollend kledingrek ---
    for i, yy in enumerate((-2.9, -2.1, -1.4)):
        box(f"RACK_crate_{i}", (GX0 + 0.4, yy, 0.18 + (i % 2)*0.36), (0.5, 0.6, 0.35), principled("crate", (0.03,0.03,0.035,1), 0.6))
    box("RACK_case", (GX0 + 0.35, -1.9, 0.9), (0.45, 0.55, 0.35), principled("flightcase", (0.35,0.35,0.37,1), 0.4, 0.7))
    box("RACK_weights", (GX0 + 0.35, -2.7, 0.2), (0.32, 0.32, 0.38), principled("hazard", (0.7, 0.55, 0.0, 1), 0.6))
    box("RACK_ladder_a", (GX0 + 0.22, -0.6, 1.0), (0.05, 0.05, 2.0), BLACKM)
    box("RACK_ladder_b", (GX0 + 0.22, -0.2, 1.0), (0.05, 0.05, 2.0), BLACKM)
    for z in (0.6, 1.2, 1.8):
        box(f"RACK_ladder_r{int(z*10)}", (GX0 + 0.22, -0.4, z), (0.04, 0.45, 0.04), BLACKM)
    box("RACK_garment_top", (-0.3, -2.4, 1.75), (0.03, 1.0, 0.03), BLACKM)
    box("RACK_garment_v1", (-0.3, -2.9, 0.88), (0.03, 0.03, 1.75), BLACKM)
    box("RACK_garment_v2", (-0.3, -1.9, 0.88), (0.03, 0.03, 1.75), BLACKM)
    box("RACK_garment_foot1", (-0.3, -2.9, 0.03), (0.5, 0.04, 0.04), BLACKM)
    box("RACK_garment_foot2", (-0.3, -1.9, 0.03), (0.5, 0.04, 0.04), BLACKM)
    # --- productiehoek rechts: zwarte gordijnen, tafel, kruk, blauwgrijze deur ---
    curtain("CURTAIN_prod_back", (6.4, 3.65), (HALL['x1'] - 0.0, 3.65), 0.0, CEIL - 0.15, CURT)
    curtain("CURTAIN_prod_right", (HALL['x1'] - 0.05, 3.65), (HALL['x1'] - 0.05, -0.8), 0.0, CEIL - 0.15, CURT)
    curtain("CURTAIN_prod_left", (6.5, 3.65), (6.5, 1.2), 0.0, CEIL - 0.15, CURT)
    curtain("CURTAIN_prod_front", (10.5, -0.8), (7.0, -0.8), 0.0, CEIL - 0.15, CURT) if False else None
    # deur (blauwgrijs) in een nis aan de achterkant, met brandblusser
    box("DOOR_frame", (9.3, 3.55, 1.05), (1.0, 0.12, 2.12), BLACK)
    d = box("DOOR_bluegrey", (9.05, 3.18, 1.0), (0.04, 0.9, 2.0), DOORBLUE, rot=(0, 0, math.radians(-12)))
    cyl("EXTINGUISHER", (8.2, 3.45, 0.1), (8.2, 3.45, 0.55), 0.07, RED, 14)
    # productietafel
    px, py = 8.4, 1.6
    for sx_ in (-0.5, 0.5):
        for sy_ in (-0.3, 0.3):
            cyl(f"PROD_leg_{sx_}_{sy_}", (px + sx_, py + sy_, 0.08), (px + sx_, py + sy_, 0.82), 0.02, BLACKM, 8)
            cyl(f"PROD_wheel_{sx_}_{sy_}", (px + sx_, py + sy_, 0.05), (px + sx_, py + sy_, 0.09), 0.045, BLACK, 10)
    box("PROD_body_L", (px - 0.5, py, 0.45), (0.02, 0.62, 0.7), BLACK)
    box("PROD_body_back", (px, py + 0.3, 0.45), (1.0, 0.02, 0.7), BLACK)
    box("PROD_shelf", (px, py, 0.4), (0.96, 0.58, 0.03), BLACK)
    box("PROD_top_frame", (px, py, 0.84), (1.1, 0.7, 0.04), BLACK)
    box("PROD_top_carpet", (px, py, 0.866), (1.1, 0.7, 0.012), carpet())
    box("PROD_monitor", (px + 0.1, py + 0.12, 1.2), (0.45, 0.03, 0.28), SCREEN, rot=(0, 0, math.radians(-8)))
    cyl("PROD_monitor_pole", (px + 0.1, py + 0.12, 0.87), (px + 0.1, py + 0.12, 1.1), 0.018, BLACKM, 8)
    box("PROD_ipad", (px - 0.3, py - 0.12, 0.92), (0.22, 0.17, 0.02), BLACK, rot=(math.radians(-25), 0, math.radians(20)))
    box("PROD_headphones", (px + 0.2, py + 0.05, 1.0), (0.18, 0.06, 0.16), BLACK)
    cyl("STOOL_seat", (px + 0.95, py - 0.25, 0.64), (px + 0.95, py - 0.25, 0.7), 0.18, principled("stool", (0.03, 0.03, 0.035, 1), 0.9), 20)
    cyl("STOOL_stem", (px + 0.95, py - 0.25, 0.04), (px + 0.95, py - 0.25, 0.64), 0.025, BLACKM, 10)
    cyl("STOOL_base", (px + 0.95, py - 0.25, 0.0), (px + 0.95, py - 0.25, 0.04), 0.22, BLACK, 20)

if VERSION == 1:
    build_v1()

# ---------- wereld, render-instellingen ----------
w = bpy.data.worlds.new("World"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.01, 0.012, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
scn.world = w
scn.render.engine = 'CYCLES'
scn.cycles.samples = 64
scn.cycles.use_denoising = True
scn.cycles.max_bounces = 6
scn.view_settings.view_transform = 'Filmic' if 'Filmic' in [i.identifier for i in scn.view_settings.bl_rna.properties['view_transform'].enum_items] else 'AgX'
scn.view_settings.look = 'None'
scn.render.resolution_x, scn.render.resolution_y = 900, 1200
scn.render.image_settings.file_format = 'PNG'
scn.unit_settings.system = 'METRIC'

# ---------- camera's op de standpunten van de foto's ----------
CAMS = {   # naam: (positie, doel, brandpunt mm)
    "01_inkom_dubbele_deur":   ((-1.45, -4.6, 1.35), (-1.45, -1.5, 1.1), 15),
    "02_inkom_na_dubbele_deur": ((-1.5, -3.2, 1.45), (-0.5, 2.5, 1.25), 15),
    "03_koffiehoekje":         ((-1.5, -2.5, 1.45), (-0.2, -0.6, 0.85), 15),
    "04_youtube_set":          ((-1.9, 0.0, 1.4), (-0.3, 2.0, 1.05), 15),
    "05_studio":               ((5.2, -3.6, 1.4), (8.6, 1.2, 1.15), 14),
    "06_productietafel":       ((7.0, -3.2, 1.4), (8.5, 2.3, 1.0), 14),
    "07_studio_muren":         ((-0.6, -5.0, 1.5), (3.4, 2.0, 1.5), 14),
    "08_studio_zelf":          ((3.0, -2.3, 1.3), (3.0, 2.0, 1.15), 14),
    "09_lampenplan":           ((3.0, 0.6, 1.3), (3.0, 3.0, 2.3), 14),
    "10_productietafel_dicht":  ((7.4, -0.5, 1.45), (8.5, 1.7, 0.95), 16),
}
if VERSION == 2:
    CAMS = {k: v for k, v in CAMS.items() if k.split("_")[0] in ("05", "08", "09")}
    CAMS["13_softbox_closeup"] = ((2.3, 1.5, 1.6), (0.9, 2.86, 2.6), 24)
    CAMS["14_tube_closeup"] = ((2.4, 2.0, 1.7), (1.0, 3.2, 2.7), 24)
    CAMS["11_rig_overzicht"] = ((3.0, -2.5, 1.7), (3.0, 1.5, 2.7), 14)
    CAMS["12_top_lampenplan"] = ((3.0, 1.75, 9.0), (3.0, 1.75, 0), 20)
for name, (loc, tgt, lens) in CAMS.items():
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'
    cd.clip_start = 0.05; cd.clip_end = 80
    co = bpy.data.objects.new("CAM_" + name, cd); co.location = loc
    link(co); look_at(co, tgt, '-Z', 'Y')
    if name.startswith("12"):
        co.rotation_euler = (0, 0, 0)
scn.camera = bpy.data.objects["CAM_" + list(CAMS)[0]]

bpy.context.view_layer.update()
for _c, _p in GRIDPARENT:
    _c.parent = _p; _c.matrix_parent_inverse = _p.matrix_world.inverted()
# ---------- lampen nummeren, benoemen en hotspots schrijven ----------
import json
MODELS = [("60x", "Amaran 60x"), ("back_strip", "Amaran 60x"), ("T4c", "Amaran T4c"), ("F24x", "Amaran F24x"), ("F22x", "Amaran F22x"), ("P300c", "Amaran P300c")]
KEY_OF = {"Amaran 60x": "60x", "Amaran T4c": "T4c", "Amaran F24x": "F24x", "Amaran F22x": "F22x", "Amaran P300c": "P300c"}
GROUP = {"Amaran 60x": 0, "Amaran T4c": 1, "Amaran F24x": 2, "Amaran F22x": 3, "Amaran P300c": 4}
def model_of(nm):
    for k, v in MODELS:
        if k in nm: return v
infos = [(model_of(o.name), o) for o in LAMP_ROOTS]
infos.sort(key=lambda t: (GROUP[t[0]], -round(t[1].location.y, 1), t[1].location.x))
INFO = {
 "60x": {"name": "Amaran 60x", "role": "Key / side light", "link": "https://amarancreators.com/pages/amaran-cob-60x-s",
   "photo": "https://cdn.shopify.com/s/files/1/0862/5432/1947/products/amaranCOB60xS-4.png?v=1710517405", "credit": "Photo: amaran COB 60x S (current version), amarancreators.com",
   "desc": "Ultra-compact 65 W bi-color point-source light with a Bowens mount (2,700-6,500 K, CRI 96+, TLCI 97+, about 6,000 lm). Here it is used with a grid softbox as a key and side light.",
   "note": "The studio unit may be the earlier COB 60x; the S version is shown."},
 "T4c": {"name": "Amaran T4c", "role": "Colored accent tube (45\u00b0 grid)", "link": "https://amarancreators.com/pages/amaran-t4c",
   "photo": "https://cdn.shopify.com/s/files/1/0862/5432/1947/files/amaran_T4c_b75ebd91-f8b4-42ec-abb1-e3bb982b10e4.png?v=1795074103", "credit": "Photo: amarancreators.com",
   "desc": "Lightweight 4-foot full-color RGBWW LED tube light (40 W, 2,500-7,500 K, CRI 95+, TLCI 98+) with battery operation and multiple mounting options. Used as a colored accent and rim light."},
 "F24x": {"name": "Amaran F24x (flexible LED mat)", "role": "Soft front fill", "link": "https://amarancreators.com/pages/amaran-f22x",
   "photo": "", "credit": "Illustration from the studio lighting plan",
   "desc": "Flexible LED fabric mat with a grid, used as a soft front fill from the left and right of the camera position.",
   "note": "The name 'F24x' could not be found in Amaran's catalogue (closest: F22x 2'x2' and F21x 2'x1'). Please confirm the exact model."},
 "F22x": {"name": "Amaran F22x", "role": "Overhead soft source", "link": "https://www.amarancreators.com/pages/amaran-f22x",
   "photo": "https://cdn.shopify.com/s/files/1/0862/5432/1947/files/F22x_ff9a33af-975c-43aa-8aa7-3167947fdf7e.png?v=1795074175", "credit": "Photo: amarancreators.com",
   "desc": "2'x2' ultra-light bi-color flexible LED mat (up to 200 W, 2,500-7,500 K, CRI 95+, TLCI 98+, 7,510 lux at 1 m). Hung above the set in a soft cover as a large overhead source."},
 "P300c": {"name": "Aputure Nova P300c", "role": "Frontal key light", "link": "https://aputure.com/nova-p300c-us",
   "photo": "https://cdn.shopify.com/s/files/1/1343/1935/files/NOVAP300c-2_9862608c-9182-459b-aabd-dbd48558fa10.png?v=1699441297", "credit": "Photo: aputure.com",
   "desc": "300 W RGBWW LED soft panel (2,000-10,000 K, CRI/TLCI 95+, 9,000 lux at 1 m, 120 degree beam) with barn doors, used as a frontal key light. Control via on-board, Sidus Mesh or 5-pin DMX512.",
   "note": "Discontinued; superseded by the Nova 1x1."},
}
HOT = []
for n, (model, o) in enumerate(infos, 1):
    o.name = f"LGT_{n:02d}_{model.replace(' ', '_')}"; o["lamp_no"] = n; o["lamp_model"] = model
    x, y, z = o.location
    x, y, z = o.location
    inf = INFO[KEY_OF[model]]
    bpy.context.view_layer.update()
    ems = []
    for ob in [o] + list(o.children_recursive):
        if ob.type == 'MESH':
            for slot in ob.material_slots:
                if slot.material and slot.material.name.startswith("LAMPEM") and slot.material not in ems: ems.append(slot.material)
    for k_, m_ in enumerate(ems): m_.name = f"LAMPEM_{n:02d}" + ("" if k_ == 0 else f"_{k_}")
    colorable = model in ("Amaran T4c", "Amaran P300c")
    wp = o.matrix_world.translation; fw = o.matrix_world.to_3x3() @ Vector((0, 0, -1)); fw.normalize()
    if model == "Amaran T4c": fw = Vector((0, 0, -1))
    ldir = [round(fw.x, 3), round(fw.z, 3), round(-fw.y, 3)]; lpos = [round(wp.x, 3), round(wp.z, 3), round(-wp.y, 3)]
    ldef = "#c8e0ff" if model == "Amaran T4c" else "#fff2e0"
    side = "Left" if x < 2.0 else ("Right" if x > 4.0 else "Center"); depth = "back" if y > 2.9 else ("front" if y < 1.0 else "middle")
    role = f"{side} {depth} - {inf['role']}"
    HOT.append({"n": n, "node": o.name, "model": model, "key": KEY_OF[model], "name": inf["name"], "description": inf["desc"],
                "role": role, "photo": inf["photo"], "photo_credit": inf["credit"], "link": inf["link"], "note": inf.get("note", ""),
                "pos": [round(x, 3), round(z + 0.25, 3), round(-y, 3)],
                "lightpos": lpos, "lightdir": ldir, "colorable": colorable, "color": ldef, "emat": f"LAMPEM_{n:02d}"})
if WEB:
    os.makedirs(WEBDIR, exist_ok=True)
    json.dump(HOT, open(os.path.join(WEBDIR, "hotspots.json"), "w"), ensure_ascii=False, indent=1)

FLAGS = set(argv[2:])
if "curtains" in FLAGS:
    # zwarte gordijnen voor de witte wanden: schuiven (frame 1 dicht -> frame 60 open) naar de kolommen links en rechts
    scn.frame_start, scn.frame_end = 1, 60
    ZT, ZB = 2.62, 0.01
    def u_path(pts):
        cum = [0.0]
        for a_, b_ in zip(pts[:-1], pts[1:]): cum.append(cum[-1] + math.hypot(b_[0]-a_[0], b_[1]-a_[1]))
        return cum
    def at(pts, cum, t, side):
        t = max(0.0, min(cum[-1], t))
        for k in range(len(pts) - 1):
            if t <= cum[k+1] + 1e-9:
                f = (t - cum[k]) / max(1e-9, cum[k+1] - cum[k]); a_, b_ = pts[k], pts[k+1]
                dx, dy = b_[0]-a_[0], b_[1]-a_[1]; L_ = math.hypot(dx, dy)
                n = (dy/L_*side, -dx/L_*side)
                return (a_[0] + dx*f, a_[1] + dy*f), n
        return pts[-1], (0, -1)
    def fold(t):
        return 0.045*math.sin(t*2*math.pi/0.17) + 0.018*math.sin(t*2*math.pi/0.46 + 1.3)
    def curtain_u(name, pts, side, open_k=0.085):
        """Twee delen per gordijn: zijkant (tot de hoek) en achterkant; zelfde morph, zodat ze samen naar de kolom schuiven."""
        cum = u_path(pts); L_ = cum[-1]; nx = int(L_ / 0.04); nz = 6; Ls = cum[1]
        iB = max(1, min(nx - 1, round(Ls / L_ * nx)))
        NK = 6
        def ring_at(sv, t, off):
            c = 1 - sv * (1 - open_k); p_, n_ = at(pts, cum, t * c, side); th = off * (1 + 1.4 * sv) + 0.06 * sv
            return p_, n_, th
        rings = []   # rings[k][i][j] k=0 dicht, k=1..NK tussenstanden tot open
        for k in range(NK + 1):
            sv = k / NK; rk = []
            for i in range(nx + 1):
                t = i / nx * L_; off = fold(t); p_, n_, th = ring_at(sv, t, off)
                rk.append([(p_[0] + n_[0]*th, p_[1] + n_[1]*th, ZB + (ZT - ZB) * j / nz) for j in range(nz + 1)])
            rings.append(rk)
        out = []
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
        fr = lambda k: 1 + round(59 * k / NK)
        for nm, (a_i, b_i) in ((name, (0, iB)), (name + "_back", (iB, nx))):
            faces = []
            vk = [[] for _ in range(NK + 1)]
            for k in range(NK + 1):
                for i in range(a_i, b_i + 1): vk[k] += rings[k][i]
            for i in range(b_i - a_i):
                for j in range(nz):
                    kk = i * (nz + 1) + j; faces.append((kk, kk + nz + 1, kk + nz + 2, kk + 1))
            o = mesh_obj(nm, vk[0], faces, CURT)
            for pl in o.data.polygons: pl.use_smooth = True
            o.shape_key_add(name="Basis"); keys = []
            for k in range(1, NK + 1):
                kb = o.shape_key_add(name=f"slide{k}")
                for idx, co in enumerate(vk[k]): kb.data[idx].co = co
                keys.append(kb)
            for k, kb in enumerate(keys, start=1):
                kb.value = 0.0; kb.keyframe_insert("value", frame=1)
                if k > 1: kb.value = 0.0; kb.keyframe_insert("value", frame=fr(k - 1))
                kb.value = 1.0; kb.keyframe_insert("value", frame=fr(k))
                if k < NK: kb.value = 0.0; kb.keyframe_insert("value", frame=fr(k + 1))
                kb.value = 0.0
            out.append(o)
        return out
    PL_ = [(0.10, 0.34), (0.10, 3.42), (3.00, 3.42)]
    PR_ = [(5.90, 0.26), (5.90, 3.42), (3.00, 3.42)]
    curtain_u("CURTAIN_left", PL_, +1)
    curtain_u("CURTAIN_right", PR_, -1)
    for nm, pts in (("L", PL_), ("R", PR_)):
        for si, (a_, b_) in enumerate(zip(pts[:-1], pts[1:])):
            cyl(f"CURTAIN_rail_{nm}" if si == 0 else f"CURTAIN_rail_back_{nm}", (a_[0], a_[1], 2.68), (b_[0], b_[1], 2.68), 0.015, BLACKM, 8)
    scn.frame_set(1)

if WEB:
    box("FLOOR_carpet_black", (3.0, 1.575, 0.017), (5.9, 3.75, 0.014), tex_mat("carpet_black", "carpet_black.png", "carpet_black_n.png", rough=1.0, scale=(12, 7.5), nstrength=1.2))
    exec(compile(open(os.path.join(HERE, "sets_web.py")).read(), "sets_web.py", "exec"), globals())
if WEB:   # webvariant: zonder dak, balken, akoestische panelen en grote betonplaat
    for o in list(bpy.data.objects):
        if o.name.startswith(("CEILING", "BEAM_", "ACOUSTIC", "FLOOR_concrete")):
            bpy.data.objects.remove(o, do_unlink=True)
    scn.render.film_transparent = True
for _im in bpy.data.images:
    if _im.source == "FILE": _im.pack()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
if WEB:
    bpy.ops.export_scene.gltf(filepath=OUT.replace(".blend", ".glb"), export_format='GLB', export_cameras=False, export_lights=False, export_animation_mode='SCENE', export_image_format='JPEG', export_jpeg_quality=78)
    import shutil; shutil.copy(OUT.replace(".blend", ".glb"), os.path.join(WEBDIR, "studio.glb"))
print("OPGESLAGEN", OUT, "objecten:", len(bpy.data.objects))
