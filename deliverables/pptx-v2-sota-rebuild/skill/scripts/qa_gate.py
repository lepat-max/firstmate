#!/usr/bin/env python3
"""qa_gate.py — SOTA QA assertions (stage 2 of the mandatory QA suite).

Stage 2 of the consolidated suite: run scripts/qa_deck.py for the single
mandatory entry point (geometry lint -> SOTA assertions -> validate).
A deck failing any stage is NOT delivered — fix the deck-spec or the
geometry and rebuild.

Usage: qa_gate.py <deck.pptx>

Checks (all hard errors, exit 1):
1. bounds            — no shape bbox outside the slide; exemption: picture
                       shapes on slide 1 may bleed horizontally (the exemplar
                       cover pattern) while staying vertically inside.
2. double bullets    — no `• •` / `··` nested-bullet artifacts in any frame.
3. leading           — no paragraph with numeric line_spacing > 1.2 (120 %).
4. min font          — no run with an explicit size < 9 pt (inherited sizes
                       are lint_geometry's <9pt check on resolved labels).
5. title present     — every slide carries a non-empty title placeholder
                       (idx 0 / type title) or a text shape named `Titre…`.
6. 32 pt titles      — a title placeholder slide resolves its title size
                       from the layout chain's defRPr sz=3200 (the layout
                       patch); a `Titre…` textbox title carries an explicit
                       run size >= 32 pt (cover 40, closing 32).
7. no raster icons   — a picture displayed smaller than 0.9 in must be a
                       native svgBlip vector (icon chips); raster icon
                       inserts (the pictos.py path) fail here.
8. cover form fields — no "rédigé par / validé par" form-field leftovers on
                       the cover slide or its layout (the charte's cover
                       layout ships them; the template deletes them).
9. typeface hygiene  — no typeface attribute with leading/trailing
                       whitespace in any slide, layout or master part.
"""
import sys

try:
    from pptx import Presentation
    from pptx.util import Emu
    from pptx.oxml.ns import qn
except ImportError:
    sys.exit(
        "qa_gate.py: python-pptx unavailable — run under the pinned venv: "
        'PPTX_SKILL_PYTHON="$(scripts/ensure_venv.sh)" '
        '"$PPTX_SKILL_PYTHON" scripts/qa_gate.py <deck.pptx>'
    )

MAX_LEADING = 1.2
MIN_FONT_PT = 9.0
TITLE_PT = 32.0
ICON_MAX_IN = 0.9
SVGBLIP_URI = "{96DA5880-2A38-4D8A-BC5D-AB6E9DDE1FB2}"
FORM_FIELD_MARKS = ("rédigé par", "validé par")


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


def _title_size_ok(slide):
    """True when the slide's title resolves to the 32 pt title scale."""
    for ph in slide.placeholders:
        try:
            if ph.placeholder_format.idx != 0:
                continue
        except Exception:
            continue
        # explicit run size wins; otherwise resolve the layout's title
        # defRPr - the 32 pt patch lives in the layout chain
        for para in ph.text_frame.paragraphs:
            for run in para.runs:
                if run.font.size is not None:
                    return run.font.size.pt >= TITLE_PT, \
                        f"{run.font.size.pt:g}pt run"
        for lph in slide.slide_layout.placeholders:
            try:
                if lph.placeholder_format.idx != 0:
                    continue
            except Exception:
                continue
            szs = lph._element.findall(".//" + qn("a:defRPr") + "[@sz]")
            if not szs:
                return False, "layout title carries no defRPr size"
            sz = int(szs[0].get("sz")) / 100.0
            return sz >= TITLE_PT - 0.01, f"{sz:g}pt layout defRPr"
        return False, "layout carries no title placeholder"
    # textbox title (cover 40 pt, closing 32 pt)
    for sh in slide.shapes:
        if sh.has_text_frame and sh.name.strip().startswith("Titre"):
            for para in sh.text_frame.paragraphs:
                for run in para.runs:
                    if run.font.size is not None:
                        return run.font.size.pt >= TITLE_PT - 0.01, \
                            f"{run.font.size.pt:g}pt run"
            return False, "title textbox run carries no explicit size"
    return False, "no title"


def _has_svgblip(shape):
    try:
        blip = shape._element.blipFill.find(qn("a:blip"))
    except AttributeError:
        return False
    if blip is None:
        return False
    ext_lst = blip.find(qn("a:extLst"))
    if ext_lst is None:
        return False
    return any(ext.get("uri") == SVGBLIP_URI for ext in ext_lst)


def _typeface_hygiene(part, label, errs):
    try:
        root = part._element
    except AttributeError:
        return
    for el in root.iter():
        for key, val in el.attrib.items():
            # OOXML attribs are unqualified: match the local name
            if key.split('}')[-1] == "typeface" and val != val.strip():
                errs.append(f"{label}: typeface name has whitespace padding: "
                            f"{val!r}")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    prs = Presentation(sys.argv[1])
    sw_emu, sh_emu = prs.slide_width, prs.slide_height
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
                if t < 0 or t + h > sh_emu:
                    errs.append(f"slide {i}: picture '{name}' bleeds vertically "
                                f"off the cover")
            else:
                if l < 0 or t < 0 or l + w > sw_emu or t + h > sh_emu:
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
        else:
            ok, why = _title_size_ok(slide)
            if not ok:
                errs.append(f"slide {i}: title does not resolve to the 32 pt "
                            f"title scale ({why})")

        # no raster icons: small pictures must be native svgBlip vectors
        for shape in slide.shapes:
            try:
                if shape.shape_type is None or \
                        "PICTURE" not in str(shape.shape_type):
                    continue
                w = Emu(shape.width).inches if shape.width else 99
                h = Emu(shape.height).inches if shape.height else 99
                if max(w, h) < ICON_MAX_IN and not _has_svgblip(shape):
                    errs.append(f"slide {i}: raster picture '{name}' "
                                f"({w:.2f}x{h:.2f} in) below the vector icon "
                                f"rule - icons are native svgBlip SVGs")
            except Exception:
                continue

        # cover form-field leftovers (slide + its layout)
        if i == 1:
            frames = [sh for sh in slide.shapes if sh.has_text_frame]
            frames += [sh for sh in slide.slide_layout.shapes
                       if sh.has_text_frame]
            for sh in frames:
                low = sh.text_frame.text.lower()
                for mark in FORM_FIELD_MARKS:
                    if mark in low:
                        errs.append(f"slide 1: cover form-field leftover "
                                    f"'{sh.name}' ({mark!r}) - the cover "
                                    f"layout ships these; the template "
                                    f"deletes them")

    # typeface hygiene across slides, layouts, master
    for i, slide in enumerate(prs.slides, 1):
        _typeface_hygiene(slide.part, f"slide {i}", errs)
    seen = set()
    for slide in prs.slides:
        for part in (slide.slide_layout.part, slide.slide_layout.slide_master.part):
            if id(part) in seen:
                continue
            seen.add(id(part))
            _typeface_hygiene(part, f"layout/master {part.partname}", errs)

    if errs:
        print(f"QA GATE FAIL: {len(errs)} error(s)")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print(f"QA GATE PASS: {len(prs.slides._sldIdLst)} slides — "
          f"bounds, bullets, leading<={MAX_LEADING}, font>={MIN_FONT_PT:g}pt, "
          f"titles (32pt scale), vector icons, cover form fields, "
          f"typeface hygiene")


if __name__ == "__main__":
    main()
