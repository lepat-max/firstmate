#!/usr/bin/env python3
"""build_deck.py — deck-spec.json + template.pptx -> output.pptx

Contract (v1):
  deck-spec = {
    "template": "<path or name>",
    "output": "<path>",
    "slides": [
      {"entree": "layout:<layout name>",          # new slide from a real layout
       "placeholders": {"<idx>": "text", ...},
       "pinned": true},                           # optional: survive updates as-is
      {"entree": "motif:<0-based index in template>",   # clone a template slide
       "zones": {"<shape name>": {"text": "new", "paras": [..]} | "new text", ...},
       "pinned": true}
    ],
    "notes": {"<slide#>": "speaker note"}   # 0-based
  }
Zone resolution inside a motif clone: a zone key matches a shape whose NAME equals
the key; if several share the name, the zone value may carry "match": "<text prefix>"
to disambiguate. The replacement keeps each paragraph and its first-run formatting
("paras" lines map onto the paragraphs that carry runs; spacer paragraphs of the
source design are preserved as-is; extra source paragraphs are blanked).
A zone value may also carry "color" (RRGGBB), "size" (pt) and "font" (latin
typeface, e.g. "Montserrat") applied to the written first run of each line.

Output: the deck plus `<output>.manifest.json`, the generation record consumed by
update_deck.py (per-slide entree, zones, layout, pinned flag).
"""
import copy, datetime, hashlib, json, os, sys

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Pt
except ImportError:
    sys.exit(
        "python-pptx unavailable - run scripts/ensure_venv.sh (SKILL.md Stage 0), "
        "then invoke the pipeline scripts with $PPTX_SKILL_PYTHON"
    )

# slide-part relationship types a clone must carry over besides images:
# a grafted SmartArt diagram (donor graft) lives in ppt/diagrams/* referenced
# from the slide; without these the cloned slide keeps a graphicFrame whose
# relIds point at nothing (dangling diagram on update regen)
DIAGRAM_RELTYPES = (
    "/diagramData", "/diagramLayout", "/diagramQuickStyle", "/diagramColors",
)
NS_DGM = "http://schemas.openxmlformats.org/drawingml/2006/diagram"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TEMPLATE = os.path.join(SKILL_DIR, "template", "sota-template.pptx")


def resolve_template(tpl):
    """Spec names the template by path or bare name (v1 contract); a spec
    without one starts from the bundled SOTA template, overridable with
    $PPTX_SKILL_TEMPLATE."""
    if not tpl:
        tpl = os.environ.get("PPTX_SKILL_TEMPLATE") or DEFAULT_TEMPLATE
    elif not os.path.exists(tpl):
        for cand in (os.path.join(SKILL_DIR, "template", tpl),
                     os.path.join(SKILL_DIR, "template", tpl + ".pptx")):
            if os.path.exists(cand):
                return cand
    if not os.path.exists(tpl):
        sys.exit(f"build_deck.py: template not found: {tpl!r} - set spec "
                 f'"template" to a path or name, $PPTX_SKILL_TEMPLATE, or '
                 f"install the SOTA template at {DEFAULT_TEMPLATE}")
    return tpl


def clone_slide(prs, slide):
    # keep the SOURCE layout: placeholders inherit formatting from it
    new = prs.slides.add_slide(slide.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    rid_map = {}
    for rId, rel in slide.part.rels.items():
        if rel.reltype.endswith("/image"):
            new.part.rels.get_or_add(rel.reltype, rel._target)
        elif rel.reltype.endswith(DIAGRAM_RELTYPES):
            # same-package diagram parts stay alive via the clone; rIds are
            # NOT preserved by get_or_add, so remap the frame's relIds below
            rid_map[rId] = new.part.rels.get_or_add(rel.reltype, rel._target)
    for sh in slide.shapes:
        new.shapes._spTree.append(copy.deepcopy(sh._element))
    if rid_map:
        for el in new.shapes._spTree.iter("{%s}relIds" % NS_DGM):
            for attr in ("dm", "lo", "qs", "cs"):
                old = el.get("{%s}%s" % (NS_REL, attr))
                if old in rid_map:
                    el.set("{%s}%s" % (NS_REL, attr), rid_map[old])
    return new


def set_zone(shape, spec):
    if isinstance(spec, str):
        spec = {"text": spec}
    tf = shape.text_frame
    paras = tf.paragraphs
    new_text = spec.get("text")
    lines = spec.get("paras")
    if lines is None and new_text is not None:
        lines = [new_text]
    if lines is None:
        return
    color = spec.get("color")
    size = spec.get("size")
    font = spec.get("font")
    # write line i into the i-th paragraph that carries runs (first run keeps
    # its formatting); paragraphs without runs are spacers from the source
    # design and are left untouched - writing into them would create a run
    # with no rPr, which renders in inherited theme color (seen: white text on
    # a light panel); extra run-bearing paragraphs are blanked
    targets = [p for p in paras if p.runs]
    for i, p in enumerate(targets):
        if i < len(lines):
            line = lines[i]
            p.runs[0].text = line
            for r in p.runs[1:]:
                r.text = ""
            if color:
                p.runs[0].font.color.rgb = RGBColor.from_string(color)
            if size:
                p.runs[0].font.size = Pt(int(size))
            if font:
                p.runs[0].font.name = font  # latin typeface (charte pair: Montserrat body)
        else:
            for r in p.runs:
                r.text = ""


def resolve_shape(slide, key, match=None):
    cands = [sh for sh in slide.shapes if sh.name == key and sh.has_text_frame]
    if match and len(cands) > 1:
        cands = [sh for sh in cands if sh.text_frame.text.strip().startswith(match)] or cands
    return cands[0] if cands else None


def find_layout(prs, name):
    for m in prs.slide_masters:
        for l in m.slide_layouts:
            if l.name == name:
                return l
    raise SystemExit(f"layout introuvable: {name!r}")


NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def remove_diagrams(slide):
    """Drop every grafted SmartArt graphicFrame from a slide (and its 4 slide
    rels), so a regen can re-graft from the new spec without doubling."""
    spTree = slide.shapes._spTree
    n = 0
    for frame in list(spTree.iter("{%s}graphicFrame" % NS_P)):
        gd = frame.find("{%s}graphic/{%s}graphicData" % (NS_A, NS_A))
        if gd is None or gd.get("uri") != NS_DGM:
            continue
        rel_el = gd.find("{%s}relIds" % NS_DGM)
        rids = [rel_el.get("{%s}%s" % (NS_REL, a)) for a in ("dm", "lo", "qs", "cs")] \
            if rel_el is not None else []
        frame.getparent().remove(frame)
        for rid in rids:
            if rid:
                try:
                    slide.part.drop_rel(rid)
                except KeyError:
                    pass
        n += 1
    return n


def _load_graft_module():
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location(
        "pptx_branded_inject_smartart_donor", os.path.join(here, "inject_smartart_donor.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def apply_diagrams_on_file(file_path, position, diagrams, donors_dir=None):
    """Graft the "diagrams" entries of one slide (1-based `position`) onto a
    SAVED deck file. Each diagram: {"donor": name, "rect": [l,t,w,h] inches,
    "labels": [...]}. Donor stash: donors_dir, else $PPTX_SKILL_DONORS, else
    the skill's donors/ dir. An empty stash or a label-count mismatch is a
    hard build error (the graft must never silently ship a blank diagram)."""
    if not diagrams:
        return 0
    g = _load_graft_module()
    stash = donors_dir or os.environ.get("PPTX_SKILL_DONORS") \
        or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "donors")
    if not g.list_donors(stash):
        sys.exit(g.EMPTY_STASH_HELP.format(stash=stash))
    done = 0
    for dg in diagrams:
        donor_bytes = g.load_donor(dg["donor"], stash)
        x, y, cx, cy = (round(float(v) * 914400) for v in dg["rect"])
        g.inject_donor(file_path, file_path, position, donor_bytes,
                       list(dg["labels"]), x, y, cx, cy,
                       lang=dg.get("lang", "fr-FR"), name=dg.get("name", "Diagram"))
        done += 1
    return done


def slide_summary(slide, entry):
    return {
        "pos": None,  # filled by caller
        "entree": entry.get("entree"),
        "motif": int(entry["entree"].partition(":")[2]) if entry["entree"].startswith("motif:") else None,
        "layout": slide.slide_layout.name,
        "zones": entry.get("zones") or {},
        "placeholders": entry.get("placeholders") or {},
        "diagrams": entry.get("diagrams") or [],
        "pinned": bool(entry.get("pinned", False)),
        "notes": entry.get("notes"),
    }


def main(spec_path):
    spec = json.load(open(spec_path))
    tpl = resolve_template(spec.get("template"))
    prs = Presentation(tpl)
    template_slides = list(prs.slides)  # motif source = slides already in the template copy

    manifest = {
        "template": os.path.abspath(tpl),
        "template_sha1": hashlib.sha1(open(tpl, "rb").read()).hexdigest(),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "slides": [],
    }

    for pos, entry in enumerate(spec["slides"]):
        kind, _, ref = entry["entree"].partition(":")
        if kind == "layout":
            lay = find_layout(prs, ref)
            prs.slides.add_slide(lay)
            s = prs.slides[-1]
            for idx, text in (entry.get("placeholders") or {}).items():
                idx = int(idx)
                for sh in s.placeholders:
                    if sh.placeholder_format.idx == idx:
                        sh.text_frame.text = text
                        break
        elif kind == "motif":
            src = template_slides[int(ref)]
            s = clone_slide(prs, src)
            for key, zone in (entry.get("zones") or {}).items():
                match = zone.get("match") if isinstance(zone, dict) else None
                sh = resolve_shape(s, key, match)
                if sh is None:
                    print(f"WARN slide {pos}: zone {key!r} introuvable")
                    continue
                set_zone(sh, zone)
        else:
            raise SystemExit(f"entree inconnue: {entry['entree']!r}")
        note = (spec.get("notes") or {}).get(str(pos), entry.get("notes"))
        if note:
            s.notes_slide.notes_text_frame.text = note
        summary = slide_summary(s, entry)
        summary["pos"] = pos
        summary["notes"] = note
        manifest["slides"].append(summary)

    # drop the untouched template slides unless the spec asks to keep them
    if not spec.get("keep_template_slides", False):
        sldIdLst = prs.slides._sldIdLst
        n_keep = len(spec["slides"])
        ids = list(sldIdLst)
        for sldId in ids[:len(ids) - n_keep]:
            sldIdLst.remove(sldId)
            prs.part.drop_rel(sldId.rId)

    out = spec["output"]
    prs.save(out)

    # diagram graft stage: donor SmartArt entries are grafted onto the SAVED
    # file (zip-level, stdlib-only); an empty stash fails the build loudly
    n_diagrams = 0
    for pos, entry in enumerate(spec["slides"]):
        n_diagrams += apply_diagrams_on_file(
            out, pos + 1, entry.get("diagrams") or [], spec.get("donors_dir"))

    manifest_path = out + ".manifest.json"
    with open(manifest_path, "w", encoding="utf8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
    print(f"saved {out} ({len(spec['slides'])} slides cibles, {n_diagrams} diagrams graftes)")
    print(f"manifest -> {manifest_path}")
    # reopen check
    p2 = Presentation(out)
    print(f"reopened OK: {len(list(p2.slides))} slides")


if __name__ == "__main__":
    main(sys.argv[1])
