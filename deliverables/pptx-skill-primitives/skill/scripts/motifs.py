#!/usr/bin/env python3
"""motifs.py — parametric motif builders for the Neosoft SOTA design language.

Implements the rebuild-plan §5.2 motif library on top of python-pptx, emitting
native shapes only (no raster diagrams, no raster icons — icons embed as
svgBlip with a PNG fallback, the same pairing PowerPoint itself saves).

Design-language constants come from the SOTA exemplar study (report §2):
grid MARGIN_L=0.83 / MARGIN_R≈0.95, gutters 0.17 (comex) and 0.30 (neosoft),
sequence ladder navy→blue→pale→red→purple, comex companion palette for large
surfaces and body text, typography scale §2.3, leading 110–120 % (airy) or
90–100 % (dense), spcBef 5–6 pt, no empty-paragraph spacing, no effects.
"""
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

# ---------------------------------------------------------------- grid
SLIDE_W = 13.333
SLIDE_H = 7.5
MARGIN_L = 0.83
MARGIN_R = 0.95
CONTENT_R = SLIDE_W - MARGIN_R      # 12.383
CONTENT_W = CONTENT_R - MARGIN_L    # 11.553
CONTENT_TOP = 1.5
GUTTER_COMEX = 0.17
GUTTER_NEOSOFT = 0.30
TITLE_X, TITLE_Y = 2.20, 0.20
SUB_Y = 0.73

# ------------------------------------------------------------- palette
# sequence ladder (position in the ladder = position in the process)
LADDER = ["051742", "0055FF", "CCDEFF", "FF5252", "664FFF"]
NAVY = "051742"
BLUE = "0055FF"
PALE = "CCDEFF"
RED = "FF5252"
PURPLE = "664FFF"
# comex companion set (SOTA spec §2.2) for large surfaces / body text
INK = "17233B"        # body text on white
PRIMARY = "2F6FED"    # refined primary blue (KPI numerals)
HAIRLINE = "DCE4F0"   # card borders
BAND = "E8EFFB"       # takeaway band fill
MUTED = "B8C4D8"      # muted text on navy
ZEBRA = "EEF3FA"

SEMIBOLD = "Chillax Semibold"
BODY = "Chillax"


def _rgb(hexstr):
    return RGBColor.from_string(hexstr)


def inches(v):
    return Inches(v)


# --------------------------------------------------------- text helper
def add_text(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, wrap=True,
             name="Texte"):
    """paras: list of dicts {runs:[(text, {size, bold, color, font, italic})],
    align, leading, spc_bef, spc_aft, bullet}"""
    box = slide.shapes.add_textbox(inches(x), inches(y), inches(w), inches(h))
    box.name = name
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    # zero insets: padding comes from geometry (spec G10)
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    first = True
    for para in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        if para.get("align"):
            p.alignment = para["align"]
        if para.get("leading"):
            p.line_spacing = para["leading"]
        if para.get("spc_bef"):
            p.space_before = Pt(para["spc_bef"])
        if para.get("spc_aft"):
            p.space_after = Pt(para["spc_aft"])
        if para.get("bullet") is False:
            pPr = p._p.get_or_add_pPr()
            etree.SubElement(pPr, qn("a:buNone"))
        elif para.get("bullet") == "dot":
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", "128016")
            pPr.set("indent", "-128016")
            buFont = etree.SubElement(pPr, qn("a:buFont"))
            buFont.set("typeface", "Arial")
            buChar = etree.SubElement(pPr, qn("a:buChar"))
            buChar.set("char", "\u00b7")
        for text, style in para["runs"]:
            r = p.add_run()
            r.text = text
            f = r.font
            if style.get("size"):
                f.size = Pt(style["size"])
            if style.get("bold") is not None:
                f.bold = style["bold"]
            if style.get("color"):
                f.color.rgb = _rgb(style["color"])
            if style.get("font"):
                f.name = style["font"]
    return box


def P(text, size=12, bold=False, color=INK, font=BODY, align=None,
      leading=1.15, spc_bef=None, spc_aft=None):
    """single-run paragraph shorthand"""
    return {"runs": [(text, {"size": size, "bold": bold, "color": color,
                             "font": font})],
            "align": align, "leading": leading, "spc_bef": spc_bef,
            "spc_aft": spc_aft}


def PR(runs, align=None, leading=1.15, spc_bef=None, spc_aft=None):
    """multi-run paragraph shorthand: runs = [(text, style), ...]"""
    return {"runs": runs, "align": align, "leading": leading,
            "spc_bef": spc_bef, "spc_aft": spc_aft}


# ------------------------------------------------------- shape helpers
def add_shape(slide, shape_type, x, y, w, h, fill=None, line=None,
              line_w=0.75, adj=None, name="Forme", shadow_off=True):
    sh = slide.shapes.add_shape(shape_type, inches(x), inches(y),
                                inches(w), inches(h))
    sh.name = name
    if adj is not None:
        try:
            sh.adjustments[0] = adj
        except Exception:
            pass
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = _rgb(fill)
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = _rgb(line)
        sh.line.width = Pt(line_w)
    if shadow_off:
        sh.shadow.inherit = False
    # kill the default centered text frame content
    sh.text_frame.paragraphs[0].text = ""
    return sh


def equal_columns(n, gutter=GUTTER_COMEX, x0=MARGIN_L, total=CONTENT_W):
    w = (total - (n - 1) * gutter) / n
    return [(x0 + i * (w + gutter), w) for i in range(n)]


# ------------------------------------------------------------ motifs
def spine_card(slide, x, y, w, h, number, color, title, body):
    """Numbered spine card (comex S2): white rounded card + solid color spine
    0.6 in wide full height (square right edge via same-fill overlay), white
    number centered in the spine; inner padding 0.2 in."""
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
              fill="FFFFFF", line=HAIRLINE, line_w=1.0, adj=0.045,
              name=f"Carte {number}")
    spine_w = 0.6
    spine = add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, spine_w, h,
                      fill=color, adj=0.15, name=f"Tranche {number}")
    # square off the spine's right corners (contained in the spine -> lint-exempt)
    add_shape(slide, MSO_SHAPE.RECTANGLE, x + spine_w / 2, y, spine_w / 2, h,
              fill=color, name=f"Tranche {number} carr\u00e9")
    # number on its own textbox ABOVE the square-off overlay (same fill would
    # hide any digit rendered inside the spine shape's own text frame)
    add_text(slide, x, y, spine_w, h,
             [P(number, size=17, bold=True, color="FFFFFF", font=SEMIBOLD,
                align=PP_ALIGN.CENTER, leading=1.0)],
             anchor=MSO_ANCHOR.MIDDLE, name=f"Num\u00e9ro {number}")
    tx = x + spine_w + 0.2
    tw = w - spine_w - 0.4
    add_text(slide, tx, y + 0.22, tw, 0.4,
             [P(title, size=17, bold=True, color=NAVY, font=SEMIBOLD,
                leading=1.0)], name=f"Titre carte {number}")
    add_text(slide, tx, y + 0.72, tw, h - 0.94,
             [P(body, size=12, color=INK, leading=1.18)],
             name=f"Corps carte {number}")


def phase_column(slide, x, y, w, h, band_color, band_text, band_h=0.68,
                 band_size=12.5, title=None, items=None, invert=False,
                 item_style="bullet", body_size=11.5):
    """Column card with colored header band (comex S3/S4/S6/S8).

    band_text shows in the band (a caps kicker at 12.5-13 pt, or the card
    title at 15 pt); title (optional) opens the body; items are bullets
    (item_style="bullet") or plain paragraphs ("plain"). invert flips the
    body to solid navy with light text (emphasis by inversion).
    """
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
              fill=(NAVY if invert else "FFFFFF"),
              line=(None if invert else HAIRLINE), line_w=1.0, adj=0.03,
              name="Colonne corps")
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, band_h,
              fill=band_color, adj=0.10, name="Colonne bandeau")
    add_text(slide, x + 0.2, y, w - 0.4, band_h,
             [P(band_text, size=band_size, bold=True, color="FFFFFF",
                font=SEMIBOLD, leading=1.05)],
             anchor=MSO_ANCHOR.MIDDLE, name="Colonne bandeau texte")
    ty = y + band_h + 0.16
    paras = []
    if title:
        paras.append(P(title, size=16, bold=True,
                       color=("FFFFFF" if invert else NAVY), font=SEMIBOLD,
                       leading=1.02, spc_aft=4))
    for i, it in enumerate(items or []):
        if item_style == "bullet":
            paras.append({"runs": [(it, {"size": body_size,
                                         "color": (PALE if invert else INK),
                                         "font": BODY})],
                          "leading": 1.12,
                          "spc_bef": 5 if (i or title) else None,
                          "bullet": "dot"})
        else:
            paras.append(P(it, size=body_size,
                           color=(PALE if invert else INK), leading=1.15,
                           spc_bef=6 if (i or title) else None))
    add_text(slide, x + 0.2, ty, w - 0.4, h - band_h - 0.3, paras,
             name="Colonne contenu")


def chevron_strip(slide, x, y, w, labels, colors, h=0.5, size=12.5,
                  name="Chevron"):
    """Native chevron auto-shapes, chained with the notch overlap; colored by
    the accent ladder. Returns list of shapes."""
    n = len(labels)
    adj = min(0.35, 0.18 / h)   # notch capped at 0.18" (lint chevron interlock)
    for i in range(1, n):
        if colors[i] == colors[i - 1]:
            raise ValueError(
                f"chevron_strip: adjacent chevrons {i - 1}/{i} share the "
                f"same fill - step boundaries must stay crisp (cycle the "
                f"sequence ladder so neighbours differ)")
    notch = h * adj
    cw = (w + (n - 1) * notch) / n
    shapes = []
    for i, (lab, col) in enumerate(zip(labels, colors)):
        cx = x + i * (cw - notch)
        sh = add_shape(slide, MSO_SHAPE.CHEVRON, cx, y, cw, h, fill=col,
                       adj=adj, name=f"{name} {i}")
        tf = sh.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.02)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        pa = tf.paragraphs[0]
        pa.alignment = PP_ALIGN.CENTER
        pa.line_spacing = 0.95
        r = pa.add_run()
        r.text = lab
        r.font.size = Pt(size)
        r.font.bold = True
        r.font.name = SEMIBOLD
        r.font.color.rgb = _rgb("FFFFFF")
        shapes.append(sh)
    return shapes


def chevron_band(slide, x, y, w, labels, colors, pad=0.17, h=0.5,
                 band_h=None):
    """Chevron strip sitting on a pale rounded band with padding (comex S3)."""
    band_h = band_h or h + 2 * pad
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, band_h, fill=BAND,
              adj=0.12, name="Bandeau chevrons")
    chevron_strip(slide, x + pad, y + pad, w - 2 * pad, labels, colors, h=h)


def kpi_card(slide, x, y, w, h, numeral, caption):
    """KPI stat card (comex S5): white hairline card, 24 pt bold blue numeral,
    caption below."""
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill="FFFFFF",
              line=HAIRLINE, line_w=1.0, adj=0.06, name="Carte KPI")
    add_text(slide, x + 0.25, y + 0.28, w - 0.5, 0.55,
             [P(numeral, size=24, bold=True, color=PRIMARY, font=SEMIBOLD,
                leading=1.0)], name="KPI valeur")
    add_text(slide, x + 0.25, y + 0.95, w - 0.5, h - 1.2,
             [P(caption, size=11.5, color=INK, leading=1.15)],
             name="KPI légende")


def takeaway_band(slide, x, y, w, lead, rest, h=0.85, size=12):
    """Full-width tinted band, bold lead-in + regular rest (comex)."""
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=BAND,
              adj=0.10, name="Bandeau à retenir")
    add_text(slide, x + 0.3, y + 0.14, w - 0.6, h - 0.28,
             [PR([(lead, {"size": size, "bold": True, "color": NAVY,
                          "font": SEMIBOLD}),
                  (rest, {"size": size, "bold": False, "color": INK,
                          "font": BODY})],
                 leading=1.15)],
             anchor=MSO_ANCHOR.MIDDLE, name="Texte à retenir")


def takeaway_pill(slide, x, y, w, text, h=0.52, size=14, fill=BLUE):
    """Centered brand-blue/navy stadium pill, white bold text (neosoft)."""
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill,
              adj=0.5, name="Pilule à retenir")
    add_text(slide, x + 0.4, y, w - 0.8, h,
             [P(text, size=size, bold=True, color="FFFFFF", font=SEMIBOLD,
                align=PP_ALIGN.CENTER, leading=1.0)],
             anchor=MSO_ANCHOR.MIDDLE, name="Texte pilule")


def numbered_badge(slide, cx, cy, number, d=0.6, fill=BLUE, size=16):
    """0.6 in rounded square (adj≈18000) or pill, colored fill, white number.
    cx, cy = center."""
    x, y = cx - d / 2, cy - d / 2
    sh = add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, d, d, fill=fill,
                   adj=0.18, name=f"Pastille {number}")
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pa = tf.paragraphs[0]
    pa.alignment = PP_ALIGN.CENTER
    r = pa.add_run()
    r.text = number
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = SEMIBOLD
    r.font.color.rgb = _rgb("FFFFFF")
    return sh


def badge_row(slide, x, y, w, items, gap=0.55, title_size=16, body_size=12):
    """Summary rows: numbered blue badge + bold white title + one-line muted
    body (comex S9 summary slide). items = [(number, title, body), ...].
    Returns the y below the last row."""
    cy = y
    for number, title, body in items:
        numbered_badge(slide, x + 0.3, cy + 0.3, number)
        add_text(slide, x + 0.85, cy, w - 0.85, 0.35,
                 [P(title, size=title_size, bold=True, color="FFFFFF",
                    font=SEMIBOLD, leading=1.0)], name="Badge titre")
        add_text(slide, x + 0.85, cy + 0.42, w - 0.85, 0.6,
                 [P(body, size=body_size, color=MUTED, leading=1.15)],
                 name="Badge corps")
        cy += gap + 0.62
    return cy


def container_with_inner_cards(slide, x, y, w, h, heading, cards, tint=PALE,
                               heading_size=18, chip=False):
    """Tinted container + stacked white inner cards (neosoft S4/S7/S12/S16).
    chip=True reserves head room for an icon chip centered inside the top
    edge (fully contained, neosoft S14 style)."""
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=tint,
              adj=0.055, name=f"Conteneur {heading[:20]}")
    head_y = y + (0.80 if chip else 0.28)
    add_text(slide, x + 0.25, head_y, w - 0.5, 0.62,
             [P(heading, size=heading_size, bold=True, color=NAVY,
                font=SEMIBOLD, align=PP_ALIGN.CENTER, leading=1.0)],
             name=f"Titre conteneur {heading[:20]}")
    # inner cards: equal heights filling below the heading
    top = y + (1.52 if chip else 0.85)
    bottom = y + h - 0.25
    gap = 0.15
    ch = (bottom - top - gap * (len(cards) - 1)) / len(cards)
    cw = w - 0.5
    for i, card in enumerate(cards):
        cy = top + i * (ch + gap)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.25, cy, cw, ch,
                  fill="FFFFFF", adj=0.10, name=f"Carte interne {i + 1}")
        # text box = the full card height, middle-anchored: the card is the
        # visual bound the QA overflow check judges the text against
        # (vertical padding comes from the centering, spec G10)
        add_text(slide, x + 0.42, cy, cw - 0.34, ch,
                 [P(card, size=11.5, color=INK, align=PP_ALIGN.CENTER,
                    leading=1.1)],
                 anchor=MSO_ANCHOR.MIDDLE, name=f"Texte carte interne {i + 1}")


# ------------------------------------------------- status bars & gauges
# Level -> fill color for status chips/bars (accent-free charte hues).
STATUS_COLORS = {
    "realise": "45B583",        # soft green — done, functional
    "simule": "FFBE55",         # soft amber — local stand-in
    "simplifie": "FFBE55",      # soft amber — reduced scope, functional
    "partiel": "FF9E5E",        # soft orange — base done, finish pending
    "non realise": "FF7B7B",    # soft red — not in the demo perimeter
    "non-realise": "FF7B7B",
    "en cours": "6C8FF0",       # soft blue — in progress
}


def status_color(level):
    """Normalized level label -> charte hex color (None if unknown)."""
    key = (level or "").strip().lower()
    for accent in ("é", "è", "ê", "à", "ù"):
        key = key.replace(accent, "e")
    return STATUS_COLORS.get(key)


def status_bar(slide, x, y, w, h, level, label=None, size=10.5):
    """Colored rounded status bar with the level label in white bold.

    `level` is a STATUS_COLORS key (accent/case-insensitive, e.g. "Réalisé").
    The fill comes from status_color; unknown levels fall back to navy.
    """
    color = status_color(level) or NAVY
    text = label if label is not None else level
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=color,
              adj=0.5, name=f"Status {text}")
    add_text(slide, x, y, w, h,
             [P(text, size=size, bold=True, color="FFFFFF",
                align=PP_ALIGN.CENTER)],
             anchor=MSO_ANCHOR.MIDDLE, name=f"Status {text} label")


def gradient_gauge(slide, x, y, w, h, percent, label=None, suffix="%",
                   track=PALE, from_color=BLUE, to_color="45B583",
                   size=12):
    """Horizontal gradient gauge rendering a percentage 0-100.

    Pale rounded track; the filled portion carries a left-to-right gradient
    from `from_color` to `to_color`; the percentage reads at the right of the
    track (or the explicit `label`). `percent` may be an int/float or a
    numeric string; values are clamped to 0..100.
    """
    try:
        pct = max(0.0, min(100.0, float(str(percent).replace("%", "").strip())))
    except (TypeError, ValueError):
        pct = 0.0
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=track,
              adj=0.5, name="Gauge track")
    if pct > 0:
        fw = max(w * pct / 100.0, h)  # keep the pill's rounded ends renderable
        bar = add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, fw, h,
                        name="Gauge fill")
        bar.fill.gradient()
        stops = bar.fill.gradient_stops
        stops[0].color.rgb = _rgb(from_color)
        stops[1].color.rgb = _rgb(to_color)
        try:
            bar.fill.gradient_angle = 0.0  # left -> right
        except Exception:
            pass
    text = label if label is not None else f"{pct:g}{suffix}"
    add_text(slide, x, y + h + 0.02, w, 0.30,
             [P(text, size=size, bold=True, color=INK,
                align=PP_ALIGN.RIGHT)],
             name="Gauge label")


def chip(slide, x, y, w, h, title, sub=None, fill=PALE, title_size=12.5,
         sub_size=10.5, center=False):
    """Rounded pale chip with a bold navy title (and optional sub line) —
    the source-deck service/integration card look. center=True anchors the
    title+sub block on the chip's vertical middle (the flow-row look);
    the default keeps the legacy top-leaning layout."""
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill,
              adj=min(0.14, 0.09 / max(h, 0.01)), name=f"Chip {title}")
    if sub:
        if center:
            add_text(slide, x + 0.12, y, w - 0.24, h,
                     [P(title, size=title_size, bold=True, color=NAVY,
                        leading=1.0),
                      P(sub, size=sub_size, color=INK, leading=1.05)],
                     anchor=MSO_ANCHOR.MIDDLE, name=f"Chip {title} texte")
        else:
            add_text(slide, x + 0.12, y + h * 0.14, w - 0.24, h * 0.86,
                     [P(title, size=title_size, bold=True, color=NAVY,
                        leading=1.0),
                      P(sub, size=sub_size, color=INK, leading=1.05)],
                     name=f"Chip {title} texte")
    else:
        add_text(slide, x + 0.12, y, w - 0.24, h,
                 [P(title, size=title_size, bold=True, color=NAVY,
                    align=PP_ALIGN.CENTER, leading=1.0)],
                 anchor=MSO_ANCHOR.MIDDLE, name=f"Chip {title} texte")


def flow_arrow(slide, x, y, w=None, h=None, color=MUTED):
    """Thin straight flow arrow: right-pointing when `w` is given,
    down-pointing when `h` is given (source-deck connector look)."""
    if h is None:
        add_shape(slide, MSO_SHAPE.RIGHT_ARROW, x, y, w or 0.3, 0.12,
                  fill=color, name="Flèche flux")
    else:
        add_shape(slide, MSO_SHAPE.DOWN_ARROW, x, y, 0.12, h,
                  fill=color, name="Flèche flux")


# ------------------------------------------------------- chip flow rows
# The chip-sequence contract (rendering + QA): a sequence row is ONE line of
# chips separated by exact, equal arrow gaps; each arrow is horizontally
# centered in its gap and vertically centered on the chip height and never
# overlaps a shape. Hand-placing flow_arrows next to chips cannot keep that
# contract (the arrow size is fixed while the region fractions drift), so the
# layout lives here and the geometry is computed once, from chip boxes.
CHIP_FLOW_GAP = 0.42             # default chip-to-chip gap (arrow + margins)
CHIP_FLOW_ARROW_W = 0.30         # right-arrow width inside a gap
CHIP_FLOW_ARROW_H = 0.12         # arrow shaft height (right and down alike)
CHIP_FLOW_CLEAR = 0.04           # min arrow-to-chip clearance inside a gap
CHIP_FLOW_CONNECT_MARGIN = 0.06  # fixed clearance above/below a down connector


def chip_flow_row(slide, x, y, w, h, items, gap=CHIP_FLOW_GAP, widths=None,
                  arrows=True, fill=PALE, title_size=12.5, sub_size=10.5,
                  arrow_color=MUTED, arrow_w=CHIP_FLOW_ARROW_W):
    """One line of chips with the sequence-arrow contract built in.

    items = ordered [{"title", "sub"?}, ...]; chips are laid out left to
    right on ONE line, separated by exact, equal `gap`s, each gap carrying a
    right-pointing arrow horizontally centered in the gap and vertically
    centered on the chip height (arrows=False lays out the same rhythm
    without arrow shapes — the target row of vertical connectors).
    widths = relative width weights (default: equal shares of the row minus
    the fixed gaps). Raises ValueError when a gap could not hold its arrow
    clear of both chips, so a bad input stops at build time. Returns the
    chip boxes [(left, width), ...] so a chip_flow_connector can attach at
    a chip's horizontal center.
    """
    n = len(items)
    if n < 1:
        raise ValueError("chip_flow_row needs at least one item")
    if arrows and n < 2:
        raise ValueError("chip_flow_row with arrows needs at least 2 items")
    min_gap = arrow_w + 2 * CHIP_FLOW_CLEAR
    if gap < min_gap:
        raise ValueError(
            f"chip_flow_row: gap {gap:.2f}\" cannot hold a {arrow_w:.2f}\" "
            f"arrow clear of both chips (need >= {min_gap:.2f}\") - a "
            f"sequence row's arrows must never overlap a chip")
    weights = list(widths) if widths is not None else [1.0] * n
    if len(weights) != n:
        raise ValueError(
            f"chip_flow_row: widths ({len(weights)}) must match items ({n})")
    if any(wt <= 0 for wt in weights):
        raise ValueError("chip_flow_row: widths must be positive weights")
    span = w - (n - 1) * gap
    if span <= 0:
        raise ValueError(
            f"chip_flow_row: row width {w:.2f}\" cannot hold {n} chips "
            f"with {n - 1} gaps of {gap:.2f}\"")
    boxes = []
    cx = x
    for i, it in enumerate(items):
        title = str(it.get("title", "")).strip() if isinstance(it, dict) else ""
        if not title:
            raise ValueError(f"chip_flow_row item {i} needs a title")
        cw = span * weights[i] / sum(weights)
        chip(slide, cx, y, cw, h, title, sub=it.get("sub"), fill=fill,
             title_size=title_size, sub_size=sub_size, center=True)
        boxes.append((cx, cw))
        cx += cw + gap
    if arrows:
        for i in range(n - 1):
            gx = boxes[i][0] + boxes[i][1]
            ax = gx + (gap - arrow_w) / 2.0
            ay = y + (h - CHIP_FLOW_ARROW_H) / 2.0
            add_shape(slide, MSO_SHAPE.RIGHT_ARROW, ax, ay, arrow_w,
                      CHIP_FLOW_ARROW_H, fill=arrow_color,
                      name=f"Flèche flux {i + 1}")
    return boxes


def chip_flow_connector(slide, top, bottom, cx, color=MUTED, w=0.12,
                        margin=CHIP_FLOW_CONNECT_MARGIN):
    """Down arrow attached between two rows at a chip's horizontal center:
    the arrow top sits `margin` below the upper row's bottom edge and the
    arrow bottom `margin` above the lower row's top edge, so it can never
    touch either shape. `top`/`bottom` = the upper row's bottom y and the
    lower row's top y (inches); `cx` = the from-chip's horizontal center.
    Raises ValueError when the vertical gap cannot hold the connector."""
    h = bottom - top - 2 * margin
    if h < CHIP_FLOW_ARROW_H:
        raise ValueError(
            f"chip_flow_connector: vertical gap {bottom - top:.2f}\" cannot "
            f"hold a connector with {margin:.2f}\" margins on both sides "
            f"(need >= {2 * margin + CHIP_FLOW_ARROW_H:.2f}\")")
    add_shape(slide, MSO_SHAPE.DOWN_ARROW, cx - w / 2.0, top + margin, w, h,
              fill=color, name="Flèche connexion")


def hbar(slide, x, y, w, label, value, vmax, count, label_w=1.81,
         count_w=0.9, h=0.17, color=BLUE, label_size=10.5):
    """Palette-colored horizontal bar of a breakdown: bold label left,
    bar scaled value/vmax, count right (source 'répartition' look)."""
    add_text(slide, x, y - 0.03, label_w, h + 0.06,
             [P(label, size=label_size, bold=True, color=INK, leading=1.0)],
             anchor=MSO_ANCHOR.MIDDLE, name=f"Barre {label} libellé")
    bw = max((w - label_w - count_w - 0.1) * (value / vmax if vmax else 0),
             0.08)
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x + label_w, y, bw, h,
              fill=color, adj=0.5, name=f"Barre {label}")
    add_text(slide, x + w - count_w, y - 0.03, count_w, h + 0.06,
             [P(str(count), size=label_size, bold=True, color=INK,
                align=PP_ALIGN.RIGHT, leading=1.0)],
             anchor=MSO_ANCHOR.MIDDLE, name=f"Barre {label} valeur")


def stadium_row(slide, x, y, w, h, text_paras, line=PALE):
    """Full-width outlined stadium (pill) container with text (neosoft S17/18)."""
    add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=None,
              line=line, line_w=1.0, adj=0.5, name="Stadium")
    add_text(slide, x + 0.55, y + 0.22, w - 1.1, h - 0.44, text_paras,
             anchor=MSO_ANCHOR.MIDDLE, name="Texte stadium")


# ------------------------------------------------------------ table
_NO_STYLE_NO_GRID = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"


def _styled_cell(cell, text, size, bold, color, fill, font):
    cell.fill.solid()
    cell.fill.fore_color.rgb = _rgb(fill)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = cell.margin_right = Inches(0.12)
    cell.margin_top = cell.margin_bottom = Inches(0.04)
    tf = cell.text_frame
    tf.word_wrap = True
    pa = tf.paragraphs[0]
    pa.line_spacing = 1.0
    r = pa.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = font
    r.font.color.rgb = _rgb(color)


def styled_table(slide, x, y, w, headers, rows, col_w=None, header_h=0.44,
                 row_h=0.52, size=12, name="Tableau", status_col=None):
    """Charte-styled native table: navy header row (white semibold), white /
    band-tinted alternating rows, first column bold — banded like the
    exemplar tables, not gridded. col_w = optional per-column widths in
    inches (default: equal). status_col = optional column index rendered as
    colored status bars (fill from status_color, white bold centered text —
    the "Attendu vs réalisé" look). Returns the graphic frame."""
    n_rows, n_cols = len(rows) + 1, len(headers)
    gf = slide.shapes.add_table(n_rows, n_cols, inches(x), inches(y),
                                inches(w),
                                inches(header_h + row_h * len(rows)))
    gf.name = name
    tbl = gf.table
    tbl.first_row = False
    tbl.horz_banding = False
    # theme "no style, no grid": structure comes from the fills only
    sid = tbl._tbl.tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = tbl._tbl.tblPr.makeelement(qn("a:tableStyleId"), {})
        tbl._tbl.tblPr.append(sid)
    sid.text = _NO_STYLE_NO_GRID
    if col_w:
        for i, cw in enumerate(col_w):
            tbl.columns[i].width = inches(cw)
    else:
        for i in range(n_cols):
            tbl.columns[i].width = inches(w / n_cols)
    tbl.rows[0].height = inches(header_h)
    for r in range(1, n_rows):
        tbl.rows[r].height = inches(row_h)
    for j, text in enumerate(headers):
        _styled_cell(tbl.cell(0, j), text, size, True, "FFFFFF", NAVY,
                     SEMIBOLD)
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            if status_col is not None and j == status_col:
                cell_color = status_color(text) or NAVY
                _styled_cell(tbl.cell(i + 1, j), text, size - 0.5, True,
                             "FFFFFF", cell_color, SEMIBOLD)
                tbl.cell(i + 1, j).text_frame.paragraphs[0].alignment = \
                    PP_ALIGN.CENTER
            else:
                _styled_cell(tbl.cell(i + 1, j), text, size, j == 0, INK,
                             "FFFFFF" if i % 2 == 0 else BAND, BODY)
    return gf


def icon_chip(slide, cx, cy, svg_path, png_path, d=0.6, icon=0.32,
              fill="FFFFFF"):
    """0.6 in white circle chip with a 0.32 in SVG line pictogram (Lucide),
    embedded as native svgBlip with PNG fallback. cx, cy = chip center."""
    from pptx.opc.package import Part, PackURI
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    chip = add_shape(slide, MSO_SHAPE.OVAL, cx - d / 2, cy - d / 2, d, d,
                     fill=fill, line=HAIRLINE, line_w=0.75, name="Pastille icône")
    pic = slide.shapes.add_picture(png_path, inches(cx - icon / 2),
                                   inches(cy - icon / 2), inches(icon),
                                   inches(icon))
    pic.name = "Icône"
    pic.shadow.inherit = False
    # svgBlip extension on the picture's blip
    svg_blob = open(svg_path, "rb").read()
    package = slide.part.package
    used = {str(p.partname) for p in package.iter_parts()}
    i = 1
    while f"/ppt/media/imageS{i}.svg" in used:
        i += 1
    partname = PackURI(f"/ppt/media/imageS{i}.svg")
    svg_part = Part(partname, "image/svg+xml", package, svg_blob)
    rId_svg = slide.part.relate_to(svg_part, RT.IMAGE)
    blip = pic._element.blipFill.find(qn("a:blip"))
    extLst = etree.SubElement(blip, qn("a:extLst"))
    ext = etree.SubElement(extLst, qn("a:ext"))
    ext.set("uri", "{96DA5880-2A38-4D8A-BC5D-AB6E9DDE1FB2}")
    asvg = etree.SubElement(
        ext, "{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip")
    asvg.set(qn("r:embed"), rId_svg)
    return chip


def lead_in(slide, x, y, w, text, size=13):
    """Bold navy lead-in line (grid-anchored, replaces free-form accent bars)."""
    add_text(slide, x, y, w, 0.32,
             [P(text, size=size, bold=True, color=NAVY, font=SEMIBOLD,
                leading=1.0)], name="Phrase lead")


def title_and_subtitle(slide, title_text, subtitle_text, subtitle_is_ph=False):
    """Set the inherited title placeholder text (32 pt via fixed layout) and
    the subtitle line under it (14 pt brand blue)."""
    title = None
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == 0:
            title = ph
            break
    tf = title.text_frame
    tf.clear()
    # wipe extra paragraphs beyond the first
    for extra in list(tf.paragraphs[1:]):
        extra._p.getparent().remove(extra._p)
    r = tf.paragraphs[0].add_run()
    r.text = title_text
    return title
