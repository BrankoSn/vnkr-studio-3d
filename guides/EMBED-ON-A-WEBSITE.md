# Putting the VNKR Studio viewer on a website (for Peter / a web developer)

The viewer is a single HTML file (`docs/index.html`, about 10 MB) with the 3D model, data and set photos inside. It needs the internet only to load three.js from a CDN and the lamp product photos.

## Option 1: iframe (easiest, 2 minutes)
Paste this where the viewer should appear:

```html
<iframe src="https://brankosn.github.io/vnkr-studio-3d/"
        title="VNKR Studio 3D"
        style="width:100%;height:80vh;min-height:560px;border:0;border-radius:12px"
        loading="lazy" allowfullscreen></iframe>
```
- The page adapts to the iframe size (desktop: 3D left, panel right; narrow: 3D on top, panel below).
- Give it enough height on phones (about 90vh); under 800 px width it switches to the stacked layout.
- Everything stays up to date when the repo changes (GitHub Pages).

## Option 2: host the file yourself
1. Download `docs/index.html` from https://github.com/BrankoSn/vnkr-studio-3d (or use the zip you were given).
2. Upload it to your own hosting at e.g. `/studio-3d/index.html` and link or iframe it.
3. Serve it with gzip/brotli compression (10 MB drops to about 6 MB).
4. To work fully offline/self-hosted, download `three.min.js` (r128), `GLTFLoader.js`, `OrbitControls.js`, `RoomEnvironment.js` from the jsDelivr URLs in the file and change the four `<script src>` lines. Lamp photos can also be downloaded and the `photo` URLs in `web/hotspots.json` changed (rebuild with the scripts, see below).

## Option 3: use the 3D model in your own viewer
`web/studio.glb` is a normal glTF file (5.8 MB, textures as JPEG, shape-key animation for the curtains, emissive materials named `LAMPEM_<nn>` per light). `web/hotspots.json` has the data for the 17 lights (position, name, description, link, colourable, light position/direction). Positions are already in glTF axes (Y up). You can load this in three.js, Babylon, model-viewer, etc.

## Things to know before going live
- **Photos:** the example-set photos are the studio's own portfolio photos from vnkr.space and are embedded in the page. The lamp photos are hot-linked from amarancreators.com and aputure.com (manufacturer sites); for production, download them and host them yourself.
- **Wording:** descriptions are in English and come from the manufacturer pages. Edit the `INFO` table in `scripts/build_studio.py` and the `SETDEF` list in `scripts/make_viewer.py`, then rebuild.
- **Open points:** the lamp called "F24x" is not in Amaran's catalogue (check the real model); the ceiling height and carpet size are estimates.
- **Performance:** fine on desktops and recent phones. On phones the real light beams are switched off; the glow and on/off still work. If the 10 MB single file is too heavy, load `studio.glb` separately instead of embedding it.
- **Branding:** colours and fonts are CSS variables at the top of the `<style>` in `scripts/make_viewer.py` (`--blue`, `--orange`, ...). The font is Inter with system fallbacks.

## Rebuilding after a change (needs Blender 5.3 and Python 3)
```bash
git clone https://github.com/BrankoSn/vnkr-studio-3d && cd vnkr-studio-3d
/Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/build_studio.py -- 2 blend/studio_v2_web_gordijnen.blend web curtains
PUBLIC=1 python3 scripts/make_viewer.py        # writes docs/index.html
```
(Needs `pip install pillow numpy` only for the texture scripts.) Then commit and push; GitHub Pages republishes `docs/`.
