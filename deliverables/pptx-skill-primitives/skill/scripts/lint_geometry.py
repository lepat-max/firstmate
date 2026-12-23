#!/usr/bin/env python3
"""lint_geometry.py — geometry lint gate (pre-validate stage).

Executable form of the investigation report's rubric §2.1 section A (+ the
9 pt minimum label size, rubric B2): overlap, off-canvas, content span,
row/column alignment and baseline equality, label sizes, and a text-overflow
control (estimated text height vs the owning shape's bounds, per shape and
per slide). Errors fail the build before validate.py runs; --strict also
fails on warnings.

Usage: lint_geometry.py <deck.pptx> [--baseline other.pptx] [--min-pt 9] [--tol 0.02] [--span 0.50,12.83] [--strict]

Static checks only (no rendering): font sizes resolve through run -> paragraph
-> shape list-style; a label with no explicit size anywhere is assumed to
inherit a compliant default. The text-overflow estimate uses average glyph
widths against the shape's real text insets and paragraph leading — not a
font engine — and reports every estimated overflow as a hard error with the
slide number and shape name.

--baseline <other.pptx> judges a REBUILD: findings the baseline deck also
produces (same slide, same message) are design-inherited and are suppressed,
so only new drift fails the gate.
"""
import math
import re
import sys

try:
    from pptx import Presentation
    from pptx.oxml.ns import qn
    from pptx.util import Emu
except ImportError:
    sys.exit(
        "python-pptx unavailable - run scripts/ensure_venv.sh (SKILL.md Stage 0), "
        "then invoke the pipeline scripts with $PPTX_SKILL_PYTHON"
    )

EMU_IN = 914400.0


def inches(v):
    return Emu(int(v)).inches if v is not None else None


def fmt(v):
    return f"{v:.2f}\"" if v is not None else "?"


class Unit:
    """A top-level shape (groups count as one unit; their labels are still
    size-checked inside)."""
    def __init__(self, shape):
        self.name = shape.name
        self.l, self.t = inches(shape.left), inches(shape.top)
        self.w, self.h = inches(shape.width), inches(shape.height)
        self.prst = None
        try:
            geom = shape._element.spPr.find(qn("a:prstGeom"))
            if geom is not None:
                self.prst = geom.get("prst")
        except AttributeError:
            pass
        self.shape = shape

    @property
    def ok(self):
        return None not in (self.l, self.t, self.w, self.h)

    @property
    def r(self):
        return self.l + self.w

    @property
    def b(self):
        return self.t + self.h

    def contains(self, o, slack):
        return (self.l - slack <= o.l and self.r + slack >= o.r
                and self.t - slack <= o.t and self.b + slack >= o.b)


def iter_units(shapes):
    for sh in shapes:
        yield Unit(sh)  # groups count as one unit; their labels are size-checked inside


def effective_size(paragraph, run, txBody):
    """Resolve run font size in pt: run rPr -> paragraph defRPr -> shape lstStyle."""
    if run.font.size is not None:
        return run.font.size.pt
    if paragraph.font.size is not None:
        return paragraph.font.size.pt
    lst = txBody.find(qn("a:lstStyle"))
    if lst is not None:
        lvl1 = lst.find(qn("a:lvl1pPr"))
        if lvl1 is not None:
            defRPr = lvl1.find(qn("a:defRPr"))
            if defRPr is not None and defRPr.get("sz"):
                return int(defRPr.get("sz")) / 100.0
    return None


def title_block_bbox(slide):
    """Effective title-block bbox in inches: the slide's title placeholder
    (idx 0) or a `Titre…` text shape, with degenerate slide geometry (h/w = 0)
    resolved through the layout's own title placeholder."""
    E = 914400.0
    tshape = None
    for sh in slide.shapes:
        try:
            if sh.is_placeholder and sh.placeholder_format.idx == 0:
                tshape = sh
                break
        except Exception:
            continue
    if tshape is None:
        for sh in slide.shapes:
            if sh.has_text_frame and sh.name.strip().startswith("Titre"):
                tshape = sh
                break
    if tshape is None:
        return None
    l, t, w, h = tshape.left, tshape.top, tshape.width, tshape.height
    if l is None or not w or not h:
        for ph in slide.slide_layout.placeholders:
            try:
                if ph.placeholder_format.idx != 0:
                    continue
            except Exception:
                continue
            if l is None:
                l = ph.left
            if t is None:
                t = ph.top
            if not w:
                w = ph.width
            if not h:
                h = ph.height
    if l is None or not w or not h:
        # the layout layer itself can carry degenerate placeholder geometry
        # (this charte's layouts do); fall back to the charte title band
        # (top 0.20, height 0.50, subtitle at 0.73) so the title-clearance,
        # watermark and subtitle-alignment checks stay live
        if l is None:
            l = int(2.20 * E)
        if t is None:
            t = int(0.20 * E)
        if not w:
            w = int(9.33 * E)
        if not h:
            h = int(0.50 * E)
    return (l / E, t / E, (l + w) / E, (t + h) / E, tshape)


def lint_slide(idx, slide, o, findings):
    units = [u for u in iter_units(slide.shapes) if u.ok]
    slack = o["tol"]

    # A1 overlap: strict intersection, containment (either way) exempt; a
    # "kissing" sliver (depth <= 0.08" in a dimension, template-inherited)
    # warns instead of failing; the chevron-band interlock (chevron/homePlate
    # pairs overlapping by the notch, < 0.2") is by design
    for i, a in enumerate(units):
        for b in units[i + 1:]:
            if not (a.l < b.r and b.l < a.r and a.t < b.b and b.t < a.b):
                continue
            if a.contains(b, slack) or b.contains(a, slack):
                continue
            ox = min(a.r, b.r) - max(a.l, b.l)
            oy = min(a.b, b.b) - max(a.t, b.t)
            if (a.prst in ("chevron", "homePlate") and b.prst in ("chevron", "homePlate")
                    and ox < 0.2):
                continue
            sev = "WARN" if min(ox, oy) <= 0.08 else "ERROR"
            findings.append((idx, sev,
                             f"overlap {a.name!r} x {b.name!r} "
                             f"({ox:.2f}\" x {oy:.2f}\")"))

    # A5 title-block clearance: the title must not intersect any horizontal
    # element - rules/separators, bands, subtitle lines, logo zone. The
    # resolved title bbox (layout inheritance for degenerate placeholders)
    # vs every other slide shape; full-bleed backgrounds exempt. Strict
    # intersection errors - a title touching a band/subtitle/logo is the
    # wrapped-title collision class seen in the v2 rebuild.
    tb = title_block_bbox(slide)
    if tb is not None:
        tl, tt, tr, tbn, tshape = tb
        for u in units:
            # python-pptx proxies are rebuilt per iteration: compare the
            # underlying XML element, not proxy identity
            if u.shape._element is tshape._element:
                continue
            if u.w >= 0.9 * o["slide_w"] and u.h >= 0.9 * o["slide_h"]:
                continue  # full-bleed background sits under the title
            # a degenerate (h=0) text-bearing box still renders its text
            # line - compare against its effective extent
            ub = u.b
            try:
                if u.h < 0.05 and u.shape.has_text_frame \
                        and u.shape.text_frame.text.strip():
                    ub = u.t + 0.28
            except Exception:
                pass
            if tl < u.r and u.l < tr and tt < ub and u.t < tbn:
                findings.append((idx, "ERROR",
                                 f"title block {tshape.name!r} intersects "
                                 f"{u.name!r} (l={fmt(u.l)} t={fmt(u.t)} "
                                 f"r={fmt(u.r)} b={fmt(u.b)}) - the title must "
                                 f"clear bands, rules, subtitles and the logo zone"))
        # layout furniture is a no-go zone for the title block - notably the
        # rotated-'S' watermark freeform on the content layouts (bbox right
        # edge 2.08 in); the exemplar placement starts the title right of it
        for sh in slide.slide_layout.shapes:
            try:
                if sh.is_placeholder:
                    continue
            except Exception:
                continue
            if sh.left is None or not sh.width or not sh.height:
                continue
            ll, lt = sh.left / 914400.0, sh.top / 914400.0
            lr, lb = ll + sh.width / 914400.0, lt + sh.height / 914400.0
            if ll < tr and tl < lr and tt < lb and lt < tbn:
                findings.append((idx, "ERROR",
                                 f"title block {tshape.name!r} overlaps layout "
                                 f"furniture {sh.name!r} (l={ll:.2f}\" t={lt:.2f}\" "
                                 f"r={lr:.2f}\" b={lb:.2f}\") - the title must "
                                 f"clear the layout watermark zone"))

        # subtitle left-alignment: the content-slide subtitle (the motif
        # library's "Sous-titre" textbox or the layout's idx-16 subtitle
        # placeholder) shares the title block's left anchor - judged on
        # GLYPH position (box left + effective left inset), because a
        # placeholder inheriting the charte's lIns=36000 next to a
        # zero-inset textbox shifts its glyphs 0.04 in even when the boxes
        # share the same left x
        def eff_lins(sh):
            bp = sh.text_frame._txBody.find(qn("a:bodyPr"))
            if bp is not None and bp.get("lIns") is not None:
                return int(bp.get("lIns")) / 914400.0
            if sh.is_placeholder:
                try:
                    idx = sh.placeholder_format.idx
                    for lph in slide.slide_layout.placeholders:
                        if lph.placeholder_format.idx == idx:
                            bp2 = lph.text_frame._txBody.find(qn("a:bodyPr"))
                            if bp2 is not None and bp2.get("lIns") is not None:
                                return int(bp2.get("lIns")) / 914400.0
                except Exception:
                    pass
            return 91440 / 914400.0  # OOXML default inset

        tgl = tl + eff_lins(tshape)
        for u in units:
            try:
                is_sub = (u.name == "Sous-titre"
                          or (u.shape.is_placeholder
                              and u.shape.placeholder_format.idx == 16))
            except Exception:
                continue
            if not is_sub:
                continue
            if u.l is None:
                continue
            sgl = u.l + eff_lins(u.shape)
            if abs(sgl - tgl) > o["tol"]:
                findings.append((idx, "ERROR",
                                 f"subtitle {u.name!r} glyph left x {fmt(sgl)} "
                                 f"is not aligned with the title glyphs "
                                 f"({fmt(tgl)}) - the subtitle shares the "
                                 f"title's left anchor"))

    # step-boundary crispness: two sizable shapes that interlock or touch
    # horizontally with the SAME solid fill blur the step/sequence boundary
    # (a chevron run cycling one colour, flush same-fill step cards).
    # Exempt: full containment (the square-off/overlay pattern), vertical
    # stacking (band-on-body, banded table rows - those overlap across the
    # full width, outside the horizontal interlock window), and non-solid
    # fills. Chevron interlock overlap is <= the 0.18 in notch cap.
    def solid_fill(sh):
        try:
            sf = sh._element.spPr.find(qn("a:solidFill"))
        except AttributeError:
            return None
        if sf is None:
            return None
        srgb = sf.find(qn("a:srgbClr"))
        return srgb.get("val").upper() if srgb is not None else None

    sized = [u for u in units if u.ok and u.w >= 0.4 and u.h >= 0.2]
    for ia in range(len(sized)):
        for ib in range(ia + 1, len(sized)):
            ua, ub = sized[ia], sized[ib]
            fa, fb = solid_fill(ua.shape), solid_fill(ub.shape)
            if not fa or fa != fb:
                continue
            if ua.contains(ub, 0.02) or ub.contains(ua, 0.02):
                continue  # square-off/overlay pattern
            v_ov = min(ua.b, ub.b) - max(ua.t, ub.t)
            if v_ov <= 0.5 * min(ua.h, ub.h):
                continue  # not step-neighbours (stacked rows/bands)
            h_ov = min(ua.r, ub.r) - max(ua.l, ub.l)
            gap = max(ua.l, ub.l) - min(ua.r, ub.r)
            if (h_ov > -0.005 and h_ov <= 0.26) or 0 < gap <= 0.06:
                findings.append((idx, "ERROR",
                                 f"same-fill neighbours {ua.name!r} x "
                                 f"{ub.name!r} (fill #{fa}) touch or "
                                 f"interlock with no crisp boundary - cycle "
                                 f"the sequence ladder or add a gutter"))

    # A1 off-canvas + content span (bleed is a design choice the template may
    # make on purpose - render review judges it; overlap stays the hard error)
    for u in units:
        full_bleed = u.w >= 0.8 * o["slide_w"] or u.h >= 0.8 * o["slide_h"]
        tiny = u.w < 0.7 and u.h < 0.5
        thin_band = u.h < 0.35
        if u.l < -0.02 or u.t < -0.02 or u.r > o["slide_w"] + 0.02 or u.b > o["slide_h"] + 0.02:
            findings.append((idx, "WARN",
                             f"off-canvas {u.name!r} l={fmt(u.l)} t={fmt(u.t)} "
                             f"r={fmt(u.r)} b={fmt(u.b)}"))
        elif not (full_bleed or tiny or thin_band) and \
                (u.l < o["span"][0] - 0.02 or u.r > o["span"][1] + 0.02):
            findings.append((idx, "WARN",
                             f"outside content span {u.name!r} l={fmt(u.l)} r={fmt(u.r)} "
                             f"(span {o['span'][0]:.2f}\"..{o['span'][1]:.2f}\")"))

    # A2/A4 rows: cluster by top; check heights, gaps and baselines.
    # Only sizable content shapes: tiny pastilles/icons and thin bands are
    # template furniture whose pairwise distances are design, not drift.
    # Shapes contained in a bigger shape (a card's inner text box) are not
    # row/column elements of their own - they would interleave the sibling
    # cluster and report the card's own padding as unequal gaps.
    def contained_ids(us):
        inner = set()
        for i, a in enumerate(us):
            for b in us:
                if b is a:
                    continue
                # strictly bigger container only: identical-bbox pairs
                # (a status bar and its centered label) keep their row
                if b.contains(a, 0.02) and not a.contains(b, 0.02):
                    inner.add(i)
                    break
        return inner

    inner = contained_ids(units)
    sizable = [u for i, u in enumerate(units)
               if i not in inner and u.w >= 1.0 and u.h >= 0.35]
    rows = cluster(sizable, key=lambda u: u.t, tol=0.05, min_size=3)
    for row in rows:
        row = sorted(row, key=lambda u: u.l)
        if max(u.h for u in row) - min(u.h for u in row) > slack:
            findings.append((idx, "WARN",
                             f"row heights differ: " + ", ".join(f"{u.name!r} {fmt(u.h)}" for u in row)))
        gaps = [row[i + 1].l - row[i].r for i in range(len(row) - 1)]
        if gaps and max(gaps) - min(gaps) > slack:
            findings.append((idx, "WARN",
                             f"row gaps unequal ({', '.join(f'{g:.2f}' for g in gaps)}): "
                             + ", ".join(u.name for u in row)))
        if max(u.b for u in row) - min(u.b for u in row) > slack:
            findings.append((idx, "WARN",
                             f"row baselines differ: " + ", ".join(f"{u.name!r} b={fmt(u.b)}" for u in row)))

    # A2 columns: cluster by left; check widths
    cols = cluster(sizable, key=lambda u: u.l, tol=0.05, min_size=3)
    for col in cols:
        col = sorted(col, key=lambda u: u.t)
        if max(u.w for u in col) - min(u.w for u in col) > slack:
            findings.append((idx, "WARN",
                             f"column widths differ: " + ", ".join(f"{u.name!r} {fmt(u.w)}" for u in col)))

    # B2 minimum label size + A3 text overflow (general visual control):
    # every text frame is measured against the shape that visually owns it —
    # estimated text height at its font sizes (line count from the shape's
    # real text insets, per-paragraph leading and spacing) vs shape height,
    # per shape and per slide; table cells are judged per cell against their
    # row height. A frame carrying any inherited (unknown) run size is
    # exempt — the estimate is only defined for explicit sizes.
    for u in units:
        for name, tf, wrap_w, bound_h in _frames_with_bounds(u.shape):
            paras = _visible_paras(tf)
            for text, sizes, _p in paras:
                if any(s is not None and s < o["min_pt"] for s in sizes):
                    bad = min(s for s in sizes if s is not None)
                    findings.append((idx, "ERROR",
                                     f"label {bad:.1f}pt < {o['min_pt']:.1f}pt in {name!r} "
                                     f"({text[:40]!r})"))
            est = _frame_est_height(paras, tf, wrap_w)
            if est is not None and bound_h and est > bound_h + OVERFLOW_TOL:
                findings.append((idx, "ERROR",
                                 f"text overflow {name!r} (estimated "
                                 f"{est:.2f}\" in {fmt(bound_h)})"))


def cluster(units, key, tol, min_size):
    groups = []
    for u in sorted(units, key=key):
        v = key(u)
        for g in groups:
            if abs(v - key(g[0])) <= tol:
                g.append(u)
                break
        else:
            groups.append([u])
    return [g for g in groups if len(g) >= min_size]


# ------------------------------------------------- text-overflow control
AVG_GLYPH_EM = 0.48    # average glyph width in em for mixed-case Latin text
OVERFLOW_TOL = 0.04    # rendering noise slack on the estimate (inches)
DEFAULT_INSET_IN = 0.1  # OOXML default text inset per side (91440 EMU)


def _body_insets(tf):
    """(left, right) text insets in inches from the frame's bodyPr, falling
    back to the OOXML default where the attribute is inherited."""
    bp = tf._txBody.find(qn("a:bodyPr"))

    def inset(key):
        if bp is not None and bp.get(key) is not None:
            return int(bp.get(key)) / 914400.0
        return DEFAULT_INSET_IN

    return inset("lIns"), inset("rIns")


def _frames_with_bounds(shape):
    """(name, text_frame, wrap_w, bound_h) for every text-bearing leaf:
    plain and grouped shapes carry their own bbox (wrap width = shape width
    minus the frame's real text insets), table cells carry their column /
    row bounds. Groups are descended into; their labels are still
    size-checked inside."""
    st = shape.shape_type
    if st is not None and str(st).startswith("GROUP"):
        for child in shape.shapes:
            yield from _frames_with_bounds(child)
        return
    if getattr(shape, "has_table", False) and shape.has_table:
        tbl = shape.table
        for ri, row in enumerate(tbl.rows):
            rh = row.height.inches if row.height is not None else None
            for ci, cell in enumerate(row.cells):
                cw = tbl.columns[ci].width
                cw = cw.inches if cw is not None else None
                if cw is not None:
                    cw -= (cell.margin_left.inches
                           if cell.margin_left is not None else DEFAULT_INSET_IN)
                    cw -= (cell.margin_right.inches
                           if cell.margin_right is not None else DEFAULT_INSET_IN)
                yield (f"{shape.name} (row {ri + 1} col {ci + 1})",
                       cell.text_frame, cw, rh)
        return
    if shape.has_text_frame:
        w = shape.width.inches if shape.width is not None else None
        h = shape.height.inches if shape.height is not None else None
        lins, rins = _body_insets(shape.text_frame)
        wrap_w = (w - lins - rins) if w is not None else None
        yield (shape.name, shape.text_frame, wrap_w, h)


def _visible_paras(tf):
    """[(text, sizes, paragraph)] for a text frame; sizes resolve through
    run -> paragraph -> shape list-style (None where inherited)."""
    out = []
    for p in tf.paragraphs:
        text = "".join(r.text for r in p.runs)
        if not text.strip():
            continue
        sizes = [effective_size(p, r, tf._txBody)
                 for r in p.runs if r.text.strip()]
        out.append((text, sizes, p))
    return out


def _frame_est_height(paras, tf, wrap_w):
    """Estimated rendered text height in inches for one text frame, or None
    when any visible run inherits its size (the estimate is defined only for
    explicit sizes). Line count comes from the wrap width, each paragraph's
    leading (multiple, exact Length, or the 1.2 single-spacing default) and
    its space before/after."""
    est = 0.0
    no_wrap = tf.word_wrap is False
    for text, sizes, p in paras:
        if not sizes or any(s is None for s in sizes):
            return None
        size = max(sizes)
        if no_wrap or wrap_w is None or wrap_w <= 0.05:
            nlines = 1
        else:
            line_w = len(text) * AVG_GLYPH_EM * size / 72.0
            nlines = max(1, math.ceil(line_w / wrap_w))
        ls = p.line_spacing
        if isinstance(ls, float) and ls > 0:
            line_h = size * ls
        elif ls is not None:
            try:
                line_h = float(ls.pt)
            except AttributeError:
                line_h = size * 1.2
        else:
            line_h = size * 1.2
        est += nlines * line_h / 72.0
        for attr in ("space_before", "space_after"):
            v = getattr(p, attr, None)
            if v is not None:
                est += v.pt / 72.0
    return est


def collect(prs, o):
    findings = []
    for idx, slide in enumerate(prs.slides, start=1):
        lint_slide(idx, slide, o, findings)
    return findings


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    path = args[0]

    def opt(flag, default, cast=str):
        if flag in args:
            return cast(args[args.index(flag) + 1])
        return default

    o = {
        "min_pt": opt("--min-pt", 9.0, float),
        "tol": opt("--tol", 0.02, float),
        "span": opt("--span", (0.50, 12.92),
                    lambda s: tuple(float(v) for v in s.split(","))),
    }
    strict = "--strict" in args

    prs = Presentation(path)
    o["slide_w"], o["slide_h"] = inches(prs.slide_width), inches(prs.slide_height)
    findings = collect(prs, o)

    baseline_path = opt("--baseline", None)
    inherited = set()
    if baseline_path:
        base = Presentation(baseline_path)
        if len(list(base.slides)) != len(list(prs.slides)):
            print(f"WARN: baseline has {len(list(base.slides))} slides vs "
                  f"{len(list(prs.slides))} - inherited-findings suppression skipped")
        else:
            inherited = set(collect(base, o))
            findings = [f for f in findings if f not in inherited]
            print(f"baseline {baseline_path}: {len(inherited)} inherited findings suppressed")

    errors = [f for f in findings if f[1] == "ERROR"]
    warns = [f for f in findings if f[1] == "WARN"]
    for idx, sev, msg in findings:
        print(f"slide {idx}: {sev}: {msg}")
    if errors or (strict and warns):
        print(f"LINT FAIL: {len(errors)} errors, {len(warns)} warnings "
              f"(min label {o['min_pt']:.1f}pt, tol {o['tol']}, span "
              f"{o['span'][0]:.2f}\"..{o['span'][1]:.2f}\")")
        sys.exit(1)
    print(f"LINT PASS: 0 errors, {len(warns)} warnings "
          f"(min label {o['min_pt']:.1f}pt, tol {o['tol']})")


if __name__ == "__main__":
    main()
