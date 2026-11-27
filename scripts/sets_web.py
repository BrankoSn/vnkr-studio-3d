# Wordt via exec() uitgevoerd vanuit build_studio.py (webvariant): diffusiepaneel + set-voorbeelden (gedetailleerd).
# Gebruikt helpers van build_studio.py: cyl, mesh_obj, link, curtain, principled, emissive, tex_mat, BLACK, BLACKM, WHITE, SILVER.
import bmesh
rnd = random.Random(11)

# =============================== hulpfuncties ===============================
def M(name, col, rough=0.6, metal=0.0, spec=0.5): return principled(name, (col[0], col[1], col[2], 1), rough, metal, spec)
def alpha_mat(name, col, alpha, rough=0.05):
    m = principled(name, (col[0], col[1], col[2], 1), rough, 0.0, 1.0); m.surface_render_method = 'BLENDED'
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha; return m
def grp(root, name, x, y, z=0.0, yaw=0.0):
    e = bpy.data.objects.new(name, None); e.location = (x, y, z); e.rotation_euler = (0, 0, yaw); link(e); e.parent = root; return e
def put(o, parent): o.parent = parent; return o
def new_set(key):
    r = bpy.data.objects.new("SET_" + key, None); link(r); return r

def planar_uv(me, uvs=None, shift=(0.0, 0.0)):
    """UV per vlak langs de dominante normaal. uvs=None: 0..1 over het object; anders meters*uvs."""
    uvl = me.uv_layers.new(name="UVMap")
    mn = [min(v.co[i] for v in me.vertices) for i in range(3)]; mx = [max(v.co[i] for v in me.vertices) for i in range(3)]
    dim = [max(1e-6, mx[i] - mn[i]) for i in range(3)]
    for poly in me.polygons:
        n = poly.normal
        ax = (0, 1) if abs(n.z) >= max(abs(n.x), abs(n.y)) else ((0, 2) if abs(n.y) >= abs(n.x) else (1, 2))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if uvs: uvl.data[li].uv = (co[ax[0]] * uvs + shift[0], co[ax[1]] * uvs + shift[1])
            else: uvl.data[li].uv = ((co[ax[0]] - mn[ax[0]]) / dim[ax[0]] + shift[0], (co[ax[1]] - mn[ax[1]]) / dim[ax[1]] + shift[1])

def bm_obj(bm, name, mat, loc=(0, 0, 0), rot=(0, 0, 0), uvs=None, shift=(0.0, 0.0), smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    me.update()
    for p_ in me.polygons: p_.use_smooth = smooth
    planar_uv(me, uvs, shift)
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; return link(o)

def rbox(name, loc, size, mat, r=0.008, seg=2, rot=(0, 0, 0), uvs=None, shift=(0.0, 0.0), bend=0.0, smooth=False):
    """Afgeronde doos. bend: buigt de plaat langs y (x verschuift met (y/halve breedte)^2)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bend:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=12, use_grid_fill=True)
        hw = size[1] / 2
        for v in bm.verts: v.co.x += bend * (v.co.y / hw) ** 2
    elif r > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, min(size) / 2 - 1e-4), segments=seg, profile=0.5, affect='EDGES')
    return bm_obj(bm, name, mat, loc, rot, uvs, shift, smooth or bool(bend))

def lathe(name, profile, mat, loc=(0, 0, 0), seg=40, closed=False, uvs=None, rot=(0, 0, 0)):
    """Draaiing van profiel [(r, z), ...] om de z-as."""
    bm = bmesh.new(); rings = []
    for (r_, z_) in profile:
        if r_ < 1e-6: rings.append([bm.verts.new((0, 0, z_))])
        else: rings.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / seg), r_ * math.sin(2 * math.pi * k / seg), z_)) for k in range(seg)])
    pairs = list(zip(rings[:-1], rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for A, B in pairs:
        if len(A) == 1 and len(B) == 1: continue
        if len(A) == 1:
            for k in range(seg): bm.faces.new((A[0], B[(k + 1) % seg], B[k]))
        elif len(B) == 1:
            for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[0]))
        else:
            for k in range(seg): bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm_obj(bm, name, mat, loc, rot, uvs, smooth=True)

def rod(name, p1, p2, r1, mat, r2=None, seg=12):
    p1, p2 = Vector(p1), Vector(p2); Lr = (p2 - p1).length
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=(r2 if r2 is not None else r1), depth=Lr)
    d = (p2 - p1).normalized(); rot = (0, 0, 0)
    if abs(d.z) < 0.999: rot = tuple(d.to_track_quat('Z', 'Y').to_euler())
    elif d.z < 0: rot = (math.pi, 0, 0)
    return bm_obj(bm, name, mat, tuple((p1 + p2) / 2), rot, smooth=True)

def ball(name, loc, r, mat, seg=14):
    return lathe(name, [(0, loc[2] - r)] + [(r * math.sin(a), loc[2] - r * math.cos(a)) for a in [math.pi * i / 8 for i in range(1, 8)]] + [(0, loc[2] + r)], mat, (loc[0], loc[1], 0), seg)

def disc(name, loc, r, thick, mat, bevel=0.01, seg=72, uvs=None):
    b = min(bevel, thick / 2 - 1e-4, r / 2)
    prof = [(0, thick), (r - b, thick), (r - b * 0.3, thick - b * 0.3), (r, thick - b), (r, b), (r - b * 0.3, b * 0.3), (r - b, 0), (0, 0)]
    return lathe(name, prof, mat, loc, seg, uvs=uvs)

# =============================== materialen ===============================
OAKM = tex_mat("t_oak", "oak_grain.png", "oak_grain_n.png", rough=0.42, nstrength=0.7)
OAKV = tex_mat("t_oak_v", "oak_grain_v.png", "oak_grain_v_n.png", rough=0.45, nstrength=0.7)
WALN = tex_mat("t_walnut", "walnut_grain.png", "walnut_grain_n.png", rough=0.32, nstrength=0.5)
OAKL = tex_mat("t_oak_light", "oak_light.png", "oak_light_n.png", rough=0.4, nstrength=0.6)
LINENM = tex_mat("t_linen", "linen_weave.png", "linen_weave_n.png", rough=1.0, nstrength=0.8)
JUTE = tex_mat("t_jute", "jute_braid.png", "jute_braid_n.png", rough=1.0, nstrength=1.6)
FELT = tex_mat("t_felt", "felt_grey.png", "felt_grey_n.png", rough=1.0, nstrength=1.0)
WBTEX = tex_mat("t_whiteboard", "whiteboard.png", None, rough=0.10)
CHAIR_B = M("chair_black", (0.016, 0.016, 0.018), 0.55, 0.0, 0.35); FABRIC_B = M("chair_fabric", (0.03, 0.03, 0.034), 0.95, 0.0, 0.1)
LEAF1 = M("leaf_green_a", (0.045, 0.19, 0.06), 0.5); LEAF2 = M("leaf_green_b", (0.07, 0.26, 0.08), 0.5); STEM = M("stem_green", (0.09, 0.20, 0.07), 0.6)
POT = M("pot_stone", (0.72, 0.69, 0.64), 0.85); SOIL = M("soil", (0.04, 0.03, 0.025), 1.0)
ALU = M("alu_brushed", (0.62, 0.63, 0.65), 0.35, 1.0); TAPE = M("tape_yellow", (0.88, 0.68, 0.0), 0.7)
GLASSA = alpha_mat("glass_clear", (0.82, 0.9, 0.94), 0.28); BOTTLEM = alpha_mat("bottle_clear", (0.7, 0.85, 0.95), 0.35)
CAP_B = M("cap_blue", (0.05, 0.25, 0.75), 0.4); PAPER_W = M("paper_white", (0.93, 0.93, 0.92), 0.9)
CERAM = M("ceramic_white", (0.93, 0.93, 0.92), 0.3); COFFEE = M("coffee", (0.07, 0.04, 0.02), 0.3)
WARM = emissive("warm_led", (1, 0.72, 0.4, 1), 3.0)
BACKDROP = M("SETMAT_backdrop", (0.52, 0.54, 0.57), 0.9, 0.0, 0.1)
KGLOW = emissive("SETMAT_keynote_glow", (0.45, 0.1, 0.9, 1), 4.0)
MIC_B = M("mic_body", (0.03, 0.03, 0.035), 0.4, 0.5); MIC_S = M("mic_screen", (0.5, 0.5, 0.52), 0.3, 1.0); FOAM = M("mic_foam", (0.02, 0.02, 0.022), 1.0)
def screen_mat():
    m = principled("screen_logo", (1, 1, 1, 1), 0.4); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, "screen.png"))
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.2
    return m
SCREENM = screen_mat()

# =============================== onderdelen ===============================
def broadcast_mic(parent, name, x, y, z, yaw):
    """Dynamische broadcast-mic met schuimkap, yoke en mount; kijkt (lokaal +x) in de richting yaw."""
    g = grp(parent, name, x, y, z, yaw)
    put(lathe(name + "_body", [(0.0, 0.0), (0.028, 0.0), (0.033, 0.03), (0.033, 0.13), (0.03, 0.15), (0.0, 0.15)], MIC_B, (0.0, 0, 0), 28, rot=(0, math.pi/2, 0)), g)
    put(lathe(name + "_grille", [(0.0, 0.15), (0.036, 0.15), (0.042, 0.17), (0.042, 0.215), (0.036, 0.235), (0.0, 0.24)], MIC_S, (0, 0, 0), 28, rot=(0, math.pi/2, 0)), g)
    put(lathe(name + "_foam", [(0.0, 0.16), (0.04, 0.16), (0.046, 0.18), (0.046, 0.215), (0.0, 0.215)], FOAM, (0, 0, 0), 28, rot=(0, math.pi/2, 0)), g)
    for sy in (-1, 1): put(rbox(f"{name}_yoke{sy}", (0.07, sy * 0.05, -0.02), (0.016, 0.006, 0.10), MIC_B, r=0.002, seg=1), g)
    put(rbox(name + "_yoke_bar", (0.07, 0, -0.07), (0.018, 0.11, 0.012), MIC_B, r=0.003, seg=1), g)
    put(rod(name + "_stem", (0.07, 0, -0.07), (0.07, 0, -0.12), 0.011, MIC_B), g)
    return g
def boom_arm(root, name, base, end, side=1):
    """Scharnierarm met klem, twee armen, veren en scharnierkogels."""
    bx, by, bz = base; ex, ey, ez = end
    put(rbox(name + "_clamp", (bx, by, bz - 0.015), (0.07, 0.05, 0.05), BLACKM, r=0.006), root)
    put(rbox(name + "_clamp_screw", (bx, by, bz - 0.05), (0.02, 0.02, 0.05), BLACKM, r=0.004, seg=1), root)
    top = (bx, by, bz + 0.20)
    put(rod(name + "_post", (bx, by, bz + 0.01), top, 0.013, BLACKM), root)
    mid = ((bx + ex) / 2 + 0.0, (by + ey) / 2 + 0.0, max(bz, ez) + 0.30)
    put(ball(name + "_joint1", top, 0.02, BLACKM), root); put(rod(name + "_arm1", top, mid, 0.011, BLACKM), root)
    put(rod(name + "_spring1", (top[0] + 0.012, top[1], top[2]), (mid[0] + 0.012, mid[1], mid[2]), 0.004, ALU, seg=6), root)
    put(ball(name + "_joint2", mid, 0.018, BLACKM), root); put(rod(name + "_arm2", mid, end, 0.010, BLACKM), root)
    put(rod(name + "_spring2", (mid[0] - 0.012, mid[1], mid[2]), (ex - 0.012, ey, ez), 0.004, ALU, seg=6), root)
def dining_chair(root, name, x, y, yaw):
    g = grp(root, name, x, y, 0, yaw)
    put(rbox(name + "_seat", (0, 0, 0.455), (0.46, 0.45, 0.05), CHAIR_B, r=0.018, seg=3), g)
    put(rbox(name + "_back", (-0.215, 0, 0.72), (0.035, 0.44, 0.34), CHAIR_B, bend=0.05, rot=(0, -0.16, 0)), g)
    for sy in (-1, 1):
        put(rod(f"{name}_rleg{sy}", (-0.20, sy * 0.19, 0.0), (-0.22, sy * 0.19, 0.62), 0.012, BLACKM, 0.014), g)
        put(rod(f"{name}_fleg{sy}", (0.23, sy * 0.21, 0.0), (0.19, sy * 0.18, 0.44), 0.011, BLACKM, 0.014), g)
    put(rod(name + "_str1", (-0.20, -0.19, 0.18), (0.23, -0.2, 0.18), 0.006, BLACKM, seg=8), g); put(rod(name + "_str2", (-0.20, 0.19, 0.18), (0.23, 0.2, 0.18), 0.006, BLACKM, seg=8), g)
    return g
def office_chair(root, name, x, y, yaw):
    g = grp(root, name, x, y, 0, yaw)
    for i in range(5):
        a = i * 2 * math.pi / 5; arm = grp(g, f"{name}_star{i}", 0, 0, 0.075, a)
        put(rbox(f"{name}_starleg{i}", (0.15, 0, 0), (0.30, 0.045, 0.028), CHAIR_B, r=0.01, seg=2), arm)
        put(rod(f"{name}_caster_h{i}", (0.30, 0, -0.005), (0.30, 0, -0.05), 0.012, BLACKM), arm)
        put(rbox(f"{name}_caster{i}", (0.30, 0, -0.05), (0.03, 0.035, 0.04), CHAIR_B, r=0.01, seg=2), arm)
    put(rod(name + "_lift", (0, 0, 0.08), (0, 0, 0.40), 0.026, BLACKM, 0.022), g)
    put(lathe(name + "_cover", [(0.036, 0.15), (0.04, 0.17), (0.036, 0.19), (0.04, 0.21), (0.036, 0.23), (0.04, 0.25), (0.036, 0.27)], CHAIR_B, (0, 0, 0), 16), g)
    put(rbox(name + "_mech", (0, 0, 0.415), (0.26, 0.22, 0.05), CHAIR_B, r=0.015), g)
    put(rbox(name + "_seat", (0.02, 0, 0.47), (0.50, 0.50, 0.075), FABRIC_B, r=0.03, seg=3), g)
    put(rod(name + "_backpost1", (-0.10, -0.12, 0.43), (-0.25, -0.12, 0.62), 0.012, BLACKM), g); put(rod(name + "_backpost2", (-0.10, 0.12, 0.43), (-0.25, 0.12, 0.62), 0.012, BLACKM), g)
    put(rbox(name + "_back", (-0.27, 0, 0.82), (0.06, 0.46, 0.50), FABRIC_B, bend=0.045, rot=(0, -0.13, 0)), g)
    for sy in (-1, 1):
        put(rod(f"{name}_armpost{sy}", (0.0, sy * 0.26, 0.46), (0.0, sy * 0.26, 0.62), 0.012, BLACKM), g)
        put(rbox(f"{name}_armpad{sy}", (0.03, sy * 0.26, 0.64), (0.30, 0.06, 0.03), CHAIR_B, r=0.012, seg=2), g)
    return g
def bar_stool(root, name, x, y, yaw, backrest=True):
    g = grp(root, name, x, y, 0, yaw)
    put(lathe(name + "_seat", [(0, 0.78), (0.16, 0.78), (0.19, 0.77), (0.20, 0.74), (0.19, 0.715), (0.17, 0.71), (0, 0.71)], CHAIR_B, (0, 0, 0), 40), g)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        put(rod(f"{name}_leg{i}", (0.13 * math.cos(a), 0.13 * math.sin(a), 0.71), (0.235 * math.cos(a), 0.235 * math.sin(a), 0.0), 0.016, BLACKM, 0.012), g)
    put(lathe(name + "_ring", [(0.185 + 0.011 * math.cos(t), 0.33 + 0.011 * math.sin(t)) for t in [2 * math.pi * k / 8 for k in range(8)]], BLACKM, (0, 0, 0), 40, closed=True), g)
    if backrest:
        for sy in (-1, 1): put(rod(f"{name}_bpost{sy}", (-0.15, sy * 0.13, 0.76), (-0.19, sy * 0.15, 0.98), 0.011, BLACKM), g)
        put(rbox(name + "_back", (-0.205, 0, 1.0), (0.04, 0.36, 0.17), CHAIR_B, bend=0.045, rot=(0, -0.1, 0)), g)
    return g
def round_table(root, name, x, y, r, h, top_mat, leg_mat, legs="wood"):
    g = grp(root, name, x, y)
    put(disc(name + "_top", (0, 0, h - 0.04), r, 0.04, top_mat, bevel=0.012, uvs=1.0), g)
    put(lathe(name + "_apron", [(r - 0.10, h - 0.04), (r - 0.10, h - 0.09), (r - 0.13, h - 0.09), (r - 0.13, h - 0.04)], leg_mat, (0, 0, 0), 48, closed=True), g)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        if legs == "wood": put(rod(f"{name}_leg{i}", ((r - 0.14) * math.cos(a), (r - 0.14) * math.sin(a), h - 0.08), ((r + 0.08) * math.cos(a) * 0.95, (r + 0.08) * math.sin(a) * 0.95, 0), 0.028, leg_mat, 0.018), g)
        else: put(rod(f"{name}_leg{i}", ((r - 0.12) * math.cos(a), (r - 0.12) * math.sin(a), h - 0.08), ((r - 0.02) * math.cos(a), (r - 0.02) * math.sin(a), 0), 0.015, leg_mat, 0.012), g)
    return g
def tumbler(root, name, x, y, z, full=0.6):
    put(lathe(name, [(0.028, 0.0), (0.03, 0.002), (0.036, 0.09), (0.037, 0.092), (0.034, 0.092), (0.029, 0.006)], GLASSA, (x, y, z), 24), root)
def water_bottle(root, name, x, y, z):
    put(lathe(name, [(0, 0), (0.03, 0), (0.031, 0.01), (0.031, 0.12), (0.027, 0.17), (0.013, 0.2), (0.013, 0.215), (0.016, 0.22), (0.016, 0.235), (0, 0.235)], BOTTLEM, (x, y, z), 24), root)
    put(lathe(name + "_cap", [(0, 0.215), (0.0165, 0.215), (0.0165, 0.24), (0, 0.24)], CAP_B, (x, y, z), 16), root)
def cup(root, name, x, y, z):
    put(lathe(name + "_cup", [(0, 0.0), (0.03, 0.0), (0.04, 0.05), (0.043, 0.055), (0.04, 0.056), (0.035, 0.05), (0.0, 0.01)], CERAM, (x, y, z + 0.012), 24), root)
    put(disc(name + "_saucer", (x, y, z), 0.065, 0.012, CERAM, bevel=0.004, seg=32), root)
    put(lathe(name + "_coffee", [(0, 0.04), (0.033, 0.04)], COFFEE, (x, y, z + 0.012), 20), root)
def leaf(root, name, base, L, W, yaw, pitch, droop, mat):
    """Groot bladeren-oppervlak: puntvormig, licht gevouwen langs de middennerf en hangend."""
    nu, nv = 9, 4; bm = bmesh.new(); vg = []
    for i in range(nu + 1):
        u = i / nu; wprof = math.sin(math.pi * (u ** 0.75)) ** 0.85 * W / 2; row = []
        for j in range(-nv, nv + 1):
            v = j / nv; row.append(bm.verts.new((v * wprof, u * L, -droop * u * u + abs(v) * wprof * 0.35)))
        vg.append(row)
    for i in range(nu):
        for j in range(2 * nv): bm.faces.new((vg[i][j], vg[i][j + 1], vg[i + 1][j + 1], vg[i + 1][j]))
    # lokaal: blad ligt langs +y; kantelen (pitch) en draaien (yaw)
    return bm_obj(bm, name, mat, base, (pitch, 0, yaw), smooth=True)
def plant(root, name, x, y, s=1.0, n=13):
    g = grp(root, name, x, y)
    put(lathe(name + "_pot", [(0.0, 0.0), (0.12 * s, 0.0), (0.16 * s, 0.05 * s), (0.18 * s, 0.30 * s), (0.20 * s, 0.34 * s), (0.20 * s, 0.355 * s), (0.17 * s, 0.355 * s), (0.17 * s, 0.335 * s), (0, 0.335 * s)], POT, (0, 0, 0), 36), g)
    put(disc(name + "_soil", (0, 0, 0.32 * s), 0.17 * s, 0.015, SOIL, bevel=0.003, seg=24), g)
    for i in range(n):
        a = i * 2.39996 + rnd.random() * 0.4; rr = (0.05 + 0.10 * rnd.random()) * s
        tip_h = (0.85 + 0.65 * rnd.random()) * s; lean = (0.10 + 0.30 * rnd.random()) * s
        p0 = (rr * 0.3 * math.cos(a), rr * 0.3 * math.sin(a), 0.33 * s)
        p1 = (rr * math.cos(a) * 1.4, rr * math.sin(a) * 1.4, 0.33 * s + tip_h * 0.6)
        p2 = ((rr + lean) * math.cos(a), (rr + lean) * math.sin(a), 0.33 * s + tip_h)
        put(rod(f"{name}_stemA{i}", p0, p1, 0.008 * s, STEM, 0.006 * s, 6), g); put(rod(f"{name}_stemB{i}", p1, p2, 0.006 * s, STEM, 0.005 * s, 6), g)
        put(leaf(g, f"{name}_leaf{i}", p2, (0.42 + 0.14 * rnd.random()) * s, (0.20 + 0.06 * rnd.random()) * s, a - math.pi / 2, 0.9 - 0.35 * rnd.random(), 0.16 * s, LEAF1 if i % 2 else LEAF2), g)
    return g
def rug(root, name, x, y, r, mat, uvs=None):
    return put(disc(name, (x, y, 0.008), r, 0.016, mat, bevel=0.006, seg=96, uvs=uvs), root)

CX, CY = 3.0, 1.95

# =============================== diffusiepaneel ===============================
DW, DD, DZ = 3.6, 2.4, 2.5
nx_, ny_ = 16, 12; verts, faces = [], []
for j in range(ny_ + 1):
    for i in range(nx_ + 1):
        u, v = i / nx_, j / ny_
        sag = -0.14 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.012 * math.sin(u * 21) * math.sin(v * 17)
        verts.append((CX - DW/2 + DW*u, CY - DD/2 + DD*v, DZ + sag))
for j in range(ny_):
    for i in range(nx_):
        k = j * (nx_ + 1) + i; faces.append((k, k + 1, k + nx_ + 2, k + nx_ + 1))
fm = principled("diffusion_fabric", (0.96, 0.96, 0.95, 1), 0.9, 0.0, 0.1)
fm.surface_render_method = 'BLENDED'; fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Alpha"].default_value = 0.8; fb.inputs["Emission Color"].default_value = (1, 0.98, 0.93, 1); fb.inputs["Emission Strength"].default_value = 0.35
dp = mesh_obj("DIFFUSION_panel", verts, faces, fm)
for pl in dp.data.polygons: pl.use_smooth = True
for sx in (-1, 1):
    for sy in (-1, 1): put(rod(f"DIFFUSION_cable{sx}{sy}", (CX + sx*DW/2, CY + sy*DD/2, DZ), (CX + sx*DW/2, CY + sy*DD/2, 2.95), 0.004, BLACKM, seg=6), dp)
for sy in (-1, 1): put(rod(f"DIFFUSION_rail{sy}", (CX - DW/2, CY + sy*DD/2, DZ + 0.012), (CX + DW/2, CY + sy*DD/2, DZ + 0.012), 0.012, BLACKM, seg=8), dp)

# =============================== 1. Seamless backdrop ===============================
r = new_set("backdrop")
Z0 = 0.022                                  # papier ligt boven de houtvloer: geen doorsteek meer
R_ = 0.75; prof = [(3.28, 2.62), (3.28, Z0 + R_)]
for t in range(0, 91, 6):
    a = -math.radians(t); prof.append((3.28 - R_ + R_ * math.cos(a), Z0 + R_ + R_ * math.sin(a)))
prof.append((0.75, Z0))                     # papier loopt ver door over de vloer
bw = 3.9; verts, faces = [], []
for (yy, zz) in prof: verts.append((CX - bw/2, yy, zz)); verts.append((CX + bw/2, yy, zz))
for i in range(len(prof) - 1): faces.append((2*i, 2*i + 1, 2*i + 3, 2*i + 2))
bd = mesh_obj("SET_backdrop_paper", verts, faces, BACKDROP)
for pl in bd.data.polygons: pl.use_smooth = True
put(bd, r)
put(rod("SET_backdrop_roll", (CX - bw/2 - 0.05, 3.28, 2.64), (CX + bw/2 + 0.05, 3.28, 2.64), 0.055, BACKDROP, seg=20), r)
put(rod("SET_backdrop_bar", (CX - bw/2 - 0.2, 3.28, 2.72), (CX + bw/2 + 0.2, 3.28, 2.72), 0.014, BLACKM, seg=10), r)
for sx in (-1, 1):
    sxp = CX + sx * (bw / 2 + 0.18)
    put(rod(f"SET_backdrop_stand{sx}", (sxp, 3.36, 0.0), (sxp, 3.36, 2.72), 0.016, BLACKM, 0.012, 10), r)
    for k in range(3):
        a = k * 2 * math.pi / 3 + math.pi / 2
        put(rod(f"SET_backdrop_foot{sx}{k}", (sxp, 3.36, 0.34), (sxp + 0.42 * math.cos(a), 3.36 + 0.42 * math.sin(a), 0.02), 0.009, BLACKM, seg=6), r)
    put(ball(f"SET_backdrop_knob{sx}", (sxp, 3.36, 2.72), 0.025, BLACKM), r)
bar_stool(r, "SET_backdrop_stool", CX, 2.2, -math.pi / 2)        # kijkt naar de camera

# =============================== 2. Blackout podcast, hoge tafel (in de lengte) ===============================
r = new_set("blackout")
BY = 1.28                                # tafel naar voren: aan beide uiteinden is plek om te zitten
TL, TW, TH = 2.6, 0.95, 1.04
tg = grp(r, "SET_blackout_table", CX, BY)
put(rbox("SET_blackout_table_top", (0, 0, TH - 0.025), (TW, TL, 0.05), WALN, r=0.012, seg=3, uvs=1.0), tg)
put(rbox("SET_blackout_table_edge", (0, 0, TH - 0.062), (TW - 0.06, TL - 0.06, 0.025), BLACKM, r=0.004, seg=1), tg)
for sy in (-1, 1):
    yy = sy * (TL / 2 - 0.2)
    for sx in (-1, 1): put(rbox(f"SET_blackout_leg{sx}{sy}", (sx * (TW / 2 - 0.08), yy, TH / 2 - 0.05), (0.05, 0.05, TH - 0.12), BLACKM, r=0.006), tg)
    put(rbox(f"SET_blackout_foot{sy}", (0, yy, 0.025), (TW - 0.1, 0.045, 0.045), BLACKM, r=0.006), tg)
    put(rbox(f"SET_blackout_cross{sy}", (0, yy, TH - 0.11), (TW - 0.1, 0.04, 0.04), BLACKM, r=0.006), tg)
put(rbox("SET_blackout_stretch", (0, 0, 0.22), (0.04, TL - 0.4, 0.04), BLACKM, r=0.006), tg)
bar_stool(r, "SET_blackout_stool_L", CX - 0.95, BY - 0.15, 0.0)
bar_stool(r, "SET_blackout_stool_R", CX + 0.95, BY - 0.15, math.pi)
bar_stool(r, "SET_blackout_stool_B", CX, BY + 1.55, -math.pi / 2)
for nm, bx, by, ex, ey, yaw in (("L", CX - 0.45, BY + 0.35, CX - 0.2, BY - 0.1, math.pi), ("R", CX + 0.45, BY + 0.35, CX + 0.2, BY - 0.1, 0.0), ("B", CX + 0.3, BY + 1.2, CX + 0.05, BY + 0.85, math.pi / 2)):
    boom_arm(r, "SET_blackout_boom" + nm, (bx, by, TH), (ex, ey, TH + 0.33), 1)
    broadcast_mic(r, "SET_blackout_mic" + nm, ex, ey, TH + 0.33, yaw)
for i, (gx, gy) in enumerate([(-0.15, -0.5), (0.2, -0.2), (-0.2, 0.4), (0.15, 0.7)]): tumbler(r, f"SET_blackout_glass{i}", CX + gx, BY + gy, TH)
water_bottle(r, "SET_blackout_bottle1", CX + 0.05, BY - 0.4, TH); water_bottle(r, "SET_blackout_bottle2", CX - 0.1, BY + 0.2, TH)
put(rbox("SET_blackout_notes", (CX + 0.02, BY - 0.05, TH + 0.003), (0.21, 0.30, 0.004), PAPER_W, r=0.001, seg=1, rot=(0, 0, 0.15)), r)

# =============================== 3. Podcast 02: lattenwand + ronde tafel ===============================
r = new_set("podcast02")
WX, WY = CX, 3.12
put(rbox("SET_p02_wall_back", (WX, WY + 0.05, 1.27), (2.8, 0.06, 2.54), BLACK, r=0.004, seg=1), r)
nsl = 40
for i in range(nsl):
    put(rbox(f"SET_p02_slat{i}", (WX - 1.3 + i * (2.6 / (nsl - 1)), WY - 0.01, 1.27), (0.042, 0.034, 2.5), OAKV, r=0.004, seg=1, uvs=1.2, shift=(rnd.random(), rnd.random())), r)
put(rbox("SET_p02_ledstrip", (WX, WY - 0.035, 0.07), (2.6, 0.02, 0.022), WARM, r=0.004, seg=1), r)
put(rbox("SET_p02_tv_frame", (WX, WY - 0.055, 1.55), (1.18, 0.05, 0.69), BLACKM, r=0.008, seg=2), r)
put(rbox("SET_p02_tv_screen", (WX, WY - 0.083, 1.55), (1.10, 0.004, 0.61), SCREENM, r=0.0, uvs=None), r)
put(rbox("SET_p02_tv_mount", (WX, WY - 0.02, 1.55), (0.3, 0.03, 0.15), BLACKM, r=0.004, seg=1), r)
rug(r, "SET_p02_rug", CX, CY, 1.5, FELT, uvs=1.8)
round_table(r, "SET_p02_table", CX, CY, 0.58, 0.75, WALN, BLACKM, legs="metal")
dining_chair(r, "SET_p02_chair_L", CX - 0.82, CY, 0.0); dining_chair(r, "SET_p02_chair_R", CX + 0.82, CY, math.pi)
for nm, sx in (("L", -1), ("R", 1)):
    boom_arm(r, "SET_p02_boom" + nm, (CX + sx * 0.38, CY + 0.40, 0.75), (CX + sx * 0.14, CY + 0.05, 1.06))
    broadcast_mic(r, "SET_p02_mic" + nm, CX + sx * 0.14, CY + 0.05, 1.06, math.pi if sx < 0 else 0.0)
cup(r, "SET_p02_cup", CX - 0.2, CY - 0.18, 0.75); tumbler(r, "SET_p02_glassL", CX - 0.05, CY - 0.22, 0.75); tumbler(r, "SET_p02_glassR", CX + 0.2, CY - 0.1, 0.75)
water_bottle(r, "SET_p02_bottle", CX + 0.08, CY - 0.15, 0.75)
plant(r, "SET_p02_plantL", 1.05, 2.7, 0.62, 10); plant(r, "SET_p02_plantR", 4.95, 2.6, 0.72, 11)

# =============================== 4. Academy: whiteboard ===============================
r = new_set("academy")
wb = grp(r, "SET_academy_board", 3.45, 3.05)
put(rbox("SET_academy_board_face", (0, 0, 1.30), (1.56, 0.024, 1.04), WBTEX, r=0.004, seg=1), wb)
for nm, loc_, sz in (("t", (0, 0, 1.83), (1.62, 0.04, 0.035)), ("b", (0, 0, 0.77), (1.62, 0.04, 0.035)), ("l", (-0.795, 0, 1.30), (0.035, 0.04, 1.10)), ("r", (0.795, 0, 1.30), (0.035, 0.04, 1.10))):
    put(rbox("SET_academy_board_frame_" + nm, loc_, sz, ALU, r=0.006, seg=2), wb)
put(rbox("SET_academy_board_tray", (0, -0.04, 0.745), (1.2, 0.07, 0.025), ALU, r=0.008, seg=2), wb)
for i, c in enumerate(((0.1, 0.2, 0.7), (0.05, 0.05, 0.05), (0.75, 0.12, 0.1))):
    put(rod(f"SET_academy_marker{i}", (-0.3 + i * 0.1, -0.05, 0.775), (-0.18 + i * 0.1, -0.03, 0.775), 0.009, M(f"marker{i}", c, 0.4), seg=10), wb)
for sx in (-1, 1):
    put(rod(f"SET_academy_post{sx}", (sx * 0.83, 0, 0.08), (sx * 0.83, 0, 1.95), 0.02, ALU, seg=14), wb)
    put(rbox(f"SET_academy_base{sx}", (sx * 0.83, 0, 0.055), (0.07, 0.62, 0.05), BLACKM, r=0.01), wb)
    put(ball(f"SET_academy_knob{sx}", (sx * 0.83, -0.03, 1.30), 0.03, BLACKM), wb)
    for sy in (-1, 1):
        put(rod(f"SET_academy_cast_h{sx}{sy}", (sx * 0.83, sy * 0.27, 0.05), (sx * 0.83, sy * 0.27, 0.03), 0.015, BLACKM), wb)
        put(rod(f"SET_academy_wheel{sx}{sy}", (sx * 0.83 - 0.012, sy * 0.27, 0.03), (sx * 0.83 + 0.012, sy * 0.27, 0.03), 0.03, BLACK, seg=14), wb)
dk = grp(r, "SET_academy_desk", 1.85, 2.2, 0, 0.35)
put(rbox("SET_academy_desk_top", (0, 0, 1.0), (0.9, 0.52, 0.032), BLACK, r=0.012, seg=3), dk)
put(rbox("SET_academy_desk_under", (0, 0, 0.965), (0.5, 0.2, 0.04), BLACKM, r=0.006), dk)
put(rod("SET_academy_desk_pole", (0, 0, 0.07), (0, 0, 0.96), 0.032, BLACKM, 0.028), dk)
for sy in (-1, 1):
    put(rbox(f"SET_academy_desk_foot{sy}", (0, sy * 0.25, 0.04), (0.06, 0.42, 0.045), BLACKM, r=0.008), dk)
    put(rod(f"SET_academy_desk_wheel{sy}", (0, sy * 0.4, 0.035), (0, sy * 0.4, 0.015), 0.03, BLACK, seg=12), dk)
LAP = M("laptop_alu", (0.08, 0.08, 0.09), 0.35, 0.8)
put(rbox("SET_academy_laptop_base", (-0.12, 0, 1.024), (0.31, 0.22, 0.014), LAP, r=0.005, seg=2), dk)
put(rbox("SET_academy_laptop_screen", (-0.245, 0, 1.13), (0.008, 0.31, 0.20), LAP, r=0.003, seg=1, rot=(0, 0.18, 0)), dk)
tumbler(dk, "SET_academy_glass", 0.25, -0.1, 1.016)

# =============================== 5. Keynote: kleurwand (uplights wassen gordijn of muur) ===============================
r = new_set("keynote")
for i in range(6):
    ux = 1.2 + i * 0.72
    put(rbox(f"SET_keynote_uplight_body{i}", (ux, 3.12, 0.06), (0.15, 0.15, 0.11), BLACKM, r=0.012, seg=2), r)
    put(disc(f"SET_keynote_uplight_lens{i}", (ux, 3.12, 0.115), 0.052, 0.008, KGLOW, bevel=0.002, seg=24), r)
    for sx in (-1, 1): put(rbox(f"SET_keynote_uplight_yoke{i}{sx}", (ux + sx * 0.082, 3.12, 0.07), (0.01, 0.14, 0.1), BLACKM, r=0.002, seg=1), r)
lg = grp(r, "SET_keynote_lectern", 1.15, 1.55, 0, 0.5)
put(rbox("SET_keynote_lectern_top", (0, 0, 1.1), (0.52, 0.40, 0.03), BLACK, r=0.012, seg=3), lg)
put(rbox("SET_keynote_lectern_lip", (0, -0.2, 1.12), (0.52, 0.015, 0.02), BLACKM, r=0.003, seg=1), lg)
put(rbox("SET_keynote_lectern_shelf", (0, 0, 0.82), (0.42, 0.32, 0.018), BLACK, r=0.006, seg=2), lg)
put(rod("SET_keynote_lectern_pole", (0, 0, 0.08), (0, 0, 1.085), 0.028, BLACKM, 0.024), lg)
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4
    put(rod(f"SET_keynote_lectern_foot{k}", (0, 0, 0.06), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.045), 0.02, BLACKM, 0.016), lg)
    put(rod(f"SET_keynote_lectern_wheel{k}", (0.3 * math.cos(a), 0.3 * math.sin(a), 0.045), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.0), 0.022, BLACK, 0.018), lg)
tumbler(lg, "SET_keynote_glass", 0.12, 0.0, 1.115); water_bottle(lg, "SET_keynote_bottle", -0.12, 0.02, 1.115)
put(rbox("SET_keynote_tape_a", (CX, 1.55, 0.011), (0.7, 0.025, 0.004), TAPE, r=0.001, seg=1), r); put(rbox("SET_keynote_tape_b", (CX, 1.70, 0.011), (0.025, 0.30, 0.004), TAPE, r=0.001, seg=1), r)

# =============================== 6. Podcast 03: linnen gordijnen alleen in de lengte ===============================
r = new_set("podcast03")
def linen(name, a, b):
    o = curtain(name, a, b, 0.0, 2.55, LINENM, 0.075, 0.26); planar_uv(o.data, 1.6); return put(o, r)
linen("SET_p03_linen_L", (0.60, 3.30), (0.60, 0.90)); linen("SET_p03_linen_R", (5.40, 3.30), (5.40, 0.90))
for nm, x_ in (("L", 0.60), ("R", 5.40)):
    put(rod("SET_p03_rail" + nm, (x_, 3.30, 2.62), (x_, 0.90, 2.62), 0.013, BLACKM, seg=10), r)
    for yy in (3.30, 0.90): put(ball(f"SET_p03_finial{nm}{yy}", (x_, yy, 2.62), 0.026, BLACKM), r)
    for k in range(18):
        put(rod(f"SET_p03_ring{nm}{k}", (x_, 3.2 - k * 0.13, 2.65), (x_, 3.2 - k * 0.13, 2.54), 0.004, BLACKM, seg=5), r)
PY = 1.45
rug(r, "SET_p03_rug", CX, PY, 1.32, JUTE)
round_table(r, "SET_p03_table", CX, PY, 0.62, 0.74, OAKL, OAKL, legs="wood")
office_chair(r, "SET_p03_chair_L", CX - 0.80, PY, 0.0); office_chair(r, "SET_p03_chair_R", CX + 0.80, PY, math.pi)
for nm, sx in (("L", -1), ("R", 1)):
    boom_arm(r, "SET_p03_boom" + nm, (CX + sx * 0.38, PY + 0.48, 0.74), (CX + sx * 0.18, PY + 0.06, 1.04))
    broadcast_mic(r, "SET_p03_mic" + nm, CX + sx * 0.18, PY + 0.06, 1.04, math.pi if sx < 0 else 0.0)
cup(r, "SET_p03_cup", CX - 0.15, PY - 0.25, 0.74); tumbler(r, "SET_p03_glass", CX + 0.05, PY - 0.22, 0.74); water_bottle(r, "SET_p03_bottle", CX + 0.2, PY - 0.05, 0.74)
put(rbox("SET_p03_notes", (CX - 0.02, PY - 0.02, 0.743), (0.24, 0.17, 0.004), PAPER_W, r=0.001, seg=1, rot=(0, 0, 0.2)), r)
plant(r, "SET_p03_plantL", 1.5, 2.95, 0.66, 10); plant(r, "SET_p03_plantR", 4.85, 2.8, 0.55, 9)
LX, LY = 4.45, 3.0                                              # staande lamp
fl = grp(r, "SET_p03_floorlamp", LX, LY)
put(disc("SET_p03_floorlamp_base", (0, 0, 0), 0.16, 0.025, BLACKM, bevel=0.008, seg=40), fl)
put(rod("SET_p03_floorlamp_pole", (0, 0, 0.02), (0, 0, 1.55), 0.011, BLACKM, 0.009, 10), fl)
put(ball("SET_p03_floorlamp_joint", (0, 0, 1.2), 0.02, BLACKM), fl)
put(lathe("SET_p03_floorlamp_shade", [(0.17, 1.42), (0.20, 1.42), (0.235, 1.78), (0.205, 1.78), (0.17, 1.42)], emissive("lamp_shade", (1, 0.84, 0.58, 1), 1.6), (0, 0, 0), 36, closed=False), fl)
put(lathe("SET_p03_floorlamp_cap", [(0.0, 1.78), (0.205, 1.78), (0.235, 1.78)], BLACKM, (0, 0, 0), 36), fl)
