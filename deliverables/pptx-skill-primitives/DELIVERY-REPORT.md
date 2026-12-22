# Delivery report — pptx-skill-primitives

Crewmate task `pptx-skill-primitives` (local-only mode). Branch:
`fm/pptx-skill-primitives`. The live skill is the user-level
`/Users/p.corteel/.agents/skills/pptx-branded/` (untracked by any repo), so
this directory carries a MIRROR of every changed/added skill file so the
branch commit records the change. The authoritatively edited surface is the
live skill directory; all evidence lives home-side under
`/Users/p.corteel/firstmate/data/pptx-skill-primitives/`.

## What shipped

- **Capability 1 — `compose` slide kind.** A declarative free-composition
  slide for both builders: 17 primitives (`spine_card`, `phase_column`,
  `chevron_strip/band`, `kpi_card`, `takeaway_band/pill`, `numbered_badge`,
  `badge_row`, `container_with_inner_cards`, `stadium_row`, `icon_chip`,
  `lead_in`, `title_and_subtitle`, `styled_table`, `text`, `equal_columns`)
  placed by region hint (`region_in` inches | `region` fractions | named
  `slot`) with optional subdivisions (`grid`+`col`, `cols/col/gutter`,
  `rows/row`), fail-loud param/typo guards, negative rules enforced at
  compose time, ladder colors cycled by block index. Integrated into
  `build_sota_deck.py` (pattern `compose`, dynamic host allocation in
  1..13, spec-order `sldIdLst` reorder) and `build_deck.py` (entree
  `compose` with required layout). Schema (`composeBlock`/`regionHint`
  $defs, pattern enum) + composed 4th slide in the starter spec.
- **Capability 2 — motif harvester + pack round trip.**
  `scripts/harvest_motifs.py` distills a real charte deck into a motif-pack
  directory (`pack-manifest.json`: source template + sha1, theme, measured
  `source_deviations`, per-slide zones/fixed furniture/constraints, README,
  render proofs). `build_deck.py` resolves `motif:<name>` entries against
  spec `motif_packs` (sha1-guarded, fail-loud). `scripts/normalize_charte.py`
  re-anchors an output deck to the charte bar (32 pt layout titles,
  title/subtitle re-anchor + zero insets, `--fix-leading`, report-only
  raster/off-canvas review).
- **`scripts/selfcheck.sh`** — venv + 12 script imports + spec/schema
  consistency + starter build through lint + qa_gate.
- **SKILL.md** — both capabilities documented (compose block language,
  harvester usage, `data/pptx-templates/<name>-pack/` home convention,
  normalizer step in the round-trip recipe, update-mode compose semantics),
  new smokes recorded in Tests.

## Changed / added files (mirrored under `skill/`)

| File | Status |
|---|---|
| `SKILL.md` | edited |
| `scripts/compose_blocks.py` | new — shared compose engine |
| `scripts/build_sota_deck.py` | edited — compose pattern, host allocation, reorder; title helpers moved verbatim to compose_blocks |
| `scripts/build_deck.py` | edited — compose entree, motif-pack resolution, manifest title/subtitle |
| `scripts/update_deck.py` | edited — compose-aware update (norm, in-place regen, add), unique-partname guard everywhere |
| `scripts/harvest_motifs.py` | new |
| `scripts/normalize_charte.py` | new |
| `scripts/selfcheck.sh` | new |
| `template/sota-deck-spec.schema.json` | edited — compose pattern + block language |
| `template/starter-deck-spec.json` | edited — 4th compose example slide |

## Verification (evidence home-side, `data/pptx-skill-primitives/`)

- Backward compat: original 3-slide starter spec rebuilt under the enhanced
  scripts — pages byte-identical across pre-change and TWO post-change
  builds, per-slide spTree dumps byte-identical, QA output identical
  (`baseline/`, `logs/backward-compat-final.txt`).
- Compose: extended 4-slide starter builds clean through lint (0 errors) +
  qa_gate + validate; composed page visually inspected
  (`compose-examples/`).
- Harvest round trip: convivio template → 11-motif pack (`packs/convivio-pack/`)
  → 4-slide demo deck (compose + motif:s05/s06/s09) via `build_deck.py` →
  `normalize_charte.py` → full QA suite PASS → all four pages visually
  inspected clean (`demo/`).
- Update flow: compose regen in place, motif zone-change regen, compose add
  — 5-slide result re-passes the full suite; added slide visually verified;
  manifests carry title/subtitle + blocks (`demo/update-test/`).
- Selfcheck: `scripts/selfcheck.sh` PASS (imports, schema consistency,
  starter build + lint + qa_gate).

## Additive ask — enhanced POC-IA rebuild (001.msg)

The POC lane's rebrand deck (`poc-ia-deck-rebrand`, 21 slides) was rebuilt as
a v2 using the enhanced skill, entirely home-side under
`/Users/p.corteel/firstmate/data/poc-ia-deck-rebrand/enhanced/` (builder +
spec + deck + 60-dpi renders + `ADDENDUM.md`). Slides 9 and 21 were
re-expressed as `compose` slides (KPI-card rows + phase columns / badge-row
spine) where v1 had compressed the source's stat chips into prose; the other
19 pages are byte-identical at render level (19/21 same-environment 60-dpi
page diff — the regression proof). Full suite PASS on the v2 (lint 0 errors,
qa_gate, validate). The rebuild drove two compose-engine improvements that
are part of this commit's `compose_blocks.py`: palette-name `title_color`
and the title-without-subtitle idx-16 re-anchor (see `ADDENDUM.md`).

## Notes

- The pinned venv's python-pptx is patched: `Presentation.slides` canonicalizes
  slide partnames on first access — every add path needs the unique-partname
  rename guard (implemented; duplicate slideN.xml zip entries were observed
  without it).
- Freshly added/regenerated slides always get a unique slide-part name;
  manifests gain `title`/`subtitle`/`blocks` keys (backward-compatible).
- A pre-change baseline pptx bytes incident is documented in
  `logs/backward-compat-final.txt`; the render/XML/QA diff legs carry the
  proof.
