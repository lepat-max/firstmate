# SOTA template (bundled default base)

`sota-template.pptx` is the skill's default starting package for new branded
decks in the Néosoft/Convivio charte (BidTeam_2024 theme). The patched
layouts are baked in: 32 pt Chillax Semibold title block at the charte
anchor (width 9.76"), 14 pt blue subtitle placeholder, 0.83" grid furniture,
confidentiality footer single-line on the content layouts, no cover form
fields, master footer widened. It carries one example slide per motif
pattern (cover, spine_cards, phase_columns, kicker_columns, kpi_cards,
header_cards, badge_steps, navy_columns, containers, summary, closing) so
`build_sota_deck.py` can host any composition and `build_deck.py` can clone
any motif as a starting point.

`template-manifest.json` is the generation record: pattern -> slide index,
per-slide shape inventory (names/kinds/geometry), layouts, media.

Canonical (regeneratable) location: `~/firstmate/data/pptx-templates/sota-v3/`.
Its `template-source-spec.json` rebuilds the package: run
`scripts/build_sota_deck.py <that spec>` with the spec's `"template"`
pointing at the v3-lineage base deck (exactly 11 pattern hosts) and
`"output"` at the template path; then copy `sota-template.pptx` +
`template-manifest.json` (and the schema + starter spec) here. Keep the
bundled copy and the canonical one in sync — the builders fall back in that
order.
