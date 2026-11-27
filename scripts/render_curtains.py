import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]; outdir = a[0]; samples = int(a[1])
os.makedirs(outdir, exist_ok=True); scn = bpy.context.scene; scn.cycles.samples = samples
for cam in ("08_studio_zelf", "09_lampenplan"):
    scn.camera = bpy.data.objects["CAM_" + cam]
    for fr, tag in ((1, "dicht"), (60, "open")):
        scn.frame_set(fr); scn.render.filepath = os.path.join(outdir, f"{cam}_gordijn_{tag}.png")
        bpy.ops.render.render(write_still=True); print("RENDERED", cam, tag)
