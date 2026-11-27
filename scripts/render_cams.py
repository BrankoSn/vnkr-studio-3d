"""Blender -b <blend> --python render_cams.py -- <uitvoermap> [samples] [prefix-filter ...]"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
outdir = a[0]; samples = int(a[1]) if len(a) > 1 else 48; flt = a[2:]
os.makedirs(outdir, exist_ok=True)
scn = bpy.context.scene
scn.cycles.samples = samples
if os.environ.get('BG'):
    scn.render.film_transparent = False
    bg = scn.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.55, 0.58, 0.64, 1); bg.inputs['Strength'].default_value = 1.0
# CPU-render (stabiel in -b); denoiser aan
for o in sorted([o for o in bpy.data.objects if o.type == 'CAMERA'], key=lambda o: o.name):
    n = o.name[4:]
    if flt and not any(n.startswith(f) for f in flt): continue
    scn.camera = o
    top = n.startswith('12')
    for h in bpy.data.objects:
        if h.name.startswith(('CEILING','BEAM_','ACOUSTIC')): h.hide_render = top
    scn.render.filepath = os.path.join(outdir, n + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", n)
