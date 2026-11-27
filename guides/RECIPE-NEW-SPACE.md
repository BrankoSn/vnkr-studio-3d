# Recipe: make a viewer like this for another space

Use this when someone wants "the same thing" for another studio, client space or set. Read `LESSONS-AND-PROBLEMS.md` first; it saves hours.

## 0. Inputs to collect
- Photos of the space from the main viewpoints, a floor plan (even without scale), a lighting plan if any, real dimensions (ask for ceiling height).
- List of fixtures/products to explain: exact model names (check they exist online), photo, 1-2 sentence description, link.
- Example set-ups or variants to show, with photos (own photos only, no third-party images).
- Decide where it ends up (GitHub Pages / own site).

## 1. Check tooling
`get_host_status` (Blender must show `blr:true`) otherwise use `Blender -b --python`. Make a project folder `Projecten/<name>/` with `CLAUDE.md`, `reference/`, `scripts/`, `blend/`, `web/`, `docs/`, `textures/`, `renders/`, `guides/`. Copy the scripts from `studio-3d` as a starting point.

## 2. Blockout, then check against the photos
1. Fix the coordinate system (Z up, metres; document the front direction).
2. Build the shell: floor, walls, columns, ceiling (in a script, constants at the top).
3. Render cameras at the photo viewpoints (`render_cams.py`) and build a side-by-side sheet (`compare.py`). **Look at every image.** Correct exposure and misplaced objects before adding detail.
4. Add furniture and fixtures from simple primitives; bevel edges (`rbox`), use real shapes (lathe for stools/cups, bent boxes for chair backs).

## 3. Materials and textures
- Generate tileable textures in Python (numpy/PIL): wood grain, fabric, carpet, plaster, whiteboard text, with normal maps. Keep them 512 px for the web.
- Give every object that must be recoloured or switched in the viewer its own, clearly named material (`SETMAT_*`, `LAMPEM_<nn>`).

## 4. Interactive elements
- Hotspots: write a JSON with position (converted to Y-up), name, description, photo URL, link, colourable flag. Number the fixtures in a stable order.
- Animations (curtains/doors): shape keys with intermediate stages along the real path; linear interpolation.
- Variants (sets): one empty parent per variant, children are the props; the viewer shows one at a time.

## 5. Viewer
Start from `scripts/make_viewer.py`: it already has tabs, dropdown, collapsible grouped list, per-item switches, RGB picker, mobile layout, lightbox. Change `SETDEF`, `INFO`, colours and text. Keep the data in the scripts, never hand-edit the generated HTML.

## 6. Verify in a browser (do not skip)
- Serve `web/` with `python3 -m http.server`, open it, check the console, select several items, toggle everything, test the animation at 0 / 0.4 / 0.7 / 1.0, resize to 375x812 and test the phone layout. Take screenshots, reset the viewport size afterwards.

## 7. Publish
- Public repo with GitHub Pages from `/docs` (`.nojekyll`). Never commit third-party images, personal data, emails or secrets. Commits via the GitHub noreply address.
- Write a `README.md` (live link, structure) and keep `guides/` up to date.
- Ask the owner before anything goes public.

## Time-savers
- Make a contact sheet of all candidate photos before choosing (one image, numbered tiles).
- Poll the live URL with `curl | grep` for a string unique to the new version.
- Ask early about names that cannot be found online (the "F24x" example).
