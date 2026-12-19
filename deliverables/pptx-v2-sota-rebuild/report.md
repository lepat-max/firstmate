# Deck v3 rebuild — « Déployer l'IA dans la DSI » (Neosoft charte)

Rebuild of deck v2 (12 slides) to the SOTA design-language spec defined in
`data/pptx-sota-exemplar-study/report.md` (§2 spec, §4 gap list, §5.1 mapping).

## Deliverables

| File | What |
|---|---|
| `deployment-ia-dsi-neosoft-v3.pptx` | The rebuilt deck — 11 slides, built from the v2 package in place |
| `renders/v3-01..11.png`, `renders/v3.pdf` | LibreOffice render proofs (fresh profile, Chillax OTFs in `user/fonts`) |
| `assets/` | Cover visual (A1), navy backdrop (A4), extracted logos, Lucide icon set |
| `scratch/motifs.py` | Parametric motif builder library (mirrored to `deliverables/pptx-v2-sota-rebuild/`) |
| `scratch/rebuild_v3.py` | The rebuild orchestrator (mirrored likewise) |

Build approach: the v2 package is recomposed **in place** (theme, masters,
layouts, notes inherited), every slide's shapes wiped and rebuilt from the
motif library, layout layer patched (32 pt titles, cover form fields removed,
confidentiality footer fixed), v2 slide 7 (raster duplicate) deleted.

## QA gates

- `lint_geometry.py`: **PASS — 0 errors** (remaining warnings are by-design
  cluster noise: same-fill spine overlays, the top-right logo inside the
  layout's own furniture span, motif sub-shapes).
- `validate.py`: **VALID** (reopens, static checks, 11-page LO render).
- §5.2 QA assertions: **PASS** — no shape bbox outside slide bounds, no `• •`,
  no leading > 120 %, min font 9 pt, `sz="3200"` present in the three patched
  layouts of the saved package, form fields absent, footer relocation verified.
- Visual review: all 11 rendered slides inspected; defects found in the first
  two render rounds (spine number z-order, master footer wrap, four
  over-long titles colliding with subtitles, S9 pill wrap, S11 PACTE overlap,
  cover double footer) all fixed and re-verified.

## Rubric — v2 → v3

| Dimension | v2 | v3 |
|---|---|---|
| Theme + fonts | BidTeam_2024 + Chillax (inherit) | unchanged, inherited |
| Title block | x=1.77 y=0.2, **28 pt** | 32 pt via layout patch (L11/L15/L16), one-line, verified in package |
| Subtitle | plain 18 pt textbox | layout idx-16 placeholder or 14 pt blue textbox |
| Margins | 0.5 in | 0.83 in left / 12.383 in right edge |
| Gutters | 0.15–0.22 mixed | constant 0.17 (comex) / 0.30 (neosoft) |
| Card hierarchy | run-on bold paragraph | kicker + title + body as separate positioned boxes |
| Sequence colors | ad-hoc grey/purple noise | navy→blue→pale→red→purple ladder everywhere |
| Fill systems | 3 mixed per slide | one per slide (white+hairline, or tinted container + white inner cards) |
| Chevron strips | raster PNG, tiny/clipped text | native MSO chevrons, 12–14 pt white labels, parametric |
| Diagrams | full-slide raster (slide 7) | slide 7 deleted (C2); flows as native chevron strips |
| Icons | 512 px raster PNGs | Lucide SVG recolored navy, native `svgBlip` embedding (+512 px PNG fallback), 0.32 in in 0.6 in white chips |
| Leading | 100 % + sixteen 300 % spacers | ≤ 1.2 enforced; no spacer paragraphs; padding via geometry |
| Effects | none | none (shadow.inherit=False everywhere) |
| Bullets | `• •` double-bullet artifact | clean; asserted by QA gate |
| Footer/page num | present but confidentiality line wraps off-slide | single line: relocated to the 3 content layouts; cover keeps its own white copy |
| Cover | empty circle motif, centered, form fields visible | A1 visual inside the layout arc ring, left-aligned title block, form fields deleted |
| Layout variety | 3 patterns, 4 identical slides | 8 distinct patterns across 11 slides |
| Summary slide | 4th repeat of bars layout | navy gradient + 3 numbered badges + red rule + next step |

## Gap closure

**Template-inheritable**

| Gap | Status | How |
|---|---|---|
| G1 grid discipline | ✅ closed | `MARGIN_L=0.83`, `CONTENT_R=12.383`, gutters 0.17/0.30 as builder constants |
| G2 native chevrons | ✅ closed | `chevron_strip`/`chevron_band` (PENTAGON+CHEVRON, adj ≤ 0.35); raster strips gone with old slide 7 |
| G3 card anatomy | ✅ closed | every motif emits kicker/title/body boxes with explicit positions |
| G4 color ladder | ✅ closed | LADDER [051742, 0055FF, CCDEFF, FF5252, 664FFF] + comex companions (INK/PRIMARY/HAIRLINE/BAND/MUTED) |
| G5 one fill system | ✅ closed | comex slides = white+hairline cards; neosoft slides = tinted container + white inner cards |
| G6 takeaway band | ✅ closed | `takeaway_band` E8EFFB bold lead-in; `takeaway_pill` brand blue; purple bars replaced by bold lead-ins |
| G7 spacing engine | ✅ closed | no empty-paragraph spacers; explicit box positions + 4–6 pt spcBef |
| G8 bullet hygiene | ✅ closed | `buNone` on inner levels; QA gate asserts no `• •` |
| G9 subtitle placeholder | ✅ closed | idx-16 placeholder when the layout carries one, else identical 14 pt blue textbox |
| G10 insets | ✅ closed | zero insets on all builder text boxes; padding via geometry |
| G11 icon system | ✅ closed | Lucide 1.94.0 SVGs recolored `#051742`, native svgBlip embedding (ext `{96DA5880-2A38-4D8A-BC5D-AB6E9DDE1FB2}` → `/ppt/media/imageSN.svg`), PNG fallback |
| G12 table style | ➖ n/a | v2 carries no tabular content; `styled_table` intentionally not implemented (§5.2 item) |
| G13 summary pattern | ✅ closed | comex S9 pattern with `backdrop-navy.jpg`, 3 badge rows, red rule, next-step line |
| G14 cover cleanup | ✅ closed | `ZoneTexte 6` deleted from the cover layout; title block left-aligned at x=6.184; date kept |
| G15 title scale | ✅ closed | `sz 2800→3200` patched in L11/L15/L16 (32 pt via inheritance, no run overrides) |

**Content-process**

| Gap | Status | How |
|---|---|---|
| C1 layout monotony | ✅ closed | §5.1 mapping: spine cards, phase columns, KPI cards, header-band cards, chevron+badge architecture, containers, badge rows, stadium rows |
| C2 slide 7 duplicate | ✅ closed | deleted via `sldIdLst` + `drop_rel` → 11 slides |
| C3 card copy | ✅ closed | run-ons split into title + ≤ 2-line bodies; v2 sidebar/orphan content folded into lead-ins and takeaway bands (100 % of substance kept) |
| C4 closing styling | ✅ closed | body in Chillax 12 pt (was Arial), red accent kept, heading treatment aligned, stadium-row containers |
| C5 orphan words | ✅ closed | boxes sized to content and copy tuned; verified orphan-free on renders |
| C6 dead space | ✅ closed | boxes sized to content; folded content fills the former 40–60 % voids |

**Asset-dependent**

| Gap | Status | How |
|---|---|---|
| A1 cover visual | ✅ closed | procedural PIL abstract 3D render (1600², arcs-free — the layout's own arc ring wraps it), accepted at quality |
| A2 icon set | ✅ closed | Lucide (unpkg, ISC), compass / graduation-cap / rocket recolored navy |
| A3 hero photo | ➖ not used | no marketing-style slide in the §5.1 mapping; available on request |
| A4 summary backdrop | ✅ closed | navy gradient 1920×1080, procedural PIL |

## Copy-editing note

Four titles were shortened so the 32 pt one-line title block (9.76 in width)
never collides with the subtitle: S3 « La trajectoire en quatre phases »,
S5 « Retour d'expérience : 2 jours », S7 « L'architecture de déploiement »,
S8 « Un changement accompagné ». No facts were lost: the 135 JH / facteur ≈ 50
headline lives in KPI card 1 of S5, and each shortened title's removed clause
is carried by the slide's subtitle or takeaway band.

## Open items

1. **A3 hero photo** — optional, not part of the approved plan; can be added to
   a marketing-style slide on request.
2. **PowerPoint-authoritative pass** — LO renders are the layout/geometry proof;
   final typography (Chillax, Aptos footer) resolves natively in PowerPoint.
3. **svgBlip icons** — native SVG rendering verified in LO; the embedded
   512 px PNG fallback covers old viewers (PowerPoint shows the SVG).
4. **Confidentiality footer** — the master's black-50 % « Restreint Néosoft et
   Tiers » line was moved onto the three content layouts (single line at
   3.4 in width, renderer-independent); the cover layout keeps its own white
   8 pt copy on the navy background.
5. **KPI captions** — « facteur ≈ 50 » is labelled as to-be-confirmed on a real
   perimeter (v2's own caveat, preserved verbatim in the summary band).
