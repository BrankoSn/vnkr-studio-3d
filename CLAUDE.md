# studio-3d (VNKR Studio 3D + webkijker)

**Doel:** 3D-model van Branko's studio (Blender 5.3) + een deelbare webkijker met genummerde lampen, gordijnen, tapijt, diffusiepaneel, zes set-voorbeelden en lampbediening (knop "Change lighting": aan/uit, helderheid, RGB per lamp; standaard neutraal licht en alles aan).
**Status (27/11/2026): klaar en live.** Link: https://brankosn.github.io/vnkr-studio-3d/ · repo: https://github.com/BrankoSn/vnkr-studio-3d (openbaar, 1 commit, geschiedenis bewust gewist).

## Lees eerst (in `guides/`)
- `guides/HOW-IT-WAS-BUILT.md`: pijplijn, bestanden, hoe alles in elkaar zit.
- `guides/LESSONS-AND-PROBLEMS.md`: **wat er misging en hoe het is opgelost.** Lees dit vóór je iets aanpast.
- `guides/RECIPE-NEW-SPACE.md`: stappenplan om dit voor een andere ruimte/klant te maken.
- `guides/EMBED-ON-A-WEBSITE.md`: voor Peter/een webdeveloper: op een website zetten.

## Afspraken
- **Nooit met de hand `index.html` of de GLB bewerken.** Alles komt uit scripts: `build_studio.py` (Blender, -b) en `make_viewer.py`. Pas het script aan en bouw opnieuw.
- Blender-connectors waren niet verbonden; werk via `Blender -b --python` (`/Applications/Blender.app/Contents/MacOS/Blender`). Check eerst `get_host_status` (`blr`), val daarna terug op de opdrachtregel.
- Bewerk scripts met Python-replace of Edit, **niet** met `sed -i` in een `&&`-keten (een mislukte sed liet de rebuild stilletjes weg).
- Publiek bouwen: `PUBLIC=1 python3 scripts/make_viewer.py` → `docs/index.html` (GitHub Pages). Lokaal: zonder `PUBLIC` → `web/index.html`.
- Set-foto's komen van de eigen site vnkr.space/portfolio (niet van andere studio's). Productfoto's van de lampen worden live van fabrikantensites geladen.
- Repo is openbaar: geen e-mailadressen of privégegevens in bestanden/commits (commits gaan via het GitHub-noreply-adres).
- Dit is Branko's eigen studio-project (geen klantklus): output blijft in deze map (CLAUDE.md regel 8).

## Open punten / ideeën
- Lampfoto's lokaal bewaren i.p.v. hot-linken (voor productie op Peters site).
- "F24x" bestaat niet in de Amaran-catalogus: echte modelnaam bevestigen met Branko.
- Bestand is 10 MB (GLB 5,8 MB): GLB los laden of Draco-comprimeren als het te zwaar is.
- Aan/uit- en kleurstanden worden niet onthouden na herladen.
- v1 (hele studio met koffiehoek/YT-set/productietafel) is een blockout; v2 + web is de afgewerkte lijn.
