#!/usr/bin/env python3
"""harvest_motifs.py — motif pack from a charte-compliant deck (capability 2).

Ingests a real .pptx (the charte source), optionally its template-manifest
.json (from inventory_template.py) and a hints file, and produces a
motif-pack directory: a pack-manifest.json whose `motifs` map is the named
sibling of template-manifest.json's motifs map - pattern name -> source
slide, zones (the fillable text shapes with their geometry), fixed furniture
and constraints - so harvested layouts become reusable `motif:<name>`
entries in build_deck.py specs:

  {"template": "<the source template>",
   "motif_packs": ["<pack dir>"],
   "slides": [{"entree": "motif:<name>", "zones": {...}}, ...]}

The pack never copies the source deck (the template stays where it is, and
is declared read-only corpus): the manifest records its path + sha1, and
build_deck resolves a named motif only against the pack whose sha1 matches
the build template.

Per motif the harvester records:
- zones: every shape carrying non-empty text (name, type, pos/size in
  inches, placeholder idx when any, current text) - the zone-fill contract;
- fixed: every other shape (pictures, tables, empty decor boxes) with a
  raster warning for sub-0.9 in pictures (qa_gate's vector-icon rule);
- duplicate_names: names shared by several zones (resolve with "match");
- constraints: verbatim excerpts of the source manifest's zone_constraints
  when one is supplied;
- title/subtitle zones and per-motif notes from the hints file.

Pack-level, it measures the source against the SOTA charte bar (title
scale below 32 pt, subtitle glyph misalignment, leading > 120 %, raster
icons) into `source_deviations` - the list scripts/normalize_charte.py
fixes on any deck BUILT from the pack (never on the source corpus).

Usage:
  harvest_motifs.py <deck.pptx> --out <pack-dir> [--name <pack>]
                    [--manifest <template-manifest.json>]
                    [--hints <hints.json>] [--slides 2,5,6,9] [--render]
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone

try:
    from pptx import Presentation
    from pptx.util import Emu
except ImportError:
    sys.exit(
        "harvest_motifs.py: python-pptx unavailable - run under the pinned "
        'venv: PPTX_SKILL_PYTHON="$(scripts/ensure_venv.sh)" '
        '"$PPTX_SKILL_PYTHON" scripts/harvest_motifs.py <deck.pptx> --out '
        "<pack-dir>"
    )

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE_PT = 32.0
MAX_LEADING = 1.2
ICON_MAX_IN = 0.9
SVGBLIP_URI = "{96DA5880-2A38-4D8A-BC5D-AB6E9DDE1FB2}"


def inches(v):
    return round(Emu(int(v)).inches, 2) if v is not None else None


def slugify(text, fallback):
    text = unicodedata.normalize("NFKD", text or "")
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return (text[:48].rstrip("-")) or fallback


def shape_record(sh):
    rec = {"name": sh.name,
           "type": str(sh.shape_type).split(" ")[0] if sh.shape_type is not None
           else "UNKNOWN",
           "pos_in": [inches(sh.left), inches(sh.top)],
           "size_in": [inches(sh.width), inches(sh.height)]}
    try:
        if sh.is_placeholder:
            rec["placeholder_idx"] = sh.placeholder_format.idx
    except Exception:
        pass
    if sh.has_text_frame and sh.text_frame.text.strip():
        rec["text"] = sh.text_frame.text.strip()[:120]
    if getattr(sh, "has_table", False) and sh.has_table:
        rec["table"] = [len(sh.table.rows), len(sh.table.columns)]
    return rec


def iter_pictures(shapes):
    for sh in shapes:
        if sh.shape_type is not None and "PICTURE" in str(sh.shape_type):
            yield sh


def has_svgblip(sh):
    try:
        from pptx.oxml.ns import qn
        blip = sh._element.blipFill.find(qn("a:blip"))
    except AttributeError:
        return False
    if blip is None:
        return False
    ext_lst = blip.find(qn("a:extLst"))
    return ext_lst is not None and any(
        e.get("uri") == SVGBLIP_URI for e in ext_lst)


def zone_text_frame(shape):
    """First non-empty paragraph's first run size + the frame's max numeric
    leading, for the deviation measurements."""
    sizes, leadings = [], []
    try:
        for para in shape.text_frame.paragraphs:
            ls = para.line_spacing
            if isinstance(ls, float):
                leadings.append(ls)
            for r in para.runs:
                if r.font.size is not None and r.text.strip():
                    sizes.append(r.font.size.pt)
    except Exception:
        pass
    return sizes, leadings


def harvest_slide(idx, slide, hints):
    title_zone = subtitle_zone = None
    zones, fixed = {}, []
    name_counts = {}
    for sh in slide.shapes:
        text = sh.text_frame.text.strip() if sh.has_text_frame else ""
        if text:
            zones[sh.name] = shape_record(sh)
            zones[sh.name]["runs"] = sum(
                len(p.runs) for p in sh.text_frame.paragraphs)
            name_counts[sh.name] = name_counts.get(sh.name, 0) + 1
            try:
                if sh.is_placeholder and sh.placeholder_format.idx == 0:
                    title_zone = sh.name
                elif sh.is_placeholder and sh.placeholder_format.idx == 16:
                    subtitle_zone = sh.name
            except Exception:
                pass
        else:
            fixed.append(shape_record(sh))
    fixed_notes = []
    for sh in iter_pictures(slide.shapes):
        w, h = inches(sh.width or 0), inches(sh.height or 0)
        if max(w or 0, h or 0) < ICON_MAX_IN and not has_svgblip(sh):
            fixed_notes.append(
                f"raster picture {sh.name!r} ({w}x{h} in): qa_gate refuses "
                f"raster icons below {ICON_MAX_IN} in - replace with an "
                f"on-charte svgBlip SVG where a source exists")
    duplicates = sorted(n for n, c in name_counts.items() if c > 1)
    h = (hints or {}).get("slides", {}).get(str(idx), {})
    name = h.get("name") or slugify(
        next((zones[n]["text"] for n in ([title_zone] if title_zone else [])
              if n in zones), None),
        f"slide-{idx:02d}") or f"slide-{idx:02d}"
    if not h.get("name"):
        name = f"s{idx:02d}-{name}"
    motif = {
        "slide": idx,
        "layout": slide.slide_layout.name,
        "description": h.get("description"),
        "title_zone": title_zone,
        "subtitle_zone": subtitle_zone,
        "zones": zones,
        "fixed": fixed,
        "duplicate_names": duplicates,
        "constraints": {},
        "notes": h.get("notes", []),
    }
    if fixed_notes:
        motif["notes"].extend(fixed_notes)
    return name, motif


def measure_deviations(prs):
    """The source measured against the SOTA charte bar - what
    normalize_charte.py fixes on decks BUILT from this pack."""
    dev = {"layouts_title_pt": {}, "subtitle_misaligned": [],
           "leading_over_120": [], "raster_icons": 0}
    for m in prs.slide_masters:
        for lay in m.slide_layouts:
            for ph in lay.placeholders:
                try:
                    if ph.placeholder_format.idx != 0:
                        continue
                except Exception:
                    continue
                szs = ph._element.findall(
                    ".//{http://schemas.openxmlformats.org/drawingml/2006/main}"
                    "defRPr[@sz]")
                pt = int(szs[0].get("sz")) / 100.0 if szs else None
                dev["layouts_title_pt"][lay.name] = pt
    for i, slide in enumerate(prs.slides):
        title_l = None
        for sh in slide.shapes:
            try:
                if sh.is_placeholder and sh.placeholder_format.idx == 0:
                    title_l = inches(sh.left)
            except Exception:
                pass
        for sh in slide.shapes:
            try:
                if sh.is_placeholder and sh.placeholder_format.idx == 16 \
                        and title_l is not None \
                        and abs(inches(sh.left) - title_l) > 0.02:
                    dev["subtitle_misaligned"].append(
                        f"slide {i}: subtitle {sh.name!r} at x="
                        f"{inches(sh.left)} vs title at x={title_l}")
            except Exception:
                pass
            if sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    ls = para.line_spacing
                    if isinstance(ls, float) and ls > MAX_LEADING:
                        dev["leading_over_120"].append(
                            f"slide {i}: leading {ls:g} in {sh.name!r}")
        for sh in iter_pictures(slide.shapes):
            w, h = inches(sh.width or 0), inches(sh.height or 0)
            if max(w or 0, h or 0) < ICON_MAX_IN and not has_svgblip(sh):
                dev["raster_icons"] += 1
    dev["layouts_title_pt"] = {
        k: v for k, v in dev["layouts_title_pt"].items()
        if v is not None and v < TITLE_PT}
    return dev


def render_proofs(deck, out_dir, names):
    soffice = None
    for c in ("/Applications/LibreOffice.app/Contents/MacOS/soffice",
              "/usr/bin/soffice", "/usr/local/bin/soffice"):
        if os.path.exists(c):
            soffice = c
            break
    soffice = soffice or "soffice"
    subprocess.run([soffice, "--headless", "--convert-to", "pdf",
                    "--outdir", out_dir, deck],
                   check=True, capture_output=True, timeout=300)
    pdf = os.path.join(out_dir, os.path.splitext(os.path.basename(deck))[0]
                       + ".pdf")
    subprocess.run(["pdftoppm", "-png", "-r", "60", pdf,
                    os.path.join(out_dir, "page")], check=True, timeout=300)
    proofs = {}
    for idx, name in names.items():
        src = os.path.join(out_dir, f"page-{idx + 1}.png")
        dst = os.path.join(out_dir, f"{name}.png")
        if os.path.exists(src):
            os.replace(src, dst)
            proofs[name] = os.path.basename(dst)
    return proofs


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)

    def opt(flag, default=None):
        if flag in args:
            return args[args.index(flag) + 1]
        return default

    deck = args[0]
    out = opt("--out") or os.path.splitext(os.path.basename(deck))[0] + "-pack"
    pack_name = opt("--name") or slugify(
        os.path.splitext(os.path.basename(deck))[0], "motif-pack")
    src_manifest_path = opt("--manifest")
    hints_path = opt("--hints")
    only = opt("--slides")
    do_render = "--render" in args

    hints = json.load(open(hints_path, encoding="utf8")) \
        if hints_path else {}
    src_manifest = json.load(open(src_manifest_path, encoding="utf8")) \
        if src_manifest_path else {}
    selected = None
    if only:
        selected = {int(x) for x in only.split(",")}

    prs = Presentation(deck)
    n_slides = len(prs.slides._sldIdLst)
    sha1 = hashlib.sha1(open(deck, "rb").read()).hexdigest()

    motifs, names = {}, {}
    for idx, slide in enumerate(prs.slides):
        if selected is not None and idx not in selected:
            continue
        h = (hints.get("slides") or {}).get(str(idx), {})
        if h.get("skip"):
            continue
        name, motif = harvest_slide(idx, slide, hints)
        if name in motifs:
            raise SystemExit(f"motif name collision: {name!r} (slide {idx})")
        # constraints: verbatim excerpts of the source manifest
        cons = motif["constraints"]
        for key, val in (src_manifest.get("zone_constraints") or {}).items():
            if key.startswith(f"motif{idx}."):
                cons[key.partition(".")[2]] = val
        if "_general" in src_manifest.get("zone_constraints", {}):
            cons["_general"] = src_manifest["zone_constraints"]["_general"]
        if src_manifest.get("motifs", {}).get(str(idx)) \
                and not motif["description"]:
            motif["description"] = src_manifest["motifs"][str(idx)]
        motifs[name] = motif
        names[idx] = name

    pack = {
        "pack": pack_name,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "harvester": "pptx-branded/scripts/harvest_motifs.py",
        "source": {"template": os.path.abspath(deck), "sha1": sha1,
                   "slide_count": n_slides},
        "theme": src_manifest.get("theme"),
        "motifs": motifs,
        "source_deviations": measure_deviations(prs),
        "build": {
            "how": 'build_deck.py spec: {"template": <source template>, '
                   '"motif_packs": ["<this pack dir>"], "slides": '
                   '[{"entree": "motif:<name>", "zones": {...}}]}',
            "resolution": "build_deck resolves motif:<name> against this "
                          "pack only when the spec template IS the recorded "
                          "source (same sha1)",
            "normalize": "decks built from raw charte sources carry the "
                         "source's deviations above - run "
                         "scripts/normalize_charte.py on the BUILT deck "
                         "(never on this source corpus) before the QA gate",
        },
    }

    os.makedirs(out, exist_ok=True)
    manifest_path = os.path.join(out, "pack-manifest.json")
    with open(manifest_path, "w", encoding="utf8") as f:
        json.dump(pack, f, ensure_ascii=False, indent=1)

    if do_render:
        renders = os.path.join(out, "renders")
        os.makedirs(renders, exist_ok=True)
        pack["renders"] = render_proofs(deck, renders, names)
        with open(manifest_path, "w", encoding="utf8") as f:
            json.dump(pack, f, ensure_ascii=False, indent=1)

    readme = os.path.join(out, "README.md")
    with open(readme, "w", encoding="utf8") as f:
        f.write(f"# Motif pack: {pack_name}\n\n"
                f"Harvested from `{pack['source']['template']}` "
                f"(sha1 `{sha1[:12]}…`, {n_slides} slides) by "
                f"`harvest_motifs.py`. Read `pack-manifest.json`: each entry "
                f"of `motifs` maps a pattern name to its source slide, "
                f"zones (name/geometry/current text), fixed furniture and "
                f"constraints.\n\n"
                "## Build with these motifs\n\n"
                "```json\n"
                '{"template": "<source template>",\n'
                ' "motif_packs": ["<this pack dir>"],\n'
                ' "output": "out/deck.pptx",\n'
                ' "slides": [{"entree": "motif:<name>", "zones": {"...": "…"}},\n'
                '            {"entree": "compose", "layout": "<layout>",\n'
                '             "title": "...", "blocks": [...]}]}\n'
                "```\n\n"
                f"The spec's `template` must BE the recorded source "
                f"(same sha1). Zones fill by shape NAME (copy names from "
                f"the manifest - NBSP-sensitive); duplicate names take a "
                f"`match` prefix. After the build, run "
                f"`scripts/normalize_charte.py` on the OUTPUT deck (the "
                f"source corpus is read-only), then the QA suite "
                f"(`qa_deck.py`).\n")

    print(f"pack -> {manifest_path} "
          f"({len(motifs)} motifs: {', '.join(sorted(motifs))})")
    dev = pack["source_deviations"]
    if dev["layouts_title_pt"]:
        print(f"  deviations: title < 32pt on layouts "
              f"{sorted(dev['layouts_title_pt'])}")
    if dev["subtitle_misaligned"]:
        print(f"  deviations: {len(dev['subtitle_misaligned'])} "
              f"misaligned subtitles")
    if dev["leading_over_120"]:
        print(f"  deviations: {len(dev['leading_over_120'])} leadings > 120%")
    if dev["raster_icons"]:
        print(f"  deviations: {dev['raster_icons']} raster icons < 0.9in")
    print("  run scripts/normalize_charte.py on built decks before the QA gate")


if __name__ == "__main__":
    main()
