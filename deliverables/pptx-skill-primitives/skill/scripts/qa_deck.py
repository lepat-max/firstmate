#!/usr/bin/env python3
"""qa_deck.py — THE SOTA QA suite: one mandatory entry point.

Every build MUST pass this suite before delivery; it is the last pipeline
stage (build -> qa_deck -> deliver). It chains the three check stages in
order and fails on the first stage that reports errors, so a broken deck
never reaches delivery half-audited:

1. lint_geometry.py — geometry lint: shape overlaps (hard; sub-0.08 in
   slivers warn), off-canvas + content-span drift (warn), row/column
   alignment + equal gaps/baselines (warn), minimum 9 pt labels (hard),
   text overflow (hard - estimated text height at its font sizes vs the
   owning shape's bounds, per shape and per slide, real text insets and
   leading; table cells judged per cell against their row height),
   title-block clearance (hard - no
   intersection with bands/rules/subtitles/the logo zone, nor layout
   furniture: the rotated-'S' watermark is a no-go zone), subtitle
   left-alignment (hard - judged on GLYPH position, box left + effective
   left inset through the layout chain), step-boundary crispness (hard -
   same-fill neighbours touching or interlocking horizontally with no
   gutter; containment and vertical band-on-body stacking exempt).
2. qa_gate.py — SOTA assertions: slide bounds (cover-picture bleed
   exempt), no double-bullet artifacts, leading <= 120 %, explicit font
   >= 9 pt, a title on every slide resolving to the 32 pt title scale,
   no raster icon inserts (sub-0.9 in pictures must be native svgBlip),
   no cover form-field leftovers, typeface-name hygiene.
3. validate.py — reopen with python-pptx, static checks, headless
   LibreOffice render with page count == slide count, PNG per page.

The motif library adds its own fail-loud guards upstream of this suite
(chevron_strip refuses same-fill neighbours; build_sota_deck refuses
unknown/duplicated patterns, wrong host counts and missing templates).

Usage:
    qa_deck.py <deck.pptx> [--render-dir DIR] [--strict] [--keep-going]

--strict       fail on lint warnings too (passed through to stage 1)
--keep-going   run every stage and report all failures instead of
               stopping at the first failing stage
--render-dir   where validate.py writes the proof PDF/PNGs
               (default: a fresh temp dir)
"""
import argparse
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

STAGES = (
    ("geometry lint", "lint_geometry.py"),
    ("SOTA QA assertions", "qa_gate.py"),
    ("validate (reopen + static + LibreOffice render)", "validate.py"),
)


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("deck")
    ap.add_argument("--render-dir")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--keep-going", action="store_true")
    args, extra = ap.parse_known_args()
    if extra:
        sys.exit(f"qa_deck.py: unknown arguments {extra}")

    if not os.path.exists(args.deck):
        sys.exit(f"qa_deck.py: deck not found: {args.deck}")
    render_dir = args.render_dir or tempfile.mkdtemp(prefix="qa-deck-")
    os.makedirs(render_dir, exist_ok=True)

    env = dict(os.environ)
    results = []
    for label, script in STAGES:
        cmd = [sys.executable, os.path.join(HERE, script), args.deck]
        if script == "lint_geometry.py" and args.strict:
            cmd.append("--strict")
        if script == "validate.py":
            cmd += ["--render-dir", render_dir]
        proc = subprocess.run(cmd, env=env)
        status = "PASS" if proc.returncode == 0 else "FAIL"
        results.append((label, status, proc.returncode))
        if proc.returncode != 0 and not args.keep_going:
            break

    width = max(len(label) for label, _, _ in results)
    print(f"\nQA SUITE — {os.path.basename(args.deck)}")
    failed = False
    for label, status, rc in results:
        print(f"  [{status}] {label:{width}}  (exit {rc})")
        failed = failed or rc != 0
    if failed:
        print("QA SUITE FAIL — the deck is NOT deliverable; fix the "
              "deck-spec or geometry and rebuild.")
        sys.exit(1)
    print(f"QA SUITE PASS — deliverable. Proofs: {render_dir}")


if __name__ == "__main__":
    main()
