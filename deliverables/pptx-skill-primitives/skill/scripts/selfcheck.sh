#!/usr/bin/env bash
# Self-check for the pptx-branded skill: venv, script imports, spec/schema
# consistency, and a full build + QA-gate pass of the starter spec into a
# throwaway temp dir. Exit 0 = the skill is operational.
#
# Usage: scripts/selfcheck.sh [--quick]
#   --quick : skip the starter build + QA gate (imports and schema only)
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$(bash "$here/scripts/ensure_venv.sh")"
echo "selfcheck: venv -> $PYTHON"

SKILL_DIR="$here" "$PYTHON" - <<'EOF' || { echo "selfcheck: FAIL imports"; exit 1; }
import importlib.util, os, sys
here = os.environ["SKILL_DIR"]
sys.path.insert(0, os.path.join(here, "scripts"))
scripts = [
    "compose_blocks", "motifs", "build_sota_deck", "build_deck", "update_deck",
    "harvest_motifs", "normalize_charte", "lint_geometry", "qa_gate",
    "validate", "inventory_template", "inject_smartart_donor",
]
for s in scripts:
    path = os.path.join(here, "scripts", s + ".py")
    spec = importlib.util.spec_from_file_location(s, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("selfcheck: import OK -", s + ".py")
EOF

export SKILL_DIR="$here"

"$PYTHON" - <<'EOF' || { echo "selfcheck: FAIL spec/schema consistency"; exit 1; }
import json, os
schema = json.load(open(os.environ["SKILL_DIR"] + "/template/sota-deck-spec.schema.json"))
starter = json.load(open(os.environ["SKILL_DIR"] + "/template/starter-deck-spec.json"))
assert starter.get("slides"), "starter spec has no slides"
try:
    import jsonschema
    jsonschema.validate(starter, schema)
    print("selfcheck: starter spec validates against the schema (jsonschema)")
except ImportError:
    print("selfcheck: jsonschema not installed - structural parse only")
except Exception as e:  # real validation failure
    raise SystemExit(f"starter spec does NOT validate: {e}")
for i, s in enumerate(starter["slides"]):
    kind = s.get("pattern") or s.get("entree") or "?"
    if kind == "compose":
        assert s.get("title"), f"compose slide {i} without title"
        assert s.get("blocks"), f"compose slide {i} without blocks"
print("selfcheck: spec/schema consistency OK")
EOF

if [ "${1:-}" = "--quick" ]; then
  echo "selfcheck: PASS (quick)"
  exit 0
fi

work="$(mktemp -d /tmp/pptx-selfcheck.XXXXXX)"
trap 'rm -rf "$work"' EXIT
spec="$work/starter-spec.json"
out="$work/starter.pptx"
"$PYTHON" - "$here/template/starter-deck-spec.json" "$spec" "$out" <<'EOF'
import json, sys
spec = json.load(open(sys.argv[1]))
spec["output"] = sys.argv[3]
json.dump(spec, open(sys.argv[2], "w"), ensure_ascii=False)
EOF
"$PYTHON" "$here/scripts/build_sota_deck.py" "$spec" >"$work/build.log" 2>&1 \
  || { echo "selfcheck: FAIL starter build"; tail -20 "$work/build.log"; exit 1; }
echo "selfcheck: starter build OK -> $out"
"$PYTHON" "$here/scripts/lint_geometry.py" "$out" >"$work/lint.log" 2>&1 \
  || { echo "selfcheck: FAIL lint"; tail -20 "$work/lint.log"; exit 1; }
tail -1 "$work/lint.log"
"$PYTHON" "$here/scripts/qa_gate.py" "$out" >"$work/gate.log" 2>&1 \
  || { echo "selfcheck: FAIL qa_gate"; tail -20 "$work/gate.log"; exit 1; }
tail -1 "$work/gate.log"
echo "selfcheck: PASS"
