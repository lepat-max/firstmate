---
name: neo-lavish
description: >-
  Present any Markdown report or structured data as a compact Lavish review board in the Neosoft visual charte.
  Use when the captain invokes /neo-lavish, says "lavish review <report/path>", asks to lavish a report, or asks for a Neosoft-styled Lavish board.
user-invocable: true
metadata:
  internal: true
---

# neo-lavish

Turn a Markdown report or structured data into a single-file HTML review board that follows the Neosoft charte, then open it in Lavish for the captain's feedback.
The portable charte owner is `assets/board-template.html`, referenced by relative path from this skill's own directory.
The template carries the two Chillax `@font-face` base64 OTF embeds (weights 400 and 600-800) plus the full charte CSS, so a board renders offline with no network font fetch.
Never read or depend on a home's gitignored `data/style-neo-example.html`; the template in this skill is the portable owner of the charte.

## Building the board

1. Read the target report or data.
2. Copy `assets/board-template.html` to a scratch location - a temp directory or the task's output directory - and fill the copy in; never link the template file itself into the board and never write the board into a tracked project tree.
3. Choose the layout shape that fits the content: a plan reads as an ordered `.flow` of node cards, a comparison as two `.compare` columns, a table or criteria set as a grid of node cards, and an input or decision ask as a `.detail` decision panel with choices.
4. For compact boards with parallel steps, use the multi-column variants the template ships - `.flow.cols` (2-up) and `.flow.cols3` (3-up), row-major plain card grids with no arrow connectors - and keep the single-column `.flow` for a genuine ordered flow, where its down-arrow connectors mark progression through the sequence.
5. Fill the board with the report's content using the charte component classes already present in the template, and drop or add cards so the board carries exactly the report's content.
6. Keep the layout compact: the template's compact paddings are the default, so prefer multi-column grids and the minimum vertical footprint that stays readable.
4. Fill the board with the report's content using the charte component classes already present in the template, and drop or add cards so the board carries exactly the report's content.
5. Keep the layout compact: prefer multi-column grids and the minimum vertical footprint that stays readable.

## Charte rules

- Copy every design token and pattern from `assets/board-template.html`; its `:root` block owns the exact CSS variables - `--navy`, `--blue`, `--blue-bg`, `--purple`, `--purple-bg`, `--line`, `--muted`, `--paper`, `--bg` - and never hardcode other hex values.
- Do not use the Lavish-recommended Tailwind/DaisyUI default styling; the Neosoft charte replaces it entirely.
- Node and step cards are white with a 1px `--line` border, a 4px colored left border (blue for human, purple for AI), and a 12px radius.
- Arrow connectors are drawn ONLY between steps of a genuine ordered flow - a sequence with direction and progression - and never as decoration. For non-flow content - side-by-side options, unordered lists, comparisons, dashboards, reference grids - draw no arrows at all: use the plain multi-column grid or card layout (`.flow.cols` / `.flow.cols3` render arrow-free).
- Role kickers are uppercase, letter-spaced, and 10px.
- The active step carries the ring shadow plus lift (`.node.current`).
- The decision/detail panel is navy with white text, `#ccdeff` and `#c9c1ff` headings, and translucent choice buttons.
- Toolbar buttons are white, 9px/16px padded, with a `--line` border; the primary variant is navy-filled.
- Legend dots are blue for human and purple for AI.
- Interactive cards lift on hover.
- Keep the responsive breakpoints at 1000px and 700px, the `prefers-reduced-motion` kill-switch, and the print styles from the template intact.
- `--red` (#ff5252) is the alert/error color: use it for error and reject pills and tiles (`.pill.error`, `.node.error`), never as decoration.
- An optional navy `.banner` header pattern carries the NEOSOFT wordmark plus an uppercase charte tag above the board.
- Match status calls to the palette: `.pill.ok` for passes and approvals, `.pill.warning` for caveats and risks, `.pill.error` for failures and rejects, `.pill.info` for neutral context; the pill colors live in the template's delta layer.

## Serving and feedback

- Serve the filled board with `lavish-axi <html-file>`.
- Arm the feedback path exactly as your harness's own rules require, so the captain's annotations and choices return through the ordinary supervision channel.
- Relay the captain's decisions faithfully; a board is not done until its feedback path is armed and the decisions are relayed.
- After the board is filled, run a smoke check before serving it for review: open a lavish session, confirm the board renders and the fonts load offline, and end the session with `lavish-axi end`; never leave a lavish session running.
