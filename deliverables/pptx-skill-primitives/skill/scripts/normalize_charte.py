#!/usr/bin/env python3
"""normalize_charte.py — lift a deck built from a raw charte source to the
SOTA bar, so it can pass the QA suite (lint_geometry + qa_gate).

Decks built from harvested packs / raw template packages inherit the
SOURCE's deviations (measured and recorded by harvest_motifs.py into
`source_deviations`): titles below the 32 pt scale, title placeholders on
the charte's 1.77 in anchor intersecting the rotated-'S' watermark freeform,
subtitles not sharing the title's left anchor, charte glyphs shifted by
non-zero insets, leadings above 120 %. This script applies the skill's own
charte corrections ON THE BUILT DECK (never on the read-only source
corpus):

1. every layout: title placeholder defRPr sz below 3200 -> 3200 (the
   layout-chain patch; never per-run overrides), and zero text insets on
   the idx-0/idx-16 placeholder (padding comes from geometry);
2. every slide carrying a title placeholder (idx 0): re-anchor it to the
   SOTA title band (2.20 in left - clear of the 2.08 in watermark right
   edge - width 9.33, top 0.20, height 0.50) with zero insets; the same for
   the idx-16 subtitle (same left anchor, top 0.73, height 0.35);
3. --fix-leading: numeric line_spacing above 1.2 -> 1.15 (qa_gate errors on
   > 1.2; the charte's airy 110-120 % band is the ceiling);
4. report-only: sub-0.9 in raster pictures (qa_gate's vector-icon rule -
   replace with an on-charte svgBlip SVG where a source exists) and shapes
   outside the slide bounds (design decisions the render review judges).

Every change is printed. Usage:

  normalize_charte.py <deck.pptx> [--out <path>] [--title-x 2.20]
                      [--fix-leading]
"""
import os
import sys

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.oxml.ns import qn
except ImportError:
    sys.exit(
        "normalize_charte.py: python-pptx unavailable - run under the "
        'pinned venv: PPTX_SKILL_PYTHON="$(scripts/ensure_venv.sh)" '
        '"$PPTX_SKILL_PYTHON" scripts/normalize_charte.py <deck.pptx>'
    )

TITLE_PT = 32.0
MAX_LEADING = 1.2
ICON_MAX_IN = 0.9
SVGBLIP_URI = "{96DA5880-2A38-4D8A-BC5D-AB6E9DDE1FB2}"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def zero_insets(sh):
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0


def normalize_layouts(prs, report):
    for m in prs.slide_masters:
        for lay in m.slide_layouts:
            for ph in lay.placeholders:
                try:
                    idx = ph.placeholder_format.idx
                except Exception:
                    continue
                if idx not in (0, 16):
                    continue
                zero_insets(ph)
                report.append(
                    f"layout {lay.name!r}: zeroed insets on ph idx {idx}")
                if idx != 0:
                    continue
                szs = ph._element.findall(f".//{{{A_NS}}}defRPr[@sz]")
                for el in szs:
                    pt = int(el.get("sz")) / 100.0
                    if pt < TITLE_PT:
                        el.set("sz", str(int(TITLE_PT * 100)))
                        report.append(
                            f"layout {lay.name!r}: title defRPr "
                            f"{pt:g}pt -> 32pt (layout-chain patch)")


def normalize_slides(prs, title_x, fix_leading, report):
    raster, offcanvas = [], []
    sw, sh_ = prs.slide_width, prs.slide_height
    for i, slide in enumerate(prs.slides):
        for sh in slide.shapes:
            try:
                is_ph = sh.is_placeholder
                ph_idx = sh.placeholder_format.idx if is_ph else None
            except Exception:
                is_ph, ph_idx = False, None
            if is_ph and ph_idx == 0:
                sh.left, sh.top = Inches(title_x), Inches(0.20)
                sh.width, sh.height = Inches(9.33), Inches(0.50)
                zero_insets(sh)
                report.append(
                    f"slide {i}: title ph re-anchored to x={title_x} "
                    f"(watermark clearance) + zero insets")
            elif is_ph and ph_idx == 16:
                sh.left, sh.top = Inches(title_x), Inches(0.73)
                sh.width, sh.height = Inches(9.33), Inches(0.35)
                zero_insets(sh)
                report.append(
                    f"slide {i}: subtitle ph aligned on the title "
                    f"anchor x={title_x} + zero insets")
            elif not is_ph and sh.has_text_frame:
                # charte subtitle TEXTBOXES (the source's "TextBox 3"-style
                # slide subtitles) sit in the title band - they share the
                # title's anchor like the idx-16 placeholders do
                top = Emu_in(sh.top) if sh.top is not None else 0
                width = Emu_in(sh.width) if sh.width is not None else 0
                if 0.55 <= top <= 1.15 and width >= 6.0:
                    sh.left, sh.top = Inches(title_x), Inches(0.73)
                    sh.width, sh.height = Inches(9.33), Inches(0.35)
                    zero_insets(sh)
                    report.append(
                        f"slide {i}: subtitle textbox {sh.name!r} aligned "
                        f"on the title anchor x={title_x} + zero insets")
            if fix_leading and sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    ls = para.line_spacing
                    if isinstance(ls, float) and ls > MAX_LEADING:
                        para.line_spacing = 1.15
                        report.append(
                            f"slide {i}: leading {ls:g} -> 1.15 in "
                            f"{sh.name!r}")
            try:
                st = str(sh.shape_type)
            except Exception:
                st = ""
            if "PICTURE" in st:
                w = Emu_in(sh.width)
                h = Emu_in(sh.height)
                if max(w, h) < ICON_MAX_IN:
                    blip = sh._element.blipFill.find(qn("a:blip"))
                    ext = blip.find(qn("a:extLst")) if blip is not None \
                        else None
                    svg = ext is not None and any(
                        e.get("uri") == SVGBLIP_URI for e in ext)
                    if not svg:
                        raster.append(f"slide {i}: {sh.name!r} "
                                      f"({w:.2f}x{h:.2f} in)")
            l, t = sh.left, sh.top
            if l is not None and (l < 0 or t < 0 or l + sh.width > sw
                                  or t + sh.height > sh_):
                offcanvas.append(
                    f"slide {i}: {sh.name!r} "
                    f"(l={Emu_in(l):.2f} t={Emu_in(t):.2f} "
                    f"r={Emu_in(l + sh.width):.2f} "
                    f"b={Emu_in(t + sh.height):.2f})")
    return raster, offcanvas


def Emu_in(v):
    from pptx.util import Emu
    return Emu(int(v)).inches if v is not None else 0.0


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    deck = args[0]

    def opt(flag, default=None):
        return args[args.index(flag) + 1] if flag in args else default

    out = opt("--out") or os.path.splitext(deck)[0] + "-normalized" \
        + os.path.splitext(deck)[1]
    title_x = float(opt("--title-x", 2.20))
    fix_leading = "--fix-leading" in args

    prs = Presentation(deck)
    report = []
    normalize_layouts(prs, report)
    raster, offcanvas = normalize_slides(prs, title_x, fix_leading, report)

    for line in report:
        print("normalized:", line)
    if raster:
        print(f"REVIEW raster icons below {ICON_MAX_IN} in (qa_gate refuses "
              f"them; replace with an on-charte svgBlip SVG):")
        for r in raster:
            print("  -", r)
    if offcanvas:
        print(f"REVIEW shapes outside the slide bounds (design decisions "
              f"the render review judges):")
        for o in offcanvas:
            print("  -", o)
    print(f"changes: {len(report)} -> {out}")
    prs.save(out)
    Presentation(out)  # reopen check
    print("reopen OK")


if __name__ == "__main__":
    main()
