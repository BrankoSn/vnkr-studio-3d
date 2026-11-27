# Lessons and problems (what went wrong, how it was fixed)

Read this before changing anything. Roughly chronological.

## Tooling and connection
- **Blender was not connected.** The Higgsfield bridge reported `blr:false` and the Blender MCP could not reach `localhost:9876` (add-on server not started; one day the Higgsfield login did not work at all). Fix: build with the command line, `Blender -b --python script.py -- args`. Always call `get_host_status` first, then fall back. Output from `-b` runs is only what you save or render, so render and look at images to verify.
- **`sed -i` inside an `&&` chain failed silently** ("unterminated substitute pattern") and the Blender rebuild after it never ran; a lamp stayed non-colourable until I noticed the list. Use Python string replace with an `assert` that the old text exists.
- **The preview browser cannot open `file://`**, and `preview_start` used the wrong project's launch config (it tried to start another project's server). Fix: start `python3 -m http.server 8765` from `web/` with Bash and navigate to `http://localhost:8765/index.html`; kill it afterwards (`pkill -f "http.server 8765"`).
- **Fetching manufacturer pages:** aputure.com product pages returned 404/429 and B&H returned 403 to scripted fetches. `amarancreators.com/pages/...` worked and exposes the product images on `cdn.shopify.com`. Use WebSearch for names and specs, fetch the Amaran pages for images, verify the image URL returns 200 and `image/png`.

## Blender / modelling
- **Exposure:** first renders were blown out because the fill lights were far too strong. Lamp powers were lowered by ~4x and the fill area light became a gentle helper. Use Cycles with 24 to 64 samples for checks.
- **Wrong coordinates of props** (a desk chair standing inside the white box, camera inside a column) were found only by rendering from the photo viewpoints and comparing side by side. Always render + compare.
- **Dark materials looked grey** because of specular. Lower `Specular IOR Level` and use dark base colours; the ceiling needs near-black.
- **Per-lamp materials:** the emissive material was shared by all lamps, so a viewer could not switch one lamp. Fix: `emissive_unique()` creates a material per lamp, renamed `LAMPEM_<nn>` after numbering. Do not share emissive materials between things that must switch separately.
- **Wrong model name check:** the lamp model key in the script is `"Amaran P300c"`, while the product page is the Aputure Nova P300c. A condition on the wrong string made the P300c non-colourable.
- **Floor and paper:** the seamless backdrop paper ran through the wood floor (z-fighting/poke-through). Fix: paper starts at z=0.022 above the floor and continues over the floor.
- **Curtain pleats poking through walls:** side curtains too close to a white wall show white slivers. Keep a 10 cm offset from the wall.
- **Plants were far too large** at first (scale 1.15 to 1.35). Realistic values: 0.55 to 0.72. Check scale against the people/chairs.
- **Blackout table orientation and seating:** the high table must run lengthwise and be pushed far enough forward (`BY=1.28`) so people can sit at both ends.
- **Round table/rug too close to the back wall** in Podcast 03: moved forward (`PY=1.45`).
- **Wood texture looked fake** when the grain was too wavy and high-contrast. Subtle grain, small colour variation, thin seams.

## Curtains animation (most time lost here)
- First version morphed each curtain in a straight line from closed to open. In between, the curtain cut through the corners and columns. It looked wrong.
- Second attempt (one shape key) still interpolated linearly in space.
- **Fix:** six intermediate shape keys along the rail path (`slide1`..`slide6`), triangular weights over time, linear keyframe interpolation. Each stage places every ring of the curtain at `t * (1 - s*(1-open_k))` along the rail, with the pleat amplitude growing as it bunches. glTF exports shape-key animation and three.js plays it.
- Curtains are split into **side** and **back** pieces so Podcast 03 can keep only the long sides closed (the viewer hides the `_back` pieces and rails).
- In the viewer the animation is played with `AnimationMixer` and clamped; reverse playback uses `timeScale=-1` and resets `time` at the ends.

## glTF / three.js specifics
- **three.js r128 ignores `KHR_materials_emissive_strength`.** Blender's emission strength is therefore lost. The viewer sets `emissive` colour and `emissiveIntensity` itself, using materials named `LAMPEM_<nn>`.
- **Alpha materials** (glass, diffusion fabric) need `surface_render_method = 'BLENDED'` in Blender 5.x; in the viewer also set `transparent=true`, `depthWrite=false`, `side=DoubleSide` for the diffusion fabric.
- **File size:** the first GLB was 13.9 MB because textures were 1024 PNG. Export textures as JPEG (`export_image_format='JPEG'`, quality 78), downscale tileable textures to 512. Result 5.8 MB. The final single-file viewer is ~10 MB (base64 inflates by a third).
- **Lights do not export** (`export_lights=False`). The viewer creates its own `SpotLight`s from `lightpos` and `lightdir` in `hotspots.json`. Tubes get a straight-down direction. On phones (<800 px) the real lights are skipped for speed; the glow and on/off still work.
- **Shadow-less lights:** keynote uplights did not visibly colour the curtains, so the viewer adds gradient planes (canvas texture) behind them; they move depending on whether the curtains are open.
- Axis conversion Blender → glTF: (x, y, z) → (x, z, -y). Applied manually for hotspots.

## Viewer / UX decisions
- **Lamp switching must not change the room lighting by default.** First version dimmed the whole studio when lamps were off and made it too bright when on. Now there is one button: `Change lighting` / `Default lighting` (`setCustom()` and the `LIGHTING` flag in `make_viewer.py`). Default = neutral lighting, all lamps on, no switches visible. Custom mode shows per-lamp switch, brightness slider (0 to 150 %), RGB for tubes/P300c, group switches and an all-on/off button, and lets the lamps light or darken the room (environment intensity follows the average brightness, spotlights active). Going back to default resets every lamp (on, 100 %, original colour).
- Camera stays still when selecting a different lamp (a fly-to was removed on request).
- Light list groups are collapsed by default and open when a lamp in the group is selected; headers have a group switch.
- "Set examples" as sidebar tabs was kept after the user tried a stacked sidebar layout and preferred the tabs.
- Mobile: single column below 800 px, 100dvh, smaller pins and pixel ratio 1.5, "Full 3D" toggle, loading message.
- Keynote: the user wanted the uplights to wash the curtain/wall, not a separate purple curtain. The set no longer contains its own curtain; colour is a picker.

## Publishing and legal
- GitHub Pages 404s for the first minutes after enabling; later deploys take ~1 min. Browsers cache the page: test with `?v=2`, or poll `curl` for a string that only exists in the new version.
- First public version excluded the screenshots (they were other studios' images). Later replaced with the studio's own portfolio photos from vnkr.space, downloaded from the Framer CDN through the project pages (the portfolio overview only shows one photo per project).
- Old screenshots were already in git history; history was squashed (orphan commit + `git push --force`). Deleted objects may stay reachable by exact SHA on GitHub for a while.
- Commits use the GitHub noreply address; no personal email in files.

## Content gaps to confirm
- **F24x:** not in Amaran's catalogue. Closest: F22x (2'x2') and F21x (2'x1'). Ask which model it is.
- **60x:** photo shows the current COB 60x S; the real lamp may be the older COB 60x.
- **P300c:** Aputure Nova P300c, discontinued, replaced by Nova 1x1.
- Ceiling height 3.4 m and carpet size are assumptions.
