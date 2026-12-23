---
name: pptx-branded
description: "Generate or update branded PowerPoint decks from a clean template using a hybrid pipeline: placeholder filling for structural slides, pattern-slide cloning for rich content, parametric motif composition (scripts/motifs.py, SOTA design-language defaults) for free-composition slides — including a declarative compose slide kind (primitive blocks over the charte grid) and a motif harvester (scripts/harvest_motifs.py) that turns real charte decks into reusable motif packs (motif:<name> entries, scripts/normalize_charte.py re-anchors the output to the charte bar), a bundled SOTA template (patched layouts baked in) as the compliant-by-construction default base driven by a declarative spec (scripts/build_sota_deck.py), genuine SmartArt diagrams via a PowerPoint-donor graft, and one mandatory QA suite entry point (scripts/qa_deck.py: geometry lint + SOTA assertions + LibreOffice validation) that an undeliverable deck cannot pass. Load when the user asks for a presentation that must respect a company charte (e.g. the Neosoft template), when regenerating slides from a deck-spec JSON, when updating an existing branded deck without breaking the branding, when harvesting a real deck's layouts as reusable motifs, or when the deck needs real SmartArt diagrams (process, org chart, cycle, funnel, pyramid, matrix)."
---

# PPTX branded - generation and update under a charte

## Principle

A clean template (extracted once from a branded deck) is the single source of
graphic truth.
The agent never invents geometry.
Each target slide is either:

- `layout:<name>` - a structural slide created from a real layout (cover,
  table of contents, chapter, closing): the agent only fills placeholders.
- `motif:<index>` - a content slide cloned from a template pattern slide: the
  agent replaces texts zone by zone.
- `motif:<name>` - the same clone/zone flow against a **harvested motif pack**
  (a real charte deck distilled into reusable motifs; see "Motif packs" below).
- `compose` (spec-driven builder; also a `build_deck.py` entree) - a
  free-composition slide assembled from declarative primitive blocks over the
  charte grid: the agent names primitives and content, the compose engine
  places them (see the SOTA template section).

Plus, where content is a *diagram* whose item list may evolve (process,
hierarchy, cycle, funnel, pyramid, matrix), the deck-spec may declare a
`diagrams` entry that grafts a genuine, editable-in-PowerPoint SmartArt from a
donor stash (see "SmartArt diagrams - the donor graft" below).

Template data (the .pptx, its picto library, its manifest, its renders, its
SmartArt donors) lives home-side, never in this repository.
Current known instance:
`data/pptx-templates/convivio-soutenance/`
(`template-convivio-clean.pptx`, 11 slides / motifs 0-10, 10 SVG pictos in
`pictos/`, theme `BidTeam_2024`, fonts Chillax Semibold / Chillax, extracted
from `NEOSOFT_CONVIVIO_Soutenance_V0.1.pptx`).
Its `template-manifest.json` carries a `motifs` map (what each motif is and
which zones to fill) and `zone_constraints` (length limits per zone) - read
them before writing a deck-spec.
Previous instance: `data/pptx-skill-design/template-extract/`
(`template-neosoft-clean.pptx`, MACIF soutenance deck).
New templates go under `data/pptx-templates/<name>/` with their manifest.
Default base for NEW decks: the bundled `template/` directory in this skill
(`sota-template.pptx` + schema + starter spec + assets) - see the next
section; the home-side canonical copy lives at
`data/pptx-templates/sota-v3/`.

## SOTA composition library - scripts/motifs.py (the quality default)

Free-composition content slides are built with the parametric motif library,
not improvised geometry. It encodes the SOTA design language extracted from
the exemplar study (report §2) as code defaults:

- Grid: `MARGIN_L=0.83` in, right edge `CONTENT_R=12.383` in
  (`CONTENT_W=11.553`), title block x=1.77 y=0.20 (width 9.76 in), gutters
  0.17 in (comex) / 0.30 in (neosoft).
- Titles: 32 pt via the layout placeholder chain (patch the layout's
  `defRPr sz 2800→3200`; never per-run overrides); one line - keep the title
  within the 9.76 in block.
- Card anatomy: kicker + title + body as separate positioned boxes, zero
  text insets, padding via geometry; ONE fill system per slide (white +
  hairline cards, or tinted container + white inner cards).
- Sequence ladder navy→blue→pale→red→purple (`LADDER`) + comex companion
  palette (INK/PRIMARY/HAIRLINE/BAND/MUTED): position in a process =
  position in the ladder, never decorative color.
- Components: `add_text/P/PR`, `equal_columns`, `spine_card`,
  `phase_column`, `chevron_strip`/`chevron_band` (native MSO chevrons),
  `kpi_card`, `takeaway_band`/`takeaway_pill`, `numbered_badge`/`badge_row`,
  `container_with_inner_cards`, `stadium_row`, `icon_chip` (SVG recolored,
  NATIVE svgBlip embedding + 512 px PNG fallback - the same pairing
  PowerPoint itself saves), `lead_in`, `title_and_subtitle`.
- Negative rules: no raster diagrams, no raster icons, no empty-paragraph
  spacers (padding via geometry, spcBef 4-6 pt), leading ≤ 120 %, no shape
  effects (shadow.inherit=False), no form-field leftovers on covers, kickers
  and chevron labels always white (exemplar-faithful, pale bands included),
  the title anchor clears the layout watermark zone (2.20 in), the subtitle
  shares the title's left x (zero glyph insets on both - padding comes from
  geometry), and step/sequence boundaries stay crisp: adjacent chevrons
  never share a fill (chevron_strip refuses same-fill neighbours; composers
  cycle the sequence ladder), and the lint fails same-fill neighbours that
  touch or interlock horizontally with no gutter (full containment, the
  square-off overlay pattern, and vertical band-on-body stacking exempt).

`import motifs` and compose slide by slide; the proven orchestrator is the
v3 rebuild (home-side `data/pptx-v2-sota-rebuild/scratch/rebuild_v3.py`,
mirrored under `deliverables/pptx-v2-sota-rebuild/` in the firstmate repo):
load the existing package in place, patch the layout layer (32 pt titles,
cover form-field removal), wipe and recompose each slide from the library,
delete raster-duplicate slides via `sldIdLst` + `drop_rel`.

## SOTA template - the compliant-by-construction default base

`template/sota-template.pptx` (bundled; canonical copy +
`template-source-spec.json` at `data/pptx-templates/sota-v3/`) is a clean
package derived from the v3 deck with the patched layouts baked in: 32 pt
Chillax Semibold title block anchored at 2.20 in - right of the content
layouts' rotated-'S' watermark freeform (bbox right edge 2.08 in), the
exemplar placement - with the subtitle placeholder and textbox on the SAME
2.20 in left anchor (title and subtitle always share their left x), 14 pt
blue subtitle, 0.83 in grid furniture, no cover form fields,
single-line confidentiality footer on the content layouts. It carries one
generic example slide per motif pattern (cover, spine_cards, phase_columns,
kicker_columns, kpi_cards, header_cards, badge_steps, navy_columns,
containers, summary, closing, styled_table, takeaway, chevron_badges) - so
any new deck starts compliant by
construction instead of re-deriving the layout patches.

**Spec-driven build path (preferred for new free-composition decks):
spec → motif library → QA gate → validate.**

```bash
"$PPTX_SKILL_PYTHON" scripts/build_sota_deck.py deck-spec.json   # spec carries "output" + "slides"
"$PPTX_SKILL_PYTHON" scripts/lint_geometry.py out/deck.pptx      # QA gate, then qa_gate.py, then validate.py
```

- A spec slide is `{"pattern": "<one of the 14>", ...content...}` - the
  builder composes it from scratch with the motif library over the matching
  host slide and drops the unused example slides. Every content param is
  optional: omitted params compose the generic placeholder content.
- Patterns and their params (full schema:
  `template/sota-deck-spec.schema.json`; working example:
  `template/starter-deck-spec.json`): `cover` (title lines, subtitle, meta,
  date, optional visual - without one the layout's arc motif carries the
  cover), `spine_cards` (cards num/title/body + lead), `phase_columns`
  (columns kicker/title/bullets, optional chevrons, invert_last),
  `kicker_columns`, `kpi_cards` (kpis value/caption, optional band +
  chevrons), `header_cards`, `badge_steps` (steps num/label/subs),
  `navy_columns`, `containers` (containers heading/icon/cards + pill),
  `summary` (rows num/title/body + next lead/body; template:assets navy
  backdrop default), `closing` (heading, subtitle, blocks),
  `styled_table` (headers, rows of cell strings, col_widths, lead - navy
  header + banded rows, no grid), `takeaway` (rows lead/body +
  band lead/body - the full-width takeaway-band showcase; the pill variant
  is the `containers` pattern's `pill` param), `chevron_badges` (chevrons
  labels + lead + close - numbered badges over the 5-chevron ladder strip).
  `takeaway` composes the white sibling of `summary`: three numbered-badge
  rows (badge + 16 pt navy title + 12 pt body) evenly spaced on the grid
  above the full-width takeaway band - bare floating text lines are not a
  SOTA composition.
- **`compose` - the free-composition pattern** (full block language in the
  schema; working example: the 4th slide of `template/starter-deck-spec.json`):
  `{"pattern": "compose", "title": ..., "subtitle": ..., "blocks": [...]}`.
  A title is required (slide-level `title` or a `title_and_subtitle` block;
  `subtitle` requires a title); optional `backdrop` (template:-resolvable
  image; missing file → plain navy rect), `title_color` (e.g. white over a
  backdrop) and `grid` (per-slide `{x0, x1, top, bottom}` override). Each
  block = ONE primitive + a region hint + params; unknown
  primitive/param/slot fails loud (the error lists the accepted names).
  - Primitives (22): `spine_card`, `phase_column`, `chevron_strip`,
    `chevron_band`, `kpi_card`, `takeaway_band`, `takeaway_pill`,
    `numbered_badge`, `badge_row`, `container_with_inner_cards`,
    `stadium_row`, `icon_chip`, `lead_in`, `title_and_subtitle`,
    `styled_table`, `text`, `equal_columns`, `chip`, `flow_arrow`,
    `chip_flow_row`, `chip_flow_connector`, `hbar`.
  - `chip` = rounded pale card with a bold navy title and optional 10.5 pt
    sub line — the building block for source-faithful architecture and
    service-topology slides (service cards, integration tiles, rule chips).
    `center: true` anchors the title+sub block on the chip's vertical middle
    (the flow-row look); the default keeps the legacy top-leaning layout.
  - `flow_arrow` = thin straight connector between chips: right-pointing
    when the region gives `w`, down-pointing when it gives `h` (muted by
    default). Chips + flow_arrows re-create an architecture diagram with
    explicit connectors instead of a chevron strip. For sequence rows,
    prefer `chip_flow_row` — hand-placed `flow_arrow`s cannot keep the
    row contract (their size is fixed while the region fractions drift).
  - `chip_flow_row` = a sequence row in ONE primitive: an ordered
    `items` list (`{title, sub?}`) laid out on ONE line of chips
    separated by exact, equal arrow `gap`s (default 0.42 in), each gap
    carrying a right-pointing arrow horizontally centered in the gap and
    vertically centered on the chip height, never overlapping a shape —
    the rendering contract in one line: one line, equal gaps, arrows
    centered, no overlap. `widths` = per-item relative width weights
    (default equal); `arrows: false` keeps the same rhythm without arrow
    shapes (target rows of vertical connectors); `as` registers the row
    so `chip_flow_connector` can attach. Fails loud (build-time
    ComposeError/ValueError) when a gap could not hold its arrow clear of
    both chips (< ~0.38 in with the default 0.30 in arrow) — bad inputs
    never reach the deck.
  - `chip_flow_connector` = the down arrow between two registered rows:
    `{"from": "<row>", "chip": <i>, "to": "<row>"}` places a down arrow at
    the from-row chip's horizontal center, top edge a fixed 0.06 in below
    the upper row's bottom and bottom edge 0.06 in above the lower row's
    top — it cannot touch either shape by construction. Fails loud when
    either row is missing/unplaced, the chip index is out of range, the
    vertical gap is too small, or the center would land in a gap of the
    to-row instead of on a chip.
  - `hbar` = palette-colored horizontal breakdown bar (bold label left,
    bar scaled `value/vmax`, bold count right; `color` = named palette or
    6-hex) — use for “répartition” rows; pick one ladder color per row,
    never a rainbow.
  - Region resolution order: `region_in` (inches) | `region` (FRACTIONS of
    the content box x 0.83→12.383, y 1.50→6.90) | `slot` (named; default
    `body`) — then an optional subdivision: `grid`+`col` (a named
    `equal_columns` grid) | `cols`/`col`/`gutter` (equal columns of the box
    width) | `rows`/`row` (equal vertical split). Slots (full grid width):
    `top` 1.50–1.85, `upper` 1.90–3.80, `body` 1.90–5.70, `lower` 3.90–5.70,
    `lead` 5.75–6.10, `footer`/`band` 6.15–7.05, `full` 1.50–6.90.
  - Heights: an `h` param wins over the region h; it is REQUIRED for
    `spine_card`, `phase_column`, `kpi_card`, `container_with_inner_cards`
    and `text` (fail loud otherwise).
  - Colors: named palette (`navy/blue/pale/red/purple/ink/primary/hairline/band/muted/white`)
    or 6-hex; color-taking primitives default to the LADDER4 sequence cycled
    BY BLOCK INDEX; chevrons cycle the ladder unless an explicit `colors`
    list (1:1 with labels) is given.
  - Every negative rule is enforced at compose time (≥9 pt text, leading
    ≤ 1.2, no empty paragraphs) and by the same QA gates as named patterns;
    `badge_row` is the navy-background primitive (white text).
- Template resolution: spec `"template"` → `$PPTX_SOTA_TEMPLATE` → the
  bundled copy → the canonical home-side package. `icons_dir` defaults to
  `template:assets/icons` (`template:<path>` resolves inside the template's
  directory).
- One host slide per pattern: the same pattern cannot appear twice in one
  spec (build a second deck or extend the motif library instead).

`build_deck.py` (the clone/zone flow below) starts from the same template
when its spec omits `"template"` or names one by bare name: resolution is
spec → `$PPTX_SKILL_TEMPLATE` → the bundled SOTA template (a bare name is
looked up in `template/`). Its `motif:<index>` entries clone the template's
example slides as zone-fillable starting points. It also carries the two
compositional entrees:
- `{"entree": "compose", "layout": "<host layout name>", "title", "subtitle",
  "blocks": [...]}` - the same compose engine as `build_sota_deck.py`, over a
  layout of the chosen template (the layout is REQUIRED - there is no
  arbitrary default on a foreign template; the error lists the available
  layouts). The manifest records the blocks, so updates rebuild compose
  slides in place from their blocks - no motif source needed.
- `{"entree": "motif:<name>", "motif_packs": ["<pack dir or pack-manifest.json>"],
  "zones": {...}}` - a slide cloned from a **harvested motif pack** (see the
  next section). The pack's source sha1 must equal the build template's sha1
  (a cross-package ref is refused loudly - zone indexes are meaningless
  across packages); zone names are matched against the pack's recorded
  zones, and a zone recorded as fixed furniture warns instead of filling.

## Motif packs - harvesting a real charte deck

A motif pack turns a real charte-compliant deck into reusable `motif:<name>`
entries. The harvester ingests the deck (plus its `template-manifest.json`
when one exists) and distills every slide into a motif record:

```bash
"$PPTX_SKILL_PYTHON" scripts/harvest_motifs.py <deck.pptx> --out <pack-dir> \
  [--name <pack>] [--manifest <template-manifest.json>] [--hints <hints.json>] \
  [--slides 2,5,6,9] [--render]
```

- Zones = text-bearing shapes (name, type, position/size in inches, runs);
  everything else (pictures, tables, decor, empty frames) is recorded as
  **fixed furniture** - rebuilt as-is on clone, never zone-filled. Raster
  furniture below 0.9 in is flagged in the pack (the QA gate refuses raster
  icons; prefer raster-free motifs when the QA bar applies).
- Motifs auto-name `s<NN>-<slug of title|layout>`; `--hints` (a JSON map)
  overrides names and descriptions. `--render` proofs each motif as a PNG.
- The pack lives under `data/pptx-templates/<name>-pack/` (home-side
  convention): `pack-manifest.json` (source template + sha1 + slide count,
  theme, measured `source_deviations` - sub-32pt layout titles, subtitle
  x-deltas, oversized leading - and the recommended normalize step), one
  motif record per slide (zones, fixed furniture, constraints copied
  verbatim from the source manifest), `README.md`, optional `renders/`.
- Round-trip recipe (proven on `convivio-soutenance`, 11 motifs): harvest →
  `build_deck.py` with `motif:<name>` entries + `motif_packs` (+ at least one
  `compose` slide) → **`normalize_charte.py <deck.pptx> [--fix-leading]`** to
  re-anchor the output to the charte bar (32 pt layout titles, title/subtitle
  re-anchored to x=2.20 with zero insets, leading > 1.2 → 1.15; reports
  raster icons and off-canvas shapes for review) → the full QA suite →
  visual inspection of every rendered page.
- Zone names in a pack come from the source deck's shape names (which may
  contain non-breaking spaces) - copy them from `pack-manifest.json`, do not
  retype. `update_deck.py` handles packs like any motif source: unchanged
  slides stay untouched, changed zones re-clone in place from the deck's own
  copy of the motif (same-package, no cross-package clone).

## Canonical quality references

- SOTA design-language spec + quantified gap list:
  `data/pptx-sota-exemplar-study/report.md` (§2 spec, §4 gaps, §5 plan).
- v3 rebuild report (rubric, gap-closure tables, QA evidence):
  `data/pptx-v2-sota-rebuild/report.md`.
- Exemplar renders (visual ground truth):
  `data/pptx-sota-exemplar-study/renders/`.
- v3 builder code: `data/pptx-v2-sota-rebuild/scratch/{motifs,rebuild_v3}.py`
  (identical to the `scripts/motifs.py` shipped here).
  These live in the firstmate home's gitignored `data/`; read them before
  any new branded build.

## Stage 0 - Python environment (run before ANY build)

Venvs born inside disposable labs die with them, and the next session silently
falls back to regex surgery on the XML. Pin the environment instead:

```bash
export PPTX_SKILL_PYTHON="$(<skill-dir>/scripts/ensure_venv.sh)"
```

`ensure_venv.sh` creates/repairs a venv (default location: `.venv` next to the
skill; override with `PPTX_SKILL_VENV`) with `python-pptx`, `pillow` and
`lxml` (uv preferred, `python3 -m venv` fallback) and prints the interpreter
path. Run every pipeline script with `"$PPTX_SKILL_PYTHON"`. A script launched
without it stops with a reminder instead of failing mysteriously.

## Workflow

1. New free-composition decks: prefer the spec-driven SOTA path (previous
   section) - write a `sota-deck-spec.json` of pattern slides and run
   `build_sota_deck.py`; no template inventory needed (the template IS the
   starting package). The remaining steps cover the clone/zone flow
   (`build_deck.py`) and the gates both paths share.
2. Read the template manifest if it exists, or generate it:
   `"$PPTX_SKILL_PYTHON" scripts/inventory_template.py <template.pptx> manifest.json`.
   It lists layouts with placeholder idx, pattern slides with shape names and
   current texts, media, and the theme palette.
   This is the reference for choosing entries and writing zones.
3. Write a `deck-spec.json`:

```json
{
  "template": "<path to template.pptx>",
  "output": "out/deck.pptx",
  "donors_dir": "<optional: SmartArt donor stash, see below>",
  "slides": [
    {"entree": "motif:0",
     "zones": {"Espace réservé du texte 2": "Deck title",
               "Espace réservé du texte 4": "JJ/MM/AAAA"}},
    {"entree": "motif:3",
     "zones": {"Titre 1": "New title",
               "Rectangle 5": {"paras": ["Label", "Value"],
                               "font": "Montserrat"}}},
    {"entree": "motif:9"},
    {"entree": "layout:Light_blue",
     "diagrams": [
       {"donor": "process-chevrons-7",
        "rect": [0.90, 1.04, 11.53, 0.60],
        "labels": ["Intention", "Brief", "Code & tests", "PR & CI",
                    "Déploiement", "Feature switch", "Activation"]}
     ]}
  ],
  "notes": {"0": "Speaker note"}
}
```

   A slide may carry `"pinned": true`: it will be left untouched by updates.
   Zone keys are shape NAMES copied verbatim from the manifest; the template's
   French shape names contain non-breaking spaces (e.g. `Rectangle\u00a0: coins
   arrondis 7`) - copy them from the manifest, do not retype.
   A zone value may carry `"text"`, `"paras"`, plus optional `"color"`
   (RRGGBB), `"size"` (pt) and `"font"` (latin typeface) applied to the
   written first run of each line.
   A slide may carry `"diagrams"`: a list of SmartArt grafts (donor name, rect
   in inches, one label per node - the count must equal the donor's node
   count, see `--list-donors`).
4. Build: `"$PPTX_SKILL_PYTHON" scripts/build_deck.py deck-spec.json`.
   Cloning keeps the source layout so text inherits its formatting.
   Text replacement preserves the first-run formatting of each paragraph;
   `"paras"` lines map onto the paragraphs that carry runs (spacer paragraphs
   of the source design are preserved as-is - a line written into a runless
   spacer would lose all formatting); extra run-bearing source paragraphs are
   blanked, never deleted, so geometry survives.
   The build writes `<output>.manifest.json`, the record consumed by updates,
   then grafts every `diagrams` entry onto the saved file. A graft failure
   (empty donor stash, node-count mismatch) FAILS THE BUILD loudly - it never
   ships a blank-rendering diagram silently.
5. Icons: prefer native SVG - template pictos (`pictos/` next to the template,
   already on-charte) or the motif library's icon chips:
   `motifs.icon_chip(slide, cx, cy, "<icon>.svg", "<icon>.png")` embeds an
   SVG (Lucide, ISC license, cached download; recolor `currentColor` → the
   palette hex) as a NATIVE svgBlip with a PNG fallback, sized 0.32 in inside
   a 0.6 in white chip.
   `pictos.py insert` rasterizes to PNG - legacy path kept for old decks; do
   not use it for new icon work (the no-raster rule).
6. MANDATORY QA SUITE - the last pipeline stage before delivery:
   `"$PPTX_SKILL_PYTHON" scripts/qa_deck.py <deck.pptx> [--render-dir DIR] [--strict] [--keep-going]`
   One entry point chaining the three check stages in order; the deck is
   NOT deliverable until the suite exits 0. Fix the deck-spec or the
   geometry and rebuild, never review-fix later. `--strict` also fails on
   lint warnings; `--keep-going` reports every stage instead of stopping
   at the first failure.
   Complete check inventory (stage -> checks):
   a. Geometry lint (scripts/lint_geometry.py) - shape overlaps (hard
      error; sub-0.08" "kissing" slivers warn), off-canvas bleed and
      content-span drift (warnings - bleed can be template design),
      row/column alignment, equal gaps and baselines (warnings - shapes
      strictly contained in a bigger shape are excluded from the
      clustering: an inner text box is not a row element), minimum
      label size 9 pt (hard error - the 7 pt chevron-band failure class),
      text overflow (hard error - a general visual control: every text
      frame is measured against the shape that visually owns it,
      estimated text height at its font sizes vs shape height, per shape
      and per slide, using the shape's real text insets and per-paragraph
      leading; table cells are judged per cell against their row height;
      frames carrying inherited run sizes are exempt - the estimate is
      defined only for explicit sizes), title-block clearance (hard
      error - the resolved title bbox must not intersect any horizontal
      band, rule, subtitle line or the logo zone, nor any layout
      furniture: the rotated-'S' watermark freeform is a no-go zone, the
      exemplar anchor starts the title at 2.20 in; full-bleed backgrounds
      exempt; degenerate placeholder geometry resolves through the
      layout), subtitle left-alignment (hard error - judged on GLYPH
      position, box left plus the effective left inset resolved through
      the layout ph chain, because a title placeholder inheriting the
      charte's lIns=36000 next to a zero-inset textbox shifts its glyphs
      0.04 in even when the boxes share the same left x; the builder
      zeroes the insets on the title and subtitle placeholders and on
      every layout's idx-0/idx-16 phs), and step-boundary crispness
      (hard error - two sizable shapes with the same solid fill that
      touch or interlock horizontally with no gutter blur a step/sequence
      boundary; full containment, the square-off overlay pattern, and
      vertical band-on-body stacking are exempt). `--min-pt`, `--tol`,
      `--span` tune it.
   b. SOTA QA assertions (scripts/qa_gate.py) - shape bounds inside the
      slide (cover-picture horizontal bleed exempt - the exemplar cover
      pattern), no `• •` double-bullet artifacts, numeric leading ≤ 1.2,
      explicit font ≥ 9 pt, a non-empty title on every slide (placeholder
      idx 0 or a `Titre…` shape) that resolves to the 32 pt title scale
      (layout defRPr sz=3200 through the chain, or an explicit ≥ 32 pt
      run for the textbox-title patterns), no raster icon inserts (a
      picture displayed under 0.9 in must carry a native svgBlip - the
      pictos.py raster path fails here), no cover form-field leftovers
      ("rédigé par / validé par" on the cover slide or its layout), and
      typeface-name hygiene (no whitespace-padded typeface attribute in
      any slide, layout or master part). Errors exit 1.
   c. Validate (scripts/validate.py) - reopen with python-pptx, static
      checks (leftover placeholder prompts, forbidden markers), headless
      LibreOffice PDF render with page count equal to the slide count,
      PNG per page for visual inspection. Never deliver a file without
      full validation.
   Upstream of the suite, the motif library and builder enforce their own
   fail-loud guards: chevron_strip refuses same-fill neighbours, the
   builder refuses unknown/duplicated patterns, wrong template host
   counts and missing templates.
7. Inspect the suite's rendered PNGs visually (text overflow, truncated
   words) and iterate on the deck-spec if needed. For typography-true
   renders use a LibreOffice profile that contains the charte fonts:
   `soffice -env:UserInstallation=file://<dir>/lo-profile --headless ...`
   with the Chillax/Montserrat files copied into `lo-profile/user/fonts/`.

## SmartArt diagrams - the donor graft

A genuine SmartArt auto-lays-out (it cannot overlap by construction), stays
editable in PowerPoint, and inherits the host theme: colors and fonts resolve
against the deck at open time, so the charte comes for free (a donor authored
on Office blue/Calibri renders navy + Chillax inside a Neosoft deck - proven
in the investigation, report §3.3). python-pptx cannot create SmartArt; the
graft is zip-level and stdlib-only (`scripts/inject_smartart_donor.py`).

Donors live in a **stash**: default `<skill>/donors/`, override with
`PPTX_SKILL_DONORS` or the spec's `"donors_dir"`. A donor is a
**PowerPoint-authored** .pptx containing one SmartArt (`<stash>/<name>.pptx`)
or an unpacked `data1.xml` family (`<stash>/<name>/`).

- **Never fabricate donors with LibreOffice** - it cannot create SmartArt and
  a LibreOffice-made (minimal-model) donor renders blank. The stash is
  authored once by the captain in PowerPoint: recipe table in
  `donors/README.md`, unattended generator macro `donors/generate_donors.bas`
  (~17 donors: chevron/process/org/cycle/funnel/pyramid/matrix × node counts).
  Until then the graft refuses loudly with the remedy message - keep such
  slides on native template shapes instead.
- CLI (when grafting outside a build):
  `inject_smartart_donor.py <src.pptx> <dst.pptx> <slide#> --donor NAME --rect L,T,W,H --labels "A|B|C" [--donors-dir DIR]`
  (rect in inches; labels count must equal the donor node count;
  `--list-donors` shows the stash with node counts and layout ids; grafts
  chain into one deck - part names auto-increment).
- **Fidelity caveats**: LibreOffice renders linear layouts (process/chevron,
  cycle) well but imports hierarchies partially (the reference org chart
  shows ~4 of 9 nodes) - the LO render is advisory for hierarchies/cycles and
  the authoritative proof is opening the deck in PowerPoint. A *minimal-model*
  graft (no donor, `data/pptx-smartart-investigation/scripts/inject_smartart.py`,
  kept for reference) renders blank in LibreOffice and only in PowerPoint.
- A grafted diagram is owned by the deck-spec: on update the slide is
  regenerated and the diagram re-grafted from the spec's `diagrams` entry
  (remove-then-regraft, no doubling). A same-entree regen also carries
  diagram relationships over the clone. If in doubt (manual diagram edits to
  preserve), mark the slide `pinned`.

## Typography (charte pair)

- **Titles: Chillax Semibold** - inherited from the template theme (major
  font); never override manually.
- **Body: Montserrat** - set `"font": "Montserrat"` on body/caption zones
  where the deck should carry the pair's body face (the template's inherited
  body is Chillax; the `"font"` zone key applies the latin typeface to the
  written runs).
- **SmartArt node text** inherits the host theme minor font (Chillax for the
  convivio template) - on-charte by construction.
- Neither font is embedded in a .pptx: require Chillax + Montserrat installed
  on the rendering machine (`~/Library/Fonts` - verified present: Chillax
  family incl. Semibold, Montserrat family incl. Regular/SemiBold/Bold) or
  plan a PDF export from a machine that has them. If Montserrat is missing,
  download it free (Google Fonts, OFL license) and install both weights used;
  do not silently let the renderer substitute a system face for a charte one.
- Colors: unchanged charte rules below (theme palette only).

## Update mode (captain decision Q3 confirmed)

Every slide not marked `pinned` is regenerated on update; manual edits survive
only by marking the slide `pinned`.
Run `"$PPTX_SKILL_PYTHON" scripts/update_deck.py <deck.pptx> <new-deck-spec.json>` against
the existing deck and its `<deck>.manifest.json`.
Unchanged slides are left untouched; changed non-pinned slides are re-cloned in
place and re-filled; added slides are cloned from another deck slide with the
same motif; removed slides are dropped.
If an update needs a motif the deck does not contain yet and any slide is
pinned, the update aborts - rebuild the whole deck instead (a cross-package
clone could corrupt it).
An update that changes a slide's `entree` (motif swap or motif->layout)
rebuilds that slide in place from the new entry's own source.
A `compose` slide (either builder) always rebuilds in place from its blocks
when anything in its entry changes (title, subtitle, layout, blocks) - it
needs no motif source; adding a compose slide never triggers the
full-rebuild fallback. Freshly added or regenerated slides get a unique
slide-part name (python-pptx names new parts by slide count, which collides
with still-alive parts once any slide part was renamed - seen: duplicate
slideN.xml zip entries LibreOffice refuses to load).
Picto inserts are manual edits on a slide: a regen clones the slide's current
state so inserts survive a same-entree regen, but they are lost if the slide
is rebuilt from another motif - mark such slides `pinned` when in doubt.
Grafted SmartArt diagrams follow the spec, not the old slide: a regenerated
slide drops its current diagrams and re-grafts exactly what the new spec
declares (nothing if the entry declares none).
The pinned flag that protects a slide is the one recorded at build/update
time; pinning a slide in a later spec alone does not protect it in that pass.

## Hard rules

- SOTA defaults are not optional: 0.83 in grid / 0.17-0.30 gutters, 32 pt
  titles, kicker+title+body card anatomy, sequence color ladder, one fill
  system per slide, native chevrons and SVG icon chips - no raster diagrams,
  no raster icons, no form-field leftovers on covers.
- A deck failing the QA gate (lint_geometry errors or qa_gate errors) is not
  delivered.
- A motif is used as-is: if no motif fits, widen the pattern library (back to
  the captain) instead of improvising geometry.
- Respect zone length constraints; a too-long text overflows (seen in QA).
- Never hand-code a color outside the theme palette; use the manifest palette.
- Donor SmartArt is PowerPoint-authored only - never LibreOffice-made (blank
  render); the graft fails loudly on an empty stash instead of improvising.
- Fonts Chillax and Montserrat are not embedded: require them installed on the
  final rendering machine, or plan a PDF export.
- Unmask hidden source slides (`show="0"`) if they are kept.
- Table and chart shapes are not zone-fillable: a motif containing a table or
  a chart ships with its table/chart as static reference geometry (see
  convivio-soutenance motif 7); filling them needs direct python-pptx work
  outside the deck-spec contract.

## Tests

Smoke test (proven end-to-end 2026-12-19, artifacts under
`data/pptx-smartart-pipeline-build/smoke/`): Stage 0 venv -> build with zones +
`"font"` key -> in-build donor graft of two real PowerPoint donors (multi-part
naming, label-count refusal, empty-stash refusal) -> geometry lint (0 errors;
template sliver/furniture noise as warnings) -> validate (LO PDF page count)
-> charte-profile render (donor diagrams render in LO; the minimal-model graft
renders blank, as documented) -> update regen of the grafted slide (diagrams
survive once each, package rels verified).
The unit tests from the design draft
(`data/pptx-skill-design/skill-draft/tests/test_skill.py`) exercise cloning,
zone replacement and the update diff (pytest; needs `PPTX_SKILL_PYTHON`).
QA-gate smoke (2026-12-19): `qa_gate.py` PASSes the v3 deck and FAILs (exit 1,
bounds + leading errors printed) on a deliberately broken copy; motif-library
provenance: the full 11-slide v3 rebuild (`data/pptx-v2-sota-rebuild/`) was
composed exclusively through `scripts/motifs.py`.
SOTA-template smoke (2026-12-19): the template assembled from the v3 base
over all 11 patterns (dark-logo fix verified in renders, QA gate + renders
clean), then extended to 14 pattern hosts (styled_table via the
`motifs.styled_table` banded-table builder, takeaway band showcase,
chevron strip with numbered badges; lint 0 errors, qa_gate PASS, renders
verified); the 3-slide starter-spec demo built from the template through the
full gate (lint 0 errors / 2 by-design warnings, qa_gate PASS, validate
VALID, renders visually verified); bundled-default resolution proven from a
neutral cwd with no env overrides - `build_sota_deck.py` composed the starter
spec from the skill copy (gate PASS) and `build_deck.py` cloned its
`motif:0` example (1-slide deck, lint PASS).
Compose + motif-pack smokes (2026-12-22): backward-compat proven first - the
original 3-slide starter spec rebuilt under the compose engine produced
byte-identical 60-dpi page renders (the moved-verbatim title helpers are
render-neutral); the extended 4-slide starter (compose example: lead_in +
4× kpi_card in a cols-4 subdivision + takeaway_band + chevron_band, auto
ladder) passes the full gate and renders clean; the convivio template
harvested into an 11-motif pack (`--render` proofs), then the round trip
build_deck (compose + motif:s05/s06/s09 from the pack) → normalize_charte →
full QA suite (lint 0 errors, QA gate PASS, validate VALID) → all four
pages visually inspected; update flow on a copy: compose regen in place,
motif zone-change regen, compose add (5-slide result re-passes the full
suite, added slide visually verified), manifests carrying title/subtitle +
blocks.
