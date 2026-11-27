# VNKR Studio 3D

3D model of the VNKR studio (Blender 5.3): white box with ceiling rig and lighting plan, curtains that slide open and closed, a black carpet, a diffusion panel and six example set-ups. The web viewer lets you click numbered lights and see the real product, description and link.

**Live viewer:** https://brankosn.github.io/vnkr-studio-3d/

- `docs/index.html`: the viewer (self-contained, three.js from a CDN). This is what GitHub Pages serves. Works on desktop and on phones (3D on top, panel below, "Full 3D" button). The viewer starts with neutral lighting and all lights on; the button "Change lighting" reveals per-light on/off, a brightness slider, group/all switches and an RGB picker for the T4c tubes and the P300c, and lets the lamps light or darken the room.
- `guides/`: how it was built, lessons and problems, recipe for another space, and how to embed it on a website. Start with `guides/HOW-IT-WAS-BUILT.md`.
- `blend/`: Blender files (`studio_v1.blend` whole studio, `studio_v2.blend` box + lights, `studio_v2_web_gordijnen.blend` web version with sets and animated curtains).
- `web/studio.glb`, `web/hotspots.json`: the model and the light data used by the viewer.
- `scripts/`: everything to rebuild the model, textures and viewer.
- `renders/`: renders from the photo viewpoints; `reference/`: source photos and lighting plan.
- Product photos in the viewer are linked from the manufacturers' sites. The set examples show photos of the real set-ups from https://www.vnkr.space/portfolio (`web/sets/`); build with `NOPHOTOS=1` to leave them out.

---

## Working notes (Dutch)
# Studio 3D (Blender 5.3)

Gebouwd via de opdrachtregel (geen connector verbonden: Higgsfield-bridge `blr:false`, Blender-MCP kreeg geen verbinding op poort 9876).

## Bestanden
- `blend/studio_v1.blend` — hele studio (box, gang met koffiehoek + YT-set, productiehoek, beton, rig, lampen)
- `blend/studio_v2.blend` — alleen witte box + plafond + rig + lampen volgens lampenplan
- `renders/v1/`, `renders/v2/` — renders vanuit de foto-standpunten (camera's `CAM_01…10`, v2 ook `CAM_11`, `CAM_12` bovenaanzicht)
- `renders/v1_vergelijking/` — foto links, render rechts
- `reference/` — jouw bronfoto's
- `scripts/build_studio.py -- <1|2> <uit.blend>`, `render_cams.py`, `compare.py` — alles opnieuw bouwen/renderen

## Aannames (aanpassen bovenaan `build_studio.py`)
- Plafond 3,4 m, witte wanden 2,7 m. Box 6 m breed; rechterwand 3 m, linkerwand 2,5 m (gezien vanaf voren).
- Gang links van de box (2,8 m breed), baksteenmuur rechts, zwart paneelwand links, ingang met dubbele deur aan het voorste uiteinde.
- Lampposities uit het lampenplan geschaald naar 6 m breed; maten van lampen geschat.
- Productiehoek rechts van de box. Stock rechts op het plan is weggelaten.
- Verlichting is benaderd (vullichten erbij), niet fotometrisch.

## Nog niet gelijk aan de foto's
- Veel rommel/rekspullen, kabels en rigdetail (klemmen, statieven) ontbreken; lampen zijn geblokte softboxen.
- Betonvloer mist vlekken/scheuren; houtvloer mist het exacte plankpatroon.
- Brandblusser, deur en gordijnplooien zijn globaal; open deur uit foto 5 is niet nagebouwd.
- Standpunten zijn geschat; verhoudingen komen dicht in de buurt maar niet exact.

## Webvariant (v2 zonder dak, met gordijnen en genummerde lampen)
- Bouwen: `Blender -b --python scripts/build_studio.py -- 2 blend/studio_v2_web_gordijnen.blend web curtains` (schrijft ook `web/studio.glb` en `web/hotspots.json`), daarna `python3 scripts/make_viewer.py` voor `web/index.html`.
- `web/index.html`: losstaande kijker (three.js via CDN, model ingebed) met genummerde markers, zijpaneel en knop voor gordijnen open/dicht.
- `web/hotspots.json`: per lamp nummer, naam, beschrijving (Engels), foto-URL, link en positie. De teksten staan in de `INFO`-tabel in `build_studio.py`; na aanpassen opnieuw bouwen.
- Foto's: officiële productfoto's staan als link (niet gedownload) van amarancreators.com / aputure.com; de F24x heeft geen bekende productpagina en gebruikt de tekening uit het lampenplan.
- Lampafbeeldingen in `web/lamps/` komen uit het lampenplan (illustraties); vervang door echte productfoto's met dezelfde bestandsnaam.
- Texturen in `textures/` (planken, grid) zijn gegenereerd met `scripts/make_textures.py`.

## Set-voorbeelden en diffusiepaneel (webkijker)
- `scripts/sets_web.py` bouwt het diffusiepaneel (`DIFFUSION_panel`) en 6 sets (`SET_backdrop`, `SET_blackout`, `SET_podcast02`, `SET_academy`, `SET_keynote`, `SET_podcast03`); wordt vanuit `build_studio.py` uitgevoerd bij de webvariant.
- Namen, beschrijvingen, standaardstanden (gordijnen/tapijt/diffusie) en kleurkeuzes staan in `SETDEF` bovenaan `scripts/make_viewer.py`. Kleurbare materialen: `SETMAT_backdrop`, `SETMAT_keynote_curtain`, `SETMAT_keynote_glow`.
- Referentiefoto's (verkleind uit `Desktop/Podcast sets`) staan in `web/sets/<set>/`.
- Podcast 03: linnen gordijnen op 0,5 m voor de zwarte (x = 0,60 / 5,40 en y = 2,92 tegenover de zwarte op x = 0,10 / 5,90 en y = 3,42).

## Set-modellen (detailversie)
- `scripts/sets_web.py` is herschreven met afgeronde randen (bevel), stoelen (eetkamer, bureau, barkruk), planten met bladeren, microfoons met giek, tafels met houtnerf en glaswerk. Texturen: `scripts/make_textures_sets.py` (houtnerf, linnen, jute-vlecht, vilt, whiteboard met tekst).
- Gordijnen zijn gesplitst in zijkant en achterkant (`CURTAIN_left`, `CURTAIN_left_back`, ...) zodat Podcast 03 alleen de zijkanten sluit.
- Keynote: geen eigen gordijn meer; de uplights kleuren het zwarte gordijn (dicht) of de witte muur (open) via gradient-vlakken in de kijker.
- Tegelbare texturen staan op 512 px (originelen in `textures/_orig/`).
