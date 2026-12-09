# Final Project — Vallam Lore Reference

A lore reference site for an eldritch mystery campaign set on Morphe, Anno 1926.
Built from a 69-page source document: 22,000 words, 35 art assets, and one 5333×8000 city map.

## Pages

| File | Part | Holds |
|---|---|---|
| `index.html` | Home | Five gateways, the full city map, an epigraph |
| `world.html` | The World | Morphe, its day and moon, climate, the Nihil Oceans, the continents, the two religions |
| `dominion.html` | Fairbourne | The founding, Crown and Parliament, the Dominion, the Great War |
| `vallam.html` | Vallam | Culture, prohibition, immigration, the map, 9 located neighbourhoods, Vallam County |
| `factions.html` | Factions | 24 organisations across government, press, civic, academic, cultural, and the Congregation |
| `houses.html` | Houses | The nine families of Aldenmere, and nine criminal organisations |

## Components

Built on the ComponentLibrary pattern — HTML structure, CSS rules, and purpose-based content.

Counted inside `<main>`, which is the unit the Final Project brief caps at 15. `.site-nav`,
`.site-foot`, the skip link and `.hero-plate` sit outside `<main>` and are excluded as chrome.
Child classes (`.crest-tile`, `.gateway-card`, `.dossier-row`, `.place-split` and the rest) are
parts of their parent component, not components in their own right.

**Grid** (two-dimensional): `.layout`, `.crest-index`, `.place-index`, `.place-section`,
`.gateway-grid`

**Flexbox** (one-dimensional): `.entry-row`, `.dossier`, and `.entry-filter` *(to build)*

**Flow**: `.toc-rail`, `.part-intro`, `.lore-section`, `.cat-head`, `.figure-band`, `.pull`,
`.lore-list`

**14 built, 1 to build, 15 of 15 permitted.** The full inventory with per-page counts is in
`planning/wireframes.html`.

### Choosing between them

Every repeated block was measured before a component was chosen, because that is the
mistake Assignment 5 made and the postmortem recorded.

| Content | Length | Component chosen |
|---|---|---|
| Faction / family entries | 131–305 words | `.entry-row` — full width, one per row |
| Neighbourhoods | 308–1250 words | `.place-section` — long-form, locator in its own column |
| Index tiles (names + crests) | 1–4 words | `.crest-index` / `.place-index` — Grid, uniform |
| Home gateways | 5 cards | `repeat(5, 1fr)` — counted; auto-fit at 212px orphans the fifth |

Uniform content goes in a Grid of cards. Variable-length content does not — it gets a full-width
row, so nothing stretches to the height of the longest entry.

## Theme

Roles live in custom properties, so a page's accent is set once and inherited rather than
fought for with specificity:

```css
:root       { --hue: var(--gold); }
.page-world { --hue: #5fa093; }   /* ocean  */
.page-houses{ --hue: #a184cc; }   /* violet */
```

`--void` `--panel` `--rule` `--bone` `--muted` `--hue` `--glow`.
Typefaces: Cinzel (display), Josefin Sans (labels), EB Garamond (body).

## Images

- **Emblems** — white line art knocked out to transparency (alpha from luminance) so they sit on
  any dark surface, then quantised to 64 colours. 4210 KB → 1595 KB.
- **Banners and scenes** — sepia photographs, resized to 1500px, progressive JPEG.
- **Map locators** — cut from the source map by grid reference. The mapped area runs
  x 166–5166, y 166–6833 over 18 × 24 cells of 277.8px, which is why `J14` lands on the
  Confluence and not near it.

## Planning documents

Final Project deliverables live in `planning/` and render to PDF with
`python3 planning/make_pdfs.py`, which writes into `out/`:

| Source | PDF |
|---|---|
| `planning/sitemap.html` | `out/Vallam-Sitemap.pdf` |
| `planning/wireframes.html` | `out/Vallam-Wireframes.pdf` |
| `planning/proposal.html` | `out/Vallam-Proposal.pdf` |

The Assignment 7 wireframes were removed rather than carried over: they named six components
(`.card-grid`, `.entry-card`, `.place-grid`, `.place-card`, `.crest-grid`, `.house-card`) that
the build never used, and described auto-fit grids that were replaced with counted tracks.

## Testing

`audit.py` measures the rendered pages rather than reasoning about them: horizontal overflow,
contrast against the real painted ancestor, heading order, and missing `alt`.

At 1400px and 390px, all six pages: **no overflow, no heading skips, no missing alt text, and
every text/background pair meets WCAG AA** (4.5:1 body, 3.0:1 large).

## Known limitations

- `.crest-absent`, the diamond shown where an organisation has no emblem, measures 2.46:1. It is
  `aria-hidden` and carries no information, so it is decorative rather than text — but it is
  below AA and that is a deliberate exception, not a pass.
- Two of the nine families, **Fairchild and Rajiv**, are the only entries whose crest assignment
  rests on position alone; the others were confirmed against the source text (the Fairchild owl
  is named in its own paragraph).
- There is no search. With 82 sections the sticky rail and the crest and map indexes carry
  findability; a client-side filter would be the next thing to add.
- Fonts load from Google Fonts over the network. Offline, the stack falls back to Georgia and
  Gill Sans, which changes the look but not the layout.
- Content is generated by `build_site.py` from `lore.json`. Editing the HTML by hand works, but
  a rebuild overwrites it.


---

## Final Project build (December)

Three things changed: the source document, the component set, and the weight.

**New source.** The site was built from `Vallam_Setting.pdf`, 69 pages. December's
`Vallam_Rulebook.pdf` is 423 pages and uses a different type scale (20/14/12/10 rather than
70/34/19/13), so `extract.py` cannot read it and a full re-extract would drag the game rules in
alongside the setting. `build/extract_new.py` takes only the three new entries and splices them
into place: **The Daystar Foundation** (cultural), **Catacomb Club** and **The Flowered
Lantern** (criminal). Factions 23 → 24, criminal organisations 7 → 9, 42 entries in total.

**The build was broken and is now self-contained.** `build_site.py` read its content and
manifests from `/home/claude/vallam/`, a scratch folder outside the repository, so a fresh
checkout could not regenerate the site at all. Both manifests are now derived from what is
committed, by `build/manifests.py`, which means they cannot drift from the files they describe.

**`.entry-filter`, the one new component.** A client-side filter over `.entry-row` on Factions
and Houses. It ships hidden and is revealed by script, so a visitor without JavaScript never
sees a search box that cannot search; the rail and the crest index still reach every entry. The
index tiles follow their rows rather than matching separately, because matching separately made
a search show seven entries and one tile.

**Accessibility.**

| Was | Now |
|---|---|
| `index.html` had 0 `h2`; the five gateway names were styled spans | 5 real headings, so a screen reader gets five landmarks instead of an `h1` and silence |
| `.crest-absent` measured 2.47:1 on `--panel` | `#80889c`, measured **5.28:1** across 17 instances |

**Weight.** Measured over HTTP with `build/weight.py`, which counts bytes on the wire rather
than file sizes on disk, because `srcset` means one file per image and most of the art is lazy.

| Page | Phone, first screen | Whole page | Was (whole) |
|---|---|---|---|
| `index.html` | 237 KB | 237 KB | 877 KB |
| `vallam.html` | 109 KB | 649 KB | 1,961 KB |
| `factions.html` | 136 KB | 229 KB | 466 KB |
| `houses.html` | 177 KB | 236 KB | 580 KB |
| `world.html` | 85 KB | 143 KB | 190 KB |
| `dominion.html` | 61 KB | 82 KB | 163 KB |

Budget: **250 KB first screen on a phone, 350 KB on desktop, 900 KB whole page.** Per device,
because the weak-signal case is the phone, and desktop takes the 1200px city plan deliberately
— a map nobody can read a grid reference from is not a saving.

Three things got it there:

1. **AVIF and WebP beside every photograph**, JPEG kept as fallback. 60% smaller across 27
   plates. `responsive()` wraps them at write time in one pass over the finished HTML rather
   than at each of the thirteen places an image is emitted, so no site can be missed.
2. **A width ladder for the heavy plates.** The 1500px city plan was most of what `index.html`
   weighed on every device; phones now take the 800px copy.
3. **240px emblem copies.** The index tile renders at 65 CSS pixels and the entry crest at 106,
   and both were being served the same 520px file. One 240px copy covers both at 2x, and
   because both point at the same file the browser fetches it once per page rather than twice.

Measured rather than assumed: **AVIF and WebP are both larger than these quantised 64-colour
PNGs**, so the emblems keep their format. The first attempt also gave tiles and entry crests
separate files, which improved the first screen and made the whole page *heavier* — one shared
copy was the fix.

### Two entries were wearing the wrong emblems

The first run of `extract_new.py` took every image on an entry's pages. Both
Catacomb Club and the Daystar Foundation begin partway down a page the previous
entry finishes on, so each inherited the crest printed above its own heading:
Catacomb Club was given **the Sycamore Room's** emblem and the Daystar
Foundation **the Ecdysis Society's**. Two pairs of files were byte-identical,
which is what gave it away.

Measured rather than guessed: the wrong plates sat at y=179 and y=74 against
headings at y=618 and y=653. `art_on()` now ignores any image on the first page
whose bottom edge is above the entry's heading. A perceptual sweep of all 54
original images finds no visually identical pair left, and no page fetches the
same artwork twice under two names.

### What prune.py will and will not delete

It removes only `.avif`, `.webp` and the `-240/-800/-1200` copies, and only
when no page references them. **Sources are never touched**, so everything it
deletes comes back from `images_opt.py`. That is why 24 unreferenced sources
are still in `images/`: they are inputs, not waste.

### Provenance of the content and the art

`lore.json` and the image set were originally produced by two scripts,
`build/extract.py` and `build/assets.py`, which walked the 69-page
`Vallam_Setting.pdf` and prepared its plates for a black background. Both wrote
into a scratch folder outside the repository and have been **removed**: they are
superseded by `extract_new.py` for the current source, they cannot run from a
checkout, and `assets.py` created a stray directory as a side effect of being
run. What they did is recorded here instead.

`extract.py` classified headings by font size (h1 at 70pt, h2 at 34, h3 at 19,
h4 at 13, meta at 10.5 and below) and emitted a nested tree. `assets.py` sorted
each plate by saturation and aspect ratio: near-greyscale became an *emblem*,
knocked out from black to transparency and quantised to 64 colours; wide images
became *banners* and the rest *scenes*, both kept as JPEG. That classification
is the reason emblems are PNG with alpha and everything else is JPEG, and
`images_opt.py` still follows it.

### Build order

```
python3 build/extract_new.py   # only when the source document changes
python3 build/manifests.py     # derive art_manifest.json and map_manifest.json
python3 build/images_opt.py    # AVIF + WebP, width ladders, 240px emblem copies
python3 build/build_site.py    # generate the six pages
python3 build/prune.py         # drop derivatives no page asked for
python3 build/audit.py         # structure, at 1400px and 390px
python3 build/weight.py        # bytes on the wire, first screen and whole page
```

### Two neighbourhood banners are extracted but never shown

`lore.json` records banner art for **Greenvale** (`p27_x76`, 111 KB) and
**Aldenmere** (`p28_x79`, 147 KB), but `place_section` renders only the map
locator, so neither has ever appeared on a page. The files are kept as sources
rather than deleted, because the artwork is real and the decision is the
author's.

Showing them would cost no component slot, since `.figure-band` already exists
and is used on three other pages. It would add roughly 260 KB to `vallam.html`,
which is already the heaviest page at 649 KB. That trade is why it was not done
as part of a cleanup pass.

### Still outstanding

- **Self-hosting the three typefaces.** `fonts.googleapis.com` is unreachable from the build
  environment (HTTP 403 at the proxy), so the font files cannot be fetched here. This has to be
  done locally. Until then the pages fall back to Georgia and Gill Sans when Google Fonts is
  blocked or offline.
- **Art provenance.** Every plate comes from the rulebook. If any of it is not original, it
  needs clearing before publication.
- The component budget is now **15 of 15**. Anything further needs a consolidation.
