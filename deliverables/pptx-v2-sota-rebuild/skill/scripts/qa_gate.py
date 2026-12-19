#!/usr/bin/env python3
"""qa_gate.py — SOTA QA gate (mandatory pre-delivery stage, with lint_geometry).

Executable form of the §5.2 QA assertions promoted from the v3 rebuild
(data/pptx-v2-sota-rebuild/report.md). A deck failing this gate is NOT
delivered — fix the geometry or copy and rebuild.

Usage: qa_gate.py <deck.pptx>

Checks (all hard errors, exit 1):
1. bounds          — no shape bbox outside the slide; exemption: picture shapes
                     on slide 1 may bleed horizontally (the exemplar cover
                     pattern) while staying vertically inside.
2. double bullets  — no `• •` / `··` nested-bullet artifacts in any text frame.
3. leading         — no paragraph with numeric line_spacing > 1.2 (120 %).
4. min font        — no run with an explicit size < 9 pt (inherited sizes are
                     lint_geometry's <9pt check on resolved labels).
5. title present   — every slide carries a non-empty title placeholder
                     (idx 0 / type title) or a text shape named `Titre…`.
"""
import sys

try:
    from pptx import Presentation
    from pptx.util import Emu
except ImportError:
    sys.exit(
        "qa_gate.py: python-pptx unavailable — run under the pinned venv: "
        'PPTX_SKILL_PYTHON="$(scripts/ensure_venv.sh)" '
        '"$PPTX_SKILL_PYTHON" scripts/qa_gate.py <deck.pptx>'
    )

MAX_LEADING = 1.2
MIN_FONT_PT = 9.0


def _has_title(slide):
    for ph in slide.placeholders:
        try:
            fmt = ph.placeholder_format
        except Exception:
            continue
        if fmt.idx == 0 or (fmt.type is not None and "TITLE" in str(fmt.type)):
            if ph.has_text_frame and ph.text_frame.text.strip():
                return True
    for sh in slide.shapes:
        if sh.has_text_frame and sh.name.strip().startswith("Titre"):
            if sh.text_frame.text.strip():
                return True
    return False


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    prs = Presentation(sys.argv[1])
    sw, sh = prs.slide_width, prs.slide_height
    errs = []

    for i, slide in enumerate(prs.slides, 1):
        for shape in slide.shapes:
            name = shape.name
            try:
                l, t, w, h = shape.left, shape.top, shape.width, shape.height
            except Exception:
                continue
            if l is None:
                continue
            is_cover_pic = (i == 1 and shape.shape_type is not None
                            and "PICTURE" in str(shape.shape_type))
            if is_cover_pic:
                if t < 0 or t + h > sh:
                    errs.append(f"slide {i}: picture '{name}' bleeds vertically "
                                f"off the cover")
            else:
                if l < 0 or t < 0 or l + w > sw or t + h > sh:
                    errs.append(f"slide {i}: '{name}' bbox outside slide bounds "
                                f"(l={Emu(l).inches:.2f} t={Emu(t).inches:.2f} "
                                f"r={Emu(l + w).inches:.2f} b={Emu(t + h).inches:.2f})")

        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            txt = shape.text_frame.text
            if "• •" in txt or "··" in txt:
                errs.append(f"slide {i}: double-bullet artifact in '{name}'")
            for para in shape.text_frame.paragraphs:
                ls = para.line_spacing
                if isinstance(ls, float) and ls > MAX_LEADING:
                    errs.append(f"slide {i}: leading {ls:.2f} > 1.2 in '{name}'")
                for run in para.runs:
                    if run.font.size is not None and \
                            run.font.size.pt < MIN_FONT_PT:
                        errs.append(f"slide {i}: font {run.font.size.pt:g}pt "
                                    f"< {MIN_FONT_PT:g}pt in '{name}'")

        if not _has_title(slide):
            errs.append(f"slide {i}: no title (placeholder idx 0 or 'Titre…' shape)")

    if errs:
        print(f"QA GATE FAIL: {len(errs)} error(s)")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print(f"QA GATE PASS: {len(prs.slides._sldIdLst)} slides — "
          f"bounds, bullets, leading<={MAX_LEADING}, font>={MIN_FONT_PT:g}pt, titles")


if __name__ == "__main__":
    main()
