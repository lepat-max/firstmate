#!/usr/bin/env python3
"""compose_blocks.py — the compositional-primitive engine shared by the builders.

A spec slide may place motif-library primitives individually (the "compose"
slide kind) instead of - or alongside - the named patterns. One block places
ONE primitive with its content params and an optional region hint; the host
builder composes the blocks over a cleared slide exactly like the named
patterns compose over their host.

Block form (JSON):

  {"primitive": "<name>",
   "slot": "top|upper|body|lower|lead|footer|full",   # named region, OR
   "region": {"x", "y", "w", "h"},                    # fractions of the charte
                                                      # grid content box, OR
   "region_in": {"x", "y", "w", "h"},                 # inches
   "cols": n, "col": i, "gutter": g,                  # subdivide the box width
   "rows": m, "row": j,                               # subdivide the box height
   "grid": "<name>", "col": i,                        # named equal_columns grid
   ...primitive params...}

Primitives: the public composers of motifs.py (spine_card, phase_column,
chevron_strip, chevron_band, kpi_card, takeaway_band, takeaway_pill,
numbered_badge, badge_row, container_with_inner_cards, stadium_row,
icon_chip, lead_in, title_and_subtitle, styled_table, chip_flow_row,
chip_flow_connector), the raw text helper
(primitive "text") and the equal_columns layout helper (registers a named
grid that later blocks subdivide into).

The negative rules stay enforced upstream of the QA gates: absent colors
cycle the sequence ladder, chevron_strip still refuses same-fill neighbours,
explicit text sizes below 9 pt are refused at compose time, shapes carry no
effects, no empty-paragraph spacers are invented.
"""
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

from motifs import (SLIDE_W, MARGIN_L, CONTENT_R, CONTENT_W, CONTENT_TOP,
                    GUTTER_COMEX, LADDER, NAVY, BLUE, PALE, RED, PURPLE, INK,
                    PRIMARY, HAIRLINE, BAND, MUTED, SEMIBOLD, BODY, add_text,
                    P, PR, add_shape, equal_columns, spine_card, phase_column,
                    chevron_strip, chevron_band, kpi_card, takeaway_band,
                    takeaway_pill, numbered_badge, badge_row,
                    container_with_inner_cards, stadium_row, icon_chip,
                    lead_in, title_and_subtitle, styled_table, status_bar,
                    gradient_gauge, chip, flow_arrow, hbar,
                    chip_flow_row, chip_flow_connector, CHIP_FLOW_GAP)

# ------------------------------------------------------------- charte grid
# The SOTA content box every region hint maps into: x0..x1 horizontally,
# top..bottom vertically (the title band 0.20-0.70 and the subtitle 0.73-1.08
# sit above `top`, so no block can collide with them through the fraction
# language; the footer band intentionally reaches below `bottom`, where the
# charte places its low takeaway bands).
GRID = {"x0": MARGIN_L, "x1": CONTENT_R, "top": CONTENT_TOP, "bottom": 6.90}

# named slots: (x fraction, y offset in, width fraction, height in) relative
# to the grid box - the vertical rhythm the named patterns use (lead-in strip
# under the subtitle, main body, lower lead-in, band/footer zone).
SLOTS = {
    "top":    (0.0, 0.00, 1.0, 0.35),
    "upper":  (0.0, 0.40, 1.0, 1.90),
    "body":   (0.0, 0.40, 1.0, 3.80),
    "lower":  (0.0, 2.40, 1.0, 1.80),
    "lead":   (0.0, 4.25, 1.0, 0.35),
    "footer": (0.0, 4.65, 1.0, 0.90),
    "band":   (0.0, 4.65, 1.0, 0.90),   # alias of footer
    "full":   (0.0, 0.00, 1.0, 5.40),
}

LADDER4 = [NAVY, BLUE, RED, PURPLE]

NAMED_COLORS = {
    "navy": NAVY, "blue": BLUE, "pale": PALE, "red": RED, "purple": PURPLE,
    "ink": INK, "primary": PRIMARY, "hairline": HAIRLINE, "band": BAND,
    "muted": MUTED, "white": "FFFFFF",
}

ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
         "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}
ANCHOR = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
          "bottom": MSO_ANCHOR.BOTTOM}


class ComposeError(Exception):
    """Fail-loud compose contract violation (unknown primitive/param, bad
    region, missing height...). The builders turn it into an exit message."""


def resolve_color(v, block_index):
    """Named palette color, hex, or 'auto' -> the sequence ladder cycled by
    block index (position in the ladder = position in the process)."""
    if v is None or v == "auto":
        return LADDER4[block_index % 4]
    v = str(v).strip().lower()
    if v in NAMED_COLORS:
        return NAMED_COLORS[v]
    if len(v) == 6 and all(c in "0123456789abcdef" for c in v):
        return v.upper()
    raise ComposeError(
        f"unknown color {v!r} (named: {', '.join(sorted(NAMED_COLORS))} "
        f"'auto', or a 6-digit hex)")


# ----------------------------------------------------------- title helpers
# Moved here verbatim from build_sota_deck so both builders (and the compose
# engine) share one title/subtitle placement: the 2.20 in anchor clears the
# layout watermark (right edge 2.08 in) and matches the exemplar placement.
def _place_ph(ph, left, top, width, height):
    """Write all four geometry values on a placeholder. Writing only some
    of them makes python-pptx create an xfrm whose missing fields default
    to y=0/cy=0, which drops the shape to the slide top - the inherited
    top/height cannot be trusted when the layout ph itself is degenerate."""
    ph.left, ph.top = Inches(left), Inches(top)
    ph.width, ph.height = Inches(width), Inches(height)


def _zero_insets(sh):
    """Zero the text insets (spec G10: padding comes from geometry). Left
    alignment is judged on glyph position - a title placeholder inheriting
    the charte's lIns=36000 next to a zero-inset subtitle textbox shifts
    the glyphs 0.04 in apart even when the boxes share the same left x."""
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0


def place_title(slide, text, color=None):
    t = title_and_subtitle(slide, text, None)
    # title anchor 2.20 in: clears the layout watermark (right edge 2.08 in)
    # and matches the exemplar placement; the title band is 0.20..0.70 (the
    # subtitle sits at 0.73); right edge held at 11.53 so the top-right logo
    # keeps its clearance
    _place_ph(t, 2.20, 0.20, 9.33, 0.50)
    _zero_insets(t)
    if color:
        from pptx.dml.color import RGBColor
        v = str(color).strip().lower()
        hexv = NAMED_COLORS.get(v, color)
        for r in t.text_frame.paragraphs[0].runs:
            r.font.color.rgb = RGBColor.from_string(hexv)
    return t


def _reanchor_empty_subtitle(slide):
    """Title without subtitle: still move the layout's idx-16 placeholder to
    the subtitle anchor (2.20, 0.73) - some layouts carry it at 0.70, where
    the empty ph touches the title band and trips the title-clearance check."""
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == 16:
            _place_ph(ph, 2.20, 0.73, 9.33, 0.35)
            _zero_insets(ph)
            return


def place_subtitle(slide, text):
    """Subtitle: the layout's idx-16 placeholder when present, else an
    identically styled textbox (14 pt brand blue, one line). Left-aligned
    with the title block - same anchor x AND same zero glyph insets."""
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == 16:
            tf = ph.text_frame
            tf.clear()
            r = tf.paragraphs[0].add_run()
            r.text = text
            r.font.size = Pt(14)
            r.font.bold = True
            r.font.color.rgb = _rgb(BLUE)
            tf.word_wrap = False
            _place_ph(ph, 2.20, 0.73, 9.33, 0.35)
            _zero_insets(ph)
            return ph
    return add_text(slide, 2.20, 0.73, 9.33, 0.35,
                    [P(text, size=14, bold=True, color=BLUE, leading=1.0)],
                    name="Sous-titre")


def _rgb(hexstr):
    from pptx.dml.color import RGBColor
    return RGBColor.from_string(hexstr)


def clear_slide(slide, keep_idxs=(0, 15, 16), keep_names=()):
    """Remove every shape except the listed placeholder idxs and named
    shapes (NBSP-normalized)."""
    keep_names = {n.replace("\u00a0", " ") for n in keep_names}
    for sh in list(slide.shapes):
        try:
            if sh.is_placeholder and sh.placeholder_format.idx in keep_idxs:
                continue
        except Exception:
            pass
        if sh.name.replace("\u00a0", " ") in keep_names:
            continue
        sh._element.getparent().remove(sh._element)


# ------------------------------------------------------- region resolution
def resolve_box(b, grid, state):
    """Block region hint -> (x, y, w, h) in inches; h may be None when the
    hint does not fix it (the placer then applies its intrinsic default)."""
    gx0, gx1 = grid["x0"], grid["x1"]
    gt, gb = grid["top"], grid["bottom"]
    gw, gh = gx1 - gx0, gb - gt
    if "region_in" in b:
        r = b["region_in"]
        box = [r["x"], r["y"], r["w"], r.get("h")]
    elif "region" in b:
        r = b["region"]
        box = [gx0 + r.get("x", 0) * gw, gt + r.get("y", 0) * gh,
               r.get("w", 1.0) * gw,
               r.get("h", 1.0) * gh if "h" in r else None]
    else:
        slot = b.get("slot", "body")
        if slot not in SLOTS:
            raise ComposeError(
                f"unknown slot {slot!r} (named: {', '.join(sorted(SLOTS))})")
        dx, dy, dw, dh = SLOTS[slot]
        box = [gx0 + dx * gw, gt + dy, dw * gw, dh]
    if "grid" in b:
        name = b["grid"]
        cols = state["grids"].get(name)
        if cols is None:
            raise ComposeError(
                f"unknown grid {name!r} - declare it first with "
                f'{{"primitive": "equal_columns", "as": {name!r}, ...}}')
        i = b.get("col", 0)
        if not (0 <= i < len(cols)):
            raise ComposeError(
                f"col {i} out of range for grid {name!r} ({len(cols)} columns)")
        x, w = cols[i]
        box[0], box[2] = x, w
    elif "cols" in b and isinstance(b["cols"], int):
        n = b["cols"]
        i = b.get("col", 0)
        if n < 1:
            raise ComposeError("cols must be >= 1")
        if not (0 <= i < n):
            raise ComposeError(f"col {i} out of range for cols={n}")
        gutter = b.get("gutter", GUTTER_COMEX)
        x, w = equal_columns(n, gutter, x0=box[0], total=box[2])[i]
        box[0], box[2] = x, w
    if "rows" in b and isinstance(b["rows"], int):
        m = b["rows"]
        j = b.get("row", 0)
        if m < 1:
            raise ComposeError("rows must be >= 1")
        if not (0 <= j < m):
            raise ComposeError(f"row {j} out of range for rows={m}")
        if box[3] is None:
            raise ComposeError("rows subdivision needs a region height")
        chunk = box[3] / m
        box[1] = box[1] + j * chunk
        box[3] = chunk
    return tuple(box)


def _need_h(primitive, box):
    if box[3] is None or box[3] <= 0:
        raise ComposeError(
            f"primitive {primitive!r} needs a region height "
            f"(slot/region h, rows subdivision, or the primitive's own h param)")


def _no_empty_para(paras, where):
    for p in paras:
        text = "".join(t for t, _ in p["runs"])
        if not text.strip():
            raise ComposeError(
                f"empty paragraph in {where} - padding comes from geometry, "
                f"never from empty-paragraph spacers")


# ------------------------------------------------------- primitive placers
# Each placer: (slide, box, params, ctx, block_index) -> None.
# box = (x, y, w, h) inches; h may be None where the primitive has an
# intrinsic height. Params are validated against PARAMS before dispatch.
def _pl_spine_card(slide, box, p, ctx, i):
    _need_h("spine_card", box)
    title, body = p.get("title", "Titre du message"), p.get("body", "Corps du message.")
    for k, v in (("title", title), ("body", body)):
        if not isinstance(v, str):
            raise ComposeError(
                f"spine_card {k!r} doit etre une chaine (un paragraphe) - "
                f"pour plusieurs lignes, utilisez 'text' ou une liste de blocs; recu: {type(v).__name__}")
    spine_card(slide, box[0], box[1], box[2], box[3],
               p.get("num", f"0{i + 1}"),
               resolve_color(p.get("color"), i),
               title, body)


def _pl_phase_column(slide, box, p, ctx, i):
    _need_h("phase_column", box)
    items = p.get("items", p.get("bullets"))
    phase_column(slide, box[0], box[1], box[2], box[3],
                 resolve_color(p.get("band_color"), i),
                 p.get("band_text", p.get("kicker", f"COLONNE {i + 1}")),
                 band_h=p.get("band_h", 0.68),
                 band_size=p.get("band_size", 12.5),
                 title=p.get("title"),
                 items=items if items is not None else ["Point clé à couvrir"],
                 invert=bool(p.get("invert", False)),
                 item_style=p.get("item_style", "bullet"),
                 body_size=p.get("body_size", 11.5))


def _chevron_colors(p, i):
    labels = p.get("labels")
    n = len(labels)
    colors = p.get("colors")
    if colors is None:
        return [LADDER4[j % 4] for j in range(n)]
    if len(colors) != n:
        raise ComposeError(
            f"chevron colors ({len(colors)}) must match labels ({n})")
    return [resolve_color(c, j) for j, c in enumerate(colors)]


def _pl_chevron_strip(slide, box, p, ctx, i):
    labels = p.get("labels")
    if not labels:
        raise ComposeError("chevron_strip needs labels")
    chevron_strip(slide, box[0], box[1], box[2], labels,
                  _chevron_colors(p, i),
                  h=p.get("h", 0.5), size=p.get("size", 12.5))


def _pl_chevron_band(slide, box, p, ctx, i):
    labels = p.get("labels")
    if not labels:
        raise ComposeError("chevron_band needs labels")
    h = p.get("h", 0.5)
    pad = p.get("pad", 0.17)
    band_h = p.get("band_h") or h + 2 * pad
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, box[0], box[1], box[2],
              band_h, fill=BAND, adj=0.12, name="Bandeau chevrons")
    chevron_strip(slide, box[0] + pad, box[1] + pad, box[2] - 2 * pad,
                  labels, _chevron_colors(p, i), h=h)


def _pl_kpi_card(slide, box, p, ctx, i):
    _need_h("kpi_card", box)
    kpi_card(slide, box[0], box[1], box[2], box[3],
             p.get("value", p.get("numeral", "KPI")),
             p.get("caption", "Légende du chiffre clé."))


def _pl_takeaway_band(slide, box, p, ctx, i):
    h = p.get("h", box[3] if box[3] else 0.85)
    takeaway_band(slide, box[0], box[1], box[2],
                  p.get("lead", "À retenir : "),
                  p.get("body", p.get("rest", "le message en une phrase "
                                              "courte et prouvée.")),
                  h=h, size=p.get("size", 12))


def _pl_takeaway_pill(slide, box, p, ctx, i):
    h = p.get("h", box[3] if box[3] else 0.52)
    takeaway_pill(slide, box[0], box[1], box[2],
                  p.get("text", "Message à retenir en une ligne"),
                  h=h, size=p.get("size", 14),
                  fill=resolve_color(p.get("fill"), i))


def _pl_numbered_badge(slide, box, p, ctx, i):
    cx = p.get("cx", box[0] + box[2] / 2)
    cy = p.get("cy", box[1] + (box[3] or 0.6) / 2)
    numbered_badge(slide, cx, cy, str(p.get("number", p.get("num", i + 1))),
                   d=p.get("d", 0.6),
                   fill=resolve_color(p.get("fill"), i),
                   size=p.get("size", 16))


def _pl_badge_row(slide, box, p, ctx, i):
    items = p.get("items")
    if not items:
        raise ComposeError(
            "badge_row needs items [{num, title, body}] - it renders WHITE "
            "titles on a navy surface (summary-slide anatomy); on white, use "
            "numbered_badge + text blocks")
    rows = [(str(it.get("num", n + 1)), it.get("title", "Message"),
             it.get("body", "Corps du message."))
            for n, it in enumerate(items)]
    badge_row(slide, box[0], box[1], box[2], rows,
              gap=p.get("gap", 0.55),
              title_size=p.get("title_size", 16),
              body_size=p.get("body_size", 12))


def _pl_container(slide, box, p, ctx, i):
    _need_h("container_with_inner_cards", box)
    cards = p.get("cards")
    container_with_inner_cards(
        slide, box[0], box[1], box[2], box[3],
        p.get("heading", "Titre du volet"),
        cards if cards is not None else ["Contenu du volet."],
        tint=resolve_color(p.get("tint", "pale"), 0),
        heading_size=p.get("heading_size", 18),
        chip=bool(p.get("chip", False)))


def _pl_stadium_row(slide, box, p, ctx, i):
    _need_h("stadium_row", box)
    paras = [_text_para(t, "stadium_row") for t in
             (p.get("paras") or ["Texte du pavé stadium."])]
    _no_empty_para(paras, "stadium_row")
    stadium_row(slide, box[0], box[1], box[2], box[3], paras,
                line=resolve_color(p.get("line", "pale"), 0))


def _pl_icon_chip(slide, box, p, ctx, i):
    d = p.get("d", 0.6)
    cx = p.get("cx", box[0] + box[2] / 2)
    cy = p.get("cy", box[1] + (box[3] or d) / 2)
    icons_dir = ctx.get("icons_dir")
    svg = p.get("svg")
    png = p.get("png")
    if p.get("icon"):
        if not icons_dir:
            raise ComposeError(
                "icon_chip: 'icon' needs an icons_dir context (builder "
                "provides it; standalone use passes svg/png paths)")
        svg = svg or f"{icons_dir}/lucide-{p['icon']}-navy.svg"
        png = png or f"{icons_dir}/lucide-{p['icon']}-navy.png"
    if not svg or not png:
        raise ComposeError("icon_chip needs 'icon' (icons_dir lookup) or "
                           "explicit 'svg' + 'png' paths")
    import os
    for path in (svg, png):
        if not os.path.exists(path):
            raise ComposeError(f"icon_chip: file not found: {path}")
    icon_chip(slide, cx, cy, svg, png, d=d, icon=p.get("icon_size", 0.32),
              fill=resolve_color(p.get("fill", "white"), 0))


def _pl_lead_in(slide, box, p, ctx, i):
    lead_in(slide, box[0], box[1], box[2],
            p.get("text", "Phrase lead : le message en une ligne."),
            size=p.get("size", 13))


def _pl_styled_table(slide, box, p, ctx, i):
    headers = p.get("headers")
    rows = p.get("rows")
    if headers is None or rows is None:
        raise ComposeError("styled_table needs headers + rows")
    styled_table(slide, box[0], box[1], box[2], headers, rows,
                 col_w=p.get("col_widths"),
                 header_h=p.get("header_h", 0.44),
                 row_h=p.get("row_h", 0.52), size=p.get("size", 12),
                 status_col=p.get("status_col"))


def _pl_status_bar(slide, box, p, ctx, i):
    level = p.get("level")
    if not level:
        raise ComposeError("status_bar needs a level")
    status_bar(slide, box[0], box[1], box[2], box[3], level,
               label=p.get("label"), size=p.get("size", 10.5))


def _pl_chip(slide, box, p, ctx, i):
    t = p.get("title")
    if not t:
        raise ComposeError("chip needs a title")
    chip(slide, box[0], box[1], box[2], box[3], t, sub=p.get("sub"),
         fill=p.get("fill", PALE), title_size=p.get("title_size", 12.5),
         sub_size=p.get("sub_size", 10.5),
         center=bool(p.get("center", False)))


def _pl_flow_arrow(slide, box, p, ctx, i):
    flow_arrow(slide, box[0], box[1], w=p.get("w"), h=p.get("h"),
               color=p.get("color", MUTED))


def _pl_chip_flow_row(slide, box, p, ctx, i, state=None):
    _need_h("chip_flow_row", box)
    items = p.get("items")
    if not items or not isinstance(items, list):
        raise ComposeError(
            "chip_flow_row needs items [{title, sub?}] in sequence order")
    for n_it, it in enumerate(items):
        if not isinstance(it, dict) or not str(it.get("title", "")).strip():
            raise ComposeError(f"chip_flow_row item {n_it} needs a title")
    boxes = chip_flow_row(slide, box[0], box[1], box[2], box[3], items,
                          gap=p.get("gap", CHIP_FLOW_GAP),
                          widths=p.get("widths"),
                          arrows=bool(p.get("arrows", True)),
                          fill=resolve_color(p.get("fill", "pale"), i),
                          title_size=p.get("title_size", 12.5),
                          sub_size=p.get("sub_size", 10.5),
                          arrow_color=p.get("arrow_color", MUTED),
                          arrow_w=p.get("arrow_w", 0.30))
    name = p.get("as")
    if name:
        state["rows"][name] = {
            "x": box[0], "y": box[1], "w": box[2], "h": box[3],
            "bottom": box[1] + box[3],
            "spans": boxes,
            "centers": [bx + bw / 2.0 for bx, bw in boxes],
        }


def _pl_chip_flow_connector(slide, box, p, ctx, i, state=None):
    fname, tname = p.get("from"), p.get("to")
    if not fname or not tname:
        raise ComposeError(
            'chip_flow_connector needs {"from": "<row>", "chip": <i>, '
            '"to": "<row>"} - both rows placed first as chip_flow_row '
            'blocks with "as" names')
    fr = state["rows"].get(fname)
    tr = state["rows"].get(tname)
    if fr is None:
        raise ComposeError(
            f"chip_flow_connector: unknown from row {fname!r} - place its "
            f'chip_flow_row block (with "as": {fname!r}) first')
    if tr is None:
        raise ComposeError(
            f"chip_flow_connector: unknown to row {tname!r} - place its "
            f'chip_flow_row block (with "as": {tname!r}) first')
    idx = p.get("chip")
    if idx is None or not isinstance(idx, int) or \
            not (0 <= idx < len(fr["centers"])):
        raise ComposeError(
            f"chip_flow_connector: chip index {idx!r} out of range for row "
            f"{fname!r} ({len(fr['centers'])} chips)")
    cx = fr["centers"][idx]
    top, bottom = fr["bottom"], tr["y"]
    if bottom <= top:
        raise ComposeError(
            f"chip_flow_connector: to row {tname!r} (top y {bottom:.2f}\") "
            f"must sit below the from row {fname!r} (bottom y {top:.2f}\")")
    for bx, bw in tr["spans"]:
        if bx - 1e-9 <= cx <= bx + bw + 1e-9:
            break
    else:
        raise ComposeError(
            f"chip_flow_connector: chip center {cx:.2f}\" lands in a gap of "
            f"row {tname!r} - a connector must attach to a chip, not a gap")
    chip_flow_connector(slide, top, bottom, cx,
                        color=p.get("color", MUTED))


def _pl_hbar(slide, box, p, ctx, i):
    for k in ("label", "value", "vmax", "count"):
        if p.get(k) is None:
            raise ComposeError(f"hbar needs {k}")
    hbar(slide, box[0], box[1], box[2], p["label"], p["value"], p["vmax"],
         p["count"], label_w=p.get("label_w", 1.81),
         count_w=p.get("count_w", 0.9), h=p.get("h", 0.17),
         color=p.get("color", BLUE), label_size=p.get("label_size", 10.5))


def _pl_gradient_gauge(slide, box, p, ctx, i):
    pct = p.get("percent")
    if pct is None:
        raise ComposeError("gradient_gauge needs a percent")
    gradient_gauge(slide, box[0], box[1], box[2], box[3], pct,
                   label=p.get("label"), suffix=p.get("suffix", "%"),
                   track=p.get("track", PALE),
                   from_color=p.get("from_color", BLUE),
                   to_color=p.get("to_color", "12B76A"),
                   size=p.get("size", 12))


def _text_para(t, where):
    """JSON para -> add_text para dict. A bare string becomes one run."""
    if isinstance(t, str):
        t = {"text": t}
    text = t.get("text")
    if not text or not str(text).strip():
        raise ComposeError(
            f"empty paragraph in {where} - padding comes from geometry, "
            f"never from empty-paragraph spacers")
    size = t.get("size", 12)
    if size < 9:
        raise ComposeError(
            f"{where}: explicit size {size}pt < 9pt - the minimum label "
            f"size is a hard rule")
    leading = t.get("leading", 1.15)
    if leading > 1.2:
        raise ComposeError(
            f"{where}: leading {leading} > 1.2 - the QA gate caps numeric "
            f"leading at 120 %")
    style = {"size": size, "bold": t.get("bold", False),
             "color": resolve_color(t.get("color", "ink"), 0),
             "font": t.get("font", BODY)}
    if t.get("italic"):
        style["italic"] = True
    align = ALIGN.get(t.get("align", "left"))
    para = {"runs": [(str(text), style)], "align": align,
            "leading": leading, "spc_bef": t.get("spc_bef"),
            "spc_aft": t.get("spc_aft")}
    if t.get("bullet") is False:
        para["bullet"] = False
    elif t.get("bullet") == "dot":
        para["bullet"] = "dot"
    return para


def _pl_text(slide, box, p, ctx, i):
    _need_h("text", box)
    paras = [_text_para(t, "text") for t in
             (p.get("paras") or ["Texte du bloc."])]
    anchor = ANCHOR.get(p.get("anchor", "top"), MSO_ANCHOR.TOP)
    add_text(slide, box[0], box[1], box[2], box[3], paras,
             anchor=anchor, wrap=p.get("wrap", True))


def _pl_equal_columns(slide, box, p, ctx, i, state=None):
    name = p.get("as")
    if not name:
        raise ComposeError(
            'equal_columns registers a named grid: {"primitive": '
            '"equal_columns", "as": "<name>", "n": <n>} - later blocks '
            'reference it with {"grid": "<name>", "col": <i>}')
    n = p.get("n")
    if not n or n < 1:
        raise ComposeError("equal_columns needs n >= 1")
    state["grids"][name] = equal_columns(
        n, p.get("gutter", GUTTER_COMEX), x0=box[0], total=box[2])


def _pl_title_and_subtitle(slide, box, p, ctx, i):
    # handled by compose_slide (slide-level placement); a block may carry it
    return


PLACERS = {
    "spine_card": _pl_spine_card,
    "phase_column": _pl_phase_column,
    "chevron_strip": _pl_chevron_strip,
    "chevron_band": _pl_chevron_band,
    "kpi_card": _pl_kpi_card,
    "takeaway_band": _pl_takeaway_band,
    "takeaway_pill": _pl_takeaway_pill,
    "numbered_badge": _pl_numbered_badge,
    "badge_row": _pl_badge_row,
    "container_with_inner_cards": _pl_container,
    "stadium_row": _pl_stadium_row,
    "icon_chip": _pl_icon_chip,
    "lead_in": _pl_lead_in,
    "title_and_subtitle": _pl_title_and_subtitle,
    "styled_table": _pl_styled_table,
    "status_bar": _pl_status_bar,
    "chip": _pl_chip,
    "flow_arrow": _pl_flow_arrow,
    "chip_flow_row": _pl_chip_flow_row,
    "chip_flow_connector": _pl_chip_flow_connector,
    "hbar": _pl_hbar,
    "gradient_gauge": _pl_gradient_gauge,
    "text": _pl_text,
    "equal_columns": _pl_equal_columns,
}

# block-level keys consumed by the engine (everything else is a primitive param)
BLOCK_KEYS = {"primitive", "slot", "region", "region_in", "cols", "col",
              "rows", "row", "gutter", "grid", "as"}

# params accepted per primitive (fail-loud typo guard)
PARAMS = {
    "spine_card": {"num", "color", "title", "body"},
    "phase_column": {"band_color", "band_text", "kicker", "band_h",
                     "band_size", "title", "items", "bullets", "invert",
                     "item_style", "body_size"},
    "chevron_strip": {"labels", "colors", "h", "size"},
    "chevron_band": {"labels", "colors", "h", "size", "pad", "band_h"},
    "kpi_card": {"value", "numeral", "caption"},
    "takeaway_band": {"lead", "body", "rest", "h", "size"},
    "takeaway_pill": {"text", "h", "size", "fill"},
    "numbered_badge": {"number", "num", "fill", "size", "d", "cx", "cy"},
    "badge_row": {"items", "gap", "title_size", "body_size"},
    "container_with_inner_cards": {"heading", "cards", "tint",
                                   "heading_size", "chip"},
    "stadium_row": {"paras", "line"},
    "icon_chip": {"icon", "svg", "png", "d", "icon_size", "fill", "cx", "cy"},
    "lead_in": {"text", "size"},
    "title_and_subtitle": {"title", "subtitle"},
    "styled_table": {"headers", "rows", "col_widths", "header_h", "row_h",
                     "size", "status_col"},
    "status_bar": {"level", "label", "size"},
    "chip": {"title", "sub", "fill", "title_size", "sub_size", "center"},
    "flow_arrow": {"w", "h", "color"},
    "chip_flow_row": {"items", "gap", "widths", "arrows", "fill",
                      "title_size", "sub_size", "arrow_color", "arrow_w"},
    "chip_flow_connector": {"from", "chip", "to", "color"},
    "hbar": {"label", "value", "vmax", "count", "label_w", "count_w", "h",
             "color", "label_size"},
    "gradient_gauge": {"percent", "label", "suffix", "track", "from_color",
                       "to_color", "size"},
    "text": {"paras", "anchor", "wrap"},
    "equal_columns": {"n", "gutter", "as"},
}


# ----------------------------------------------------------- compose entry
def compose_slide(slide, blocks, ctx, title=None, subtitle=None,
                  title_color=None, grid=None):
    """Compose primitive blocks over a cleared slide. The caller wipes the
    slide and owns the logo/furniture; this function places the optional
    title/subtitle at the charte anchor and then every block in order.
    Returns the list of placed primitive names."""
    g = dict(GRID)
    if grid:
        for k in ("x0", "x1", "top", "bottom"):
            if k in grid:
                g[k] = grid[k]
    state = {"grids": {}, "rows": {}}
    placed = []
    has_title_block = any(b.get("primitive") == "title_and_subtitle"
                          for b in blocks)
    if title and has_title_block:
        raise ComposeError(
            "compose slide carries both a slide-level title and a "
            "title_and_subtitle block - keep one")
    if subtitle and not (title or has_title_block):
        raise ComposeError(
            "compose subtitle without a title - every slide carries a "
            "title (qa_gate)")
    if not (title or has_title_block):
        raise ComposeError(
            "compose slide carries no title - add the slide-level 'title' "
            "(or a title_and_subtitle block); a titleless slide fails the "
            "QA gate")
    if title:
        place_title(slide, title, color=title_color)
    if subtitle:
        place_subtitle(slide, subtitle)
    else:
        _reanchor_empty_subtitle(slide)
    for n, b in enumerate(blocks):
        if not isinstance(b, dict):
            raise ComposeError(f"block {n} is not an object")
        primitive = b.get("primitive")
        if primitive not in PLACERS:
            raise ComposeError(
                f"block {n}: unknown primitive {primitive!r} "
                f"(known: {', '.join(PLACERS)})")
        unknown = set(b) - BLOCK_KEYS - PARAMS[primitive]
        if unknown:
            raise ComposeError(
                f"block {n} ({primitive}): unknown param(s) "
                f"{', '.join(sorted(unknown))} - accepted: "
                f"{', '.join(sorted(PARAMS[primitive] | BLOCK_KEYS))}")
        box = resolve_box(b, g, state)
        if primitive == "equal_columns":
            _pl_equal_columns(slide, box, b, ctx, n, state=state)
        elif primitive == "chip_flow_row":
            _pl_chip_flow_row(slide, box, b, ctx, n, state=state)
        elif primitive == "chip_flow_connector":
            _pl_chip_flow_connector(slide, box, b, ctx, n, state=state)
        else:
            PLACERS[primitive](slide, box, b, ctx, n)
        placed.append(primitive)
    return placed
