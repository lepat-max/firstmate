#!/usr/bin/env bash
#
# fe-installer - idempotent installer for the adopted front-end "ultimate" tooling stack.
#
# Sections:
#   skills        user-level agent skills under <skills-root>/.agents/skills
#   project       per-project FE lint/token/Storybook dependencies (React, Angular, Svelte)
#   crew-dispatch firstmate specialized harness profile rules in <home>/config/crew-dispatch.json
#
# Flag mechanics, exit codes, and examples are owned by --help and by the SKILL.md
# sitting next to this file. Stack versions were pinned 2026-12-20 against the npm
# registry (scout report data/fe-design-system-scout/report.md); --latest resolves
# fresh versions at run time instead of using the pins.

set -euo pipefail

VERSION="1.0.0"

# --------------------------------------------------------------------------
# Defaults
# --------------------------------------------------------------------------
ONLY=""
DRY_RUN=0
FORCE=0
LATEST=0
RUN_INSTALL=1
TAILWIND_PLUGIN="better"
SKILLS_ROOT="${HOME}"
PROJECT_DIR=""
FRAMEWORK=""
CREW_HOME=""
DISPATCH_VALIDATE=0
DISPATCH_RULES=()
REQUESTED_SKILLS=()

# --------------------------------------------------------------------------
# Adopted stack versions (verified against the npm registry on 2026-12-20)
# --------------------------------------------------------------------------
V_SHADCN_LINT="0.2.5"
V_STYLELINT="18.2.0"
V_STYLELINT_CONFIG_STANDARD="41.1.0"
V_ESLINT_PLUGIN_TAILWINDCSS="4.4.0"
V_ESLINT_PLUGIN_BETTER_TAILWINDCSS="4.12.0"
V_PRETTIER="3.10.3"
V_PRETTIER_PLUGIN_TAILWINDCSS="0.8.1"
V_ESLINT_PLUGIN_BOUNDARIES="7.4.5"
V_DEPENDENCY_CRUISER="18.9.1"
V_TERRAZZO_PARSER="2.11.0"
V_STYLE_DICTIONARY="5.8.1"
V_SD_TRANSFORMS="2.0.3"
V_SB_A11Y="11.0.7"
V_SB_THEMES="11.0.7"
V_SB_VITEST="11.0.7"
V_ESLINT_PLUGIN_JSX_A11Y="6.10.2"

FAILS=0

# --------------------------------------------------------------------------
# Output helpers
# --------------------------------------------------------------------------
log() { printf '%s\n' "$*"; }
ok() { printf '[ok]   %s\n' "$*"; }
skip() { printf '[skip] %s\n' "$*"; }
add() { printf '[add]  %s\n' "$*"; }
warn() { printf '[warn] %s\n' "$*" >&2; }
plan() { printf '[plan] %s\n' "$*"; }
fail() { printf '[fail] %s\n' "$*" >&2; FAILS=$((FAILS + 1)); }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "required command '$1' not found in PATH"
}

timestamp() { date -u +%Y%m%dT%H%M%SZ; }

# --------------------------------------------------------------------------
# Usage
# --------------------------------------------------------------------------
usage() {
  cat <<'USAGE'
fe-installer - idempotent installer for the adopted front-end "ultimate" tooling stack.

Usage:
  install.sh [flags]

Sections (a section runs when selected via --only, or when its input flag is given;
with no flags at all the skills section runs):
  skills          install/verify user-level agent skills in <skills-root>/.agents/skills
  project         add the adopted FE dependency stack to a project (--project)
  crew-dispatch   ensure FE harness profile rules in a firstmate home (--crew-dispatch)

Flags:
  --only <skills|project|crew-dispatch>
                  Run exactly one section.
  --dry-run       Print the full plan; write nothing, install nothing.
  --force         Reinstall skills even when already detected as installed.

Skills section:
  --skills-root <dir>
                  Root whose .agents/skills is managed (default: $HOME).
                  All npx skills installs run with this directory as cwd, which is
                  what keeps the known ".agents/skills/.agents/skills" nesting bug away.
  --skill <name>  Restrict the skills section to the named entries (repeatable).
                  Entry names: fe-design frontend-design web-artifacts-builder
                  webapp-testing impeccable emil-skills web-design-guidelines
                  a11y-debugging product-design

Project section:
  --project <dir> Project directory containing package.json (required for the section).
  --framework <react|angular|svelte>
                  Framework variant (required with --project).
  --tailwind-plugin <better|eslint>
                  Tailwind class-lint plugin: eslint-plugin-better-tailwindcss (default)
                  or eslint-plugin-tailwindcss.
  --no-install    Update package.json only; do not run the detected package manager.
  --latest        Resolve the newest version of every dependency from the npm registry
                  instead of the pinned stack versions verified 2026-12-20.

Crew-dispatch section:
  --crew-dispatch <home>
                  Firstmate home directory; manages <home>/config/crew-dispatch.json.
                  Ensures the four kind-keyed FE rules (design review, visual build,
                  component wiring, mechanical edit) exist; never modifies or removes
                  unrelated rules. Writes a timestamped .bak before any change and
                  refuses to write malformed JSON.
  --dispatch-validate
                  Validate only: report the FE rule status and exit non-zero when the
                  file is malformed or rules are missing. Never writes.
  --dispatch-rule '<json>'
                  Append one extra profile rule block (repeatable). Must be a JSON
                  object with string "when", object "use" (harness/model/effort), and
                  string "why"; validated with jq before anything is written.

Other:
  -h, --help      Show this help.
  --version       Print the installer version.

Exit codes:
  0  every requested section succeeded (warnings do not fail the run)
  1  usage error, refused write, or at least one failed step

Examples:
  install.sh --dry-run
  install.sh --only skills --skill emil-skills --skill a11y-debugging
  install.sh --project ~/code/my-app --framework react
  install.sh --project ~/code/my-app --framework svelte --tailwind-plugin eslint --no-install
  install.sh --only crew-dispatch --crew-dispatch ~/firstmate --dispatch-validate
  install.sh --crew-dispatch ~/firstmate --dispatch-rule '{"when":"...","use":{"harness":"mimo","model":"x","effort":"high"},"why":"..."}'
USAGE
}

# --------------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------------
abs_dir() {
  local dir="$1"
  ( cd "$dir" 2>/dev/null && pwd -P ) || die "directory not accessible: $dir"
}

resolve_version() {
  # $1 = package name; prints the pinned or freshly resolved version.
  local pkg="$1" pinned="$2" encoded
  if [ "$LATEST" -eq 1 ]; then
    encoded="${pkg//\//%2F}"
    local got=""
    got="$(curl -fsSL --max-time 20 "https://registry.npmjs.org/$encoded/latest" 2>/dev/null | jq -r '.version // empty' 2>/dev/null || true)"
    if [ -n "$got" ]; then
      printf '%s' "$got"
      return 0
    fi
    warn "could not resolve latest version for $pkg; falling back to pinned $pinned"
  fi
  printf '%s' "$pinned"
}

# --------------------------------------------------------------------------
# Skills section
# --------------------------------------------------------------------------
SKILLS_DIR=""

init_skills_dir() {
  SKILLS_DIR="$SKILLS_ROOT/.agents/skills"
}

skill_present() {
  [ -f "$SKILLS_DIR/$1/SKILL.md" ]
}

# fix_nested_quirk repairs the known npx-skills bug: when `npx skills add` runs with
# cwd set to the skills directory itself, skills land in .agents/skills/.agents/skills
# and must be moved up one level. Also repairs lock entries still pointing at the
# nested path after the move.
fix_nested_quirk() {
  # One pass over the nested dir: the quirk creates exactly one nesting level,
  # and a collision keeps its copy in place either way, so a loop would only
  # re-warn; a deeper mess is handled by re-running the installer.
  local nested="$SKILLS_DIR/.agents/skills"
  [ -d "$nested" ] || return 0

  local moved=0 entry name target
  for entry in "$nested"/* "$nested"/.[!.]*; do
    [ -e "$entry" ] || continue
    name="$(basename "$entry")"
    target="$SKILLS_DIR/$name"
    if [ -e "$target" ]; then
      warn "nested skill '$name' collides with an installed copy at $target; leaving nested copy in place"
    elif [ "$DRY_RUN" -eq 1 ]; then
      plan "move nested skill up one level: $entry -> $target"
    else
      mv "$entry" "$target"
      ok "moved nested skill up one level: $name"
      moved=1
    fi
  done
  if [ "$DRY_RUN" -ne 1 ]; then
    rmdir "$nested" 2>/dev/null || true
    rmdir "$SKILLS_DIR/.agents" 2>/dev/null || true
  fi

  if [ "$moved" -eq 1 ] && [ "$DRY_RUN" -ne 1 ]; then
    repair_lock_paths
  fi
}

repair_lock_paths() {
  local lock
  for lock in "$SKILLS_DIR/skills-lock.json" "$SKILLS_ROOT/skills-lock.json"; do
    [ -f "$lock" ] || continue
    local stale
    stale="$(jq -r '.skills | to_entries[] | select(.value.skillPath | startswith(".agents/skills/")) | .key' "$lock" 2>/dev/null || true)"
    [ -n "$stale" ] || continue
    local tmp name sp dir stripped
    tmp="$(mktemp "${lock%.json}.XXXXXX")"
    while IFS= read -r name; do
      [ -n "$name" ] || continue
      sp="$(jq -r --arg n "$name" '.skills[$n].skillPath' "$lock")"
      stripped="${sp#.agents/skills/}"
      dir="$SKILLS_DIR/${stripped%%/SKILL.md}"
      if [ -d "$dir" ]; then
        jq --arg n "$name" --arg p "$stripped" '.skills[$n].skillPath = $p' "$lock" > "$tmp"
        mv "$tmp" "$lock"
        ok "repaired skills-lock.json path for '$name'"
      fi
    done <<< "$stale"
    rm -f "$tmp" 2>/dev/null || true
  done
}

skills_cli_install() {
  # Runs the skills CLI from the skills root so its ./.agents/skills target
  # resolves to SKILLS_DIR (this is the primary guard against the nesting bug).
  # HOME is pinned to the skills root so the CLI's global scope lands in
  # SKILLS_DIR even when the root is a sandbox dir; -y skips the scope prompt.
  local source="$1"
  shift
  local sel=()
  [ $# -gt 0 ] && sel=(--skill "$@")
  if [ "$DRY_RUN" -eq 1 ]; then
    local cmd="npx -y skills add $source"
    [ ${#sel[@]} -gt 0 ] && cmd="$cmd ${sel[*]}"
    plan "$cmd -y   (cwd: $SKILLS_ROOT)"
    return 0
  fi
  local out
  if ! out="$( ( cd "$SKILLS_ROOT" && export HOME="$SKILLS_ROOT" && npx -y skills add "$source" ${sel[@]+"${sel[@]}"} -y </dev/null 2>&1 ) )"; then
    fail "skills install failed for source '$source'"
    printf '%s\n' "$out" | tail -n 12 >&2
    return 1
  fi
  printf '%s\n' "$out" | tail -n 3
  return 0
}

# Count emil-suite entries recorded in the lock and verify their directories exist.
emil_suite_status() {
  # Prints "total missing" (two numbers) for source emilkowalski/skills,
  # combining entries from both possible lock locations.
  local total=0 missing=0 seen=" " lock name
  for lock in "$SKILLS_DIR/skills-lock.json" "$SKILLS_ROOT/skills-lock.json"; do
    [ -f "$lock" ] || continue
    while IFS= read -r name; do
      [ -n "$name" ] || continue
      case "$seen" in *" $name "*) continue ;; esac
      seen="$seen$name "
      total=$((total + 1))
      skill_present "$name" || missing=$((missing + 1))
    done < <(jq -r '.skills | to_entries[] | select(.value.source == "emilkowalski/skills") | .key' "$lock" 2>/dev/null || true)
  done
  printf '%s %s' "$total" "$missing"
}

install_skills() {
  init_skills_dir
  log ""
  log "== Skills section (root: $SKILLS_ROOT) =="

  if [ ! -d "$SKILLS_DIR" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      plan "create $SKILLS_DIR"
    else
      mkdir -p "$SKILLS_DIR"
      ok "created $SKILLS_DIR"
    fi
  fi

  fix_nested_quirk

  local entries=(fe-design frontend-design web-artifacts-builder webapp-testing impeccable emil-skills web-design-guidelines a11y-debugging product-design)
  local entry run_it matched="" wanted
  for entry in "${entries[@]}"; do
    run_it=1
    if [ "${#REQUESTED_SKILLS[@]}" -gt 0 ]; then
      run_it=0
      for wanted in "${REQUESTED_SKILLS[@]}"; do
        if [ "$wanted" = "$entry" ]; then
          run_it=1
          matched="$matched $entry"
        fi
      done
    fi
    [ "$run_it" -eq 1 ] || continue
    install_one_skill "$entry"
  done

  for wanted in "${REQUESTED_SKILLS[@]}"; do
    case " $matched " in
      *" $wanted "*) ;;
      *) warn "--skill '$wanted' matched no entry; valid entries: ${entries[*]}" ;;
    esac
  done

  if [ "$DRY_RUN" -ne 1 ]; then
    fix_nested_quirk
    repair_lock_paths
  fi
}

install_one_skill() {
  local entry="$1"

  case "$entry" in
    fe-design)
      if skill_present fe-design; then
        skip "fe-design router already installed"
      else
        warn "fe-design router not found at $SKILLS_DIR/fe-design; it is home-authored (no upstream source), copy it manually from the adopting home"
      fi
      ;;
    frontend-design)
      if skill_present frontend-design && [ "$FORCE" -ne 1 ]; then
        skip "frontend-design already installed"
      else
        if skills_cli_install "anthropics/skills" frontend-design; then ok "frontend-design installed/refreshed"; else fail "frontend-design install failed"; fi
      fi
      ;;
    web-artifacts-builder)
      if skill_present web-artifacts-builder && [ "$FORCE" -ne 1 ]; then
        skip "web-artifacts-builder already installed"
      else
        if skills_cli_install "anthropics/skills" web-artifacts-builder; then ok "web-artifacts-builder installed/refreshed"; else fail "web-artifacts-builder install failed"; fi
      fi
      ;;
    webapp-testing)
      if skill_present webapp-testing && [ "$FORCE" -ne 1 ]; then
        skip "webapp-testing already installed"
      else
        if skills_cli_install "anthropics/skills" webapp-testing; then ok "webapp-testing installed/refreshed"; else fail "webapp-testing install failed"; fi
      fi
      ;;
    impeccable)
      if skill_present impeccable && [ "$FORCE" -ne 1 ]; then
        skip "impeccable already installed"
      else
        if skills_cli_install "pbakaus/impeccable"; then ok "impeccable installed/refreshed"; else fail "impeccable install failed"; fi
      fi
      log "       note: optional design hook + PRODUCT.md/DESIGN.md wiring: npx impeccable install (per project)"
      ;;
    emil-skills)
      install_emil_suite
      ;;
    web-design-guidelines)
      if skill_present web-design-guidelines && [ "$FORCE" -ne 1 ]; then
        skip "web-design-guidelines already installed"
      else
        if skills_cli_install "vercel-labs/agent-skills" web-design-guidelines; then ok "web-design-guidelines installed/refreshed"; else fail "web-design-guidelines install failed"; fi
      fi
      ;;
    a11y-debugging)
      install_a11y_debugging
      ;;
    product-design)
      local builtin_path
      builtin_path="$(ls -d "$HOME"/.local/share/mimocode/builtin_skills/*/skills/product-design/SKILL.md 2>/dev/null | sort -V | tail -n 1 || true)"
      if [ -n "$builtin_path" ]; then
        skip "product-design present as MiMoCode builtin ($builtin_path)"
      else
        warn "product-design builtin not found under ~/.local/share/mimocode/builtin_skills; it ships with MiMoCode and cannot be installed from elsewhere"
      fi
      ;;
    *)
      fail "unknown skill entry '$entry'"
      ;;
  esac
}

install_emil_suite() {
  local status total missing
  status="$(emil_suite_status)"
  total="${status%% *}"
  missing="${status##* }"

  if [ "$total" -eq 0 ]; then
    if skills_cli_install "emilkowalski/skills"; then ok "emilkowalski/skills suite installed"; else fail "emilkowalski/skills install failed"; fi
    return 0
  fi

  if [ "$missing" -gt 0 ] || [ "$FORCE" -eq 1 ]; then
    log "       emil suite: $total recorded, $missing missing; refreshing the suite"
    if skills_cli_install "emilkowalski/skills"; then ok "emilkowalski/skills suite refreshed"; else fail "emilkowalski/skills refresh failed"; fi
    return 0
  fi

  if [ "$total" -ne 23 ]; then
    log "       emil suite complete per lock ($total skills; upstream currently ships 23 - run with --force to refresh)"
  fi
  skip "emilkowalski/skills suite already installed ($total skills)"
}

install_a11y_debugging() {
  if skill_present a11y-debugging && [ "$FORCE" -ne 1 ]; then
    skip "a11y-debugging already installed"
    return 0
  fi

  local cache_dir src=""
  while IFS= read -r cache_dir; do
    [ -n "$cache_dir" ] || continue
    if [ -f "$cache_dir/skills/a11y-debugging/SKILL.md" ]; then
      src="$cache_dir/skills/a11y-debugging"
      break
    fi
  done < <(find "$HOME/.npm/_npx" -maxdepth 3 -type d -name chrome-devtools-mcp 2>/dev/null | sort)

  if [ -z "$src" ] && [ "$DRY_RUN" -ne 1 ]; then
    log "       a11y-debugging not in the npx cache; fetching chrome-devtools-mcp via npm pack"
    local packdir
    packdir="$(mktemp -d)"
    if ( cd "$packdir" && npm pack chrome-devtools-mcp >/dev/null 2>&1 ) && tar -xzf "$packdir"/chrome-devtools-mcp-*.tgz -C "$packdir" package/skills/a11y-debugging 2>/dev/null; then
      src="$packdir/package/skills/a11y-debugging"
    else
      rm -rf "$packdir"
    fi
  elif [ -z "$src" ] && [ "$DRY_RUN" -eq 1 ]; then
    plan "npm pack chrome-devtools-mcp into a temp dir and extract skills/a11y-debugging"
  fi

  if [ -z "$src" ]; then
    fail "a11y-debugging source not found: no chrome-devtools-mcp in the npx cache and npm pack failed"
    return 1
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    plan "copy $src -> $SKILLS_DIR/a11y-debugging"
    return 0
  fi

  mkdir -p "$SKILLS_DIR/a11y-debugging"
  if cp -R "$src/." "$SKILLS_DIR/a11y-debugging/"; then
    ok "a11y-debugging copied from chrome-devtools-mcp npm cache"
  else
    fail "copying a11y-debugging failed"
    return 1
  fi
}

# --------------------------------------------------------------------------
# Project section
# --------------------------------------------------------------------------
detect_package_manager() {
  # $1 = project dir; prints the detected manager.
  local dir="$1"
  if [ -f "$dir/pnpm-lock.yaml" ]; then
    printf 'pnpm'
  elif [ -f "$dir/bun.lockb" ] || [ -f "$dir/bun.lock" ]; then
    printf 'bun'
  elif [ -f "$dir/yarn.lock" ]; then
    warn "yarn.lock found; yarn is outside the supported set (npm/pnpm/bun) - using npm commands"
    printf 'npm'
  elif [ -f "$dir/package-lock.json" ]; then
    printf 'npm'
  else
    warn "no lockfile found in $dir; defaulting to npm"
    printf 'npm'
  fi
}

framework_deps() {
  # Appends "pkg version" pairs for the framework to global DEPS.
  local fw="$1"
  local tailwind_pkg tailwind_ver
  if [ "$TAILWIND_PLUGIN" = "eslint" ]; then
    tailwind_pkg="eslint-plugin-tailwindcss"
    tailwind_ver="$V_ESLINT_PLUGIN_TAILWINDCSS"
  else
    tailwind_pkg="eslint-plugin-better-tailwindcss"
    tailwind_ver="$V_ESLINT_PLUGIN_BETTER_TAILWINDCSS"
  fi

  # Shared enforcement stack (stylelint, layers, tokens, Storybook).
  DEPS+=("stylelint" "$V_STYLELINT")
  DEPS+=("stylelint-config-standard" "$V_STYLELINT_CONFIG_STANDARD")
  DEPS+=("eslint-plugin-boundaries" "$V_ESLINT_PLUGIN_BOUNDARIES")
  DEPS+=("dependency-cruiser" "$V_DEPENDENCY_CRUISER")
  DEPS+=("@terrazzo/parser" "$V_TERRAZZO_PARSER")
  DEPS+=("style-dictionary" "$V_STYLE_DICTIONARY")
  DEPS+=("@tokens-studio/sd-transforms" "$V_SD_TRANSFORMS")
  DEPS+=("@storybook/addon-a11y" "$V_SB_A11Y")
  DEPS+=("@storybook/addon-themes" "$V_SB_THEMES")
  DEPS+=("@storybook/addon-vitest" "$V_SB_VITEST")

  case "$fw" in
    react)
      DEPS+=("@shadcn/lint" "$V_SHADCN_LINT")
      DEPS+=("$tailwind_pkg" "$tailwind_ver")
      DEPS+=("prettier-plugin-tailwindcss" "$V_PRETTIER_PLUGIN_TAILWINDCSS")
      DEPS+=("eslint-plugin-jsx-a11y" "$V_ESLINT_PLUGIN_JSX_A11Y")
      ;;
    svelte)
      DEPS+=("@shadcn/lint" "$V_SHADCN_LINT")
      DEPS+=("$tailwind_pkg" "$tailwind_ver")
      DEPS+=("prettier-plugin-tailwindcss" "$V_PRETTIER_PLUGIN_TAILWINDCSS")
      log "       note: Svelte compiler ships 42 a11y_* warnings; jsx-a11y is React-only and is not added"
      ;;
    angular)
      # @shadcn/lint supports React/Svelte/Vue only (scout report 3.5), and the
      # Tailwind class plugins are React/Svelte tooling; the Angular a11y lint
      # lives in @angular-eslint/eslint-plugin-template.
      DEPS+=("@angular-eslint/eslint-plugin-template" "latest")
      ;;
  esac
}

print_gates() {
  local fw="$1"
  log ""
  log "   Review gates (from the adopted design-system scout report):"
  log "   G1 design-lint : npx eslint \"src/**/*.{ts,tsx}\" --max-warnings 0 && npx stylelint \"src/**/*.css\" && npx impeccable detect --sarif src/"
  log "                    pass = exit 0 across all three; impeccable exit 2 = findings to fix"
  log "   G2 a11y        : npx playwright test a11y.spec.ts  (AxeBuilder over every route/state)"
  log "                    pass = 0 serious/critical violations"
  log "   G3 visual      : npx playwright test visual.spec.ts (toHaveScreenshot baselines in-repo)"
  log "                    pass = no diffs beyond thresholds; refresh baselines only after an approved review"
  if [ "$fw" != "angular" ]; then
    log "   G1 uses @shadcn/lint ($V_SHADCN_LINT): declare per-component allowances; its errors state the design-system fix."
  else
    log "   Angular: @shadcn/lint does not support Angular (React/Svelte/Vue only); the a11y lint is @angular-eslint/eslint-plugin-template."
    log "   Angular Material 22+ ships the M3 token system as CSS custom properties (M2 themes are deprecated); theme with M3 CSS vars."
  fi
  log "   G4 UX-heuristics is an agent judgment pass (Nielsen-10 + product-design audit), not a gate command."
  log "   Motion policy: transitions not keyframes for rapidly-triggered elements; compositor-only properties;"
  log "   ease-out under 300ms and never ease-in for enters; every animation ships its prefers-reduced-motion"
  log "   counterpart; keyboard-triggered actions never animate."
  log "   Tokens: author DTCG 2025.10 (Community Group Report - not a W3C standard-track spec) as two tiers"
  log "   (primitives --t-*, semantics --color-*/--space-*); validate with @terrazzo/parser; generate with"
  log "   Style Dictionary + @tokens-studio/sd-transforms into CSS custom properties."
}

install_project_deps() {
  log ""
  log "== Project section ($PROJECT_DIR, framework: $FRAMEWORK) =="

  [ -f "$PROJECT_DIR/package.json" ] || { fail "no package.json in $PROJECT_DIR"; return 1; }
  jq -e . "$PROJECT_DIR/package.json" >/dev/null 2>&1 || { fail "package.json in $PROJECT_DIR is not valid JSON"; return 1; }

  local pm
  pm="$(detect_package_manager "$PROJECT_DIR")"
  log "   package manager: $pm"

  DEPS=()
  framework_deps "$FRAMEWORK"

  # Resolve versions (pins, or fresh when --latest).
  local resolved=() i pkg pinned ver
  for ((i = 0; i < ${#DEPS[@]}; i += 2)); do
    pkg="${DEPS[$i]}"
    pinned="${DEPS[$((i + 1))]}"
    ver="$(resolve_version "$pkg" "$pinned")"
    resolved+=("$pkg" "$ver")
  done

  # Prettier is required by prettier-plugin-tailwindcss; add it only when absent.
  if [ "$FRAMEWORK" != "angular" ]; then
    if ! jq -e --arg p prettier '(.dependencies[$p] // .devDependencies[$p]) != null' "$PROJECT_DIR/package.json" >/dev/null 2>&1; then
      resolved+=("prettier" "$(resolve_version prettier "$V_PRETTIER")")
    fi
  fi

  # Storybook core check (addons alone do nothing without it).
  if ! jq -e --arg p storybook '(.dependencies[$p] // .devDependencies[$p]) != null' "$PROJECT_DIR/package.json" >/dev/null 2>&1; then
    log "   note: Storybook core not present; the addons are staged for when Storybook 11 is wired (npx storybook@latest init)"
  fi

  local to_add=() idx pkg2 ver2
  for ((idx = 0; idx < ${#resolved[@]}; idx += 2)); do
    pkg2="${resolved[$idx]}"
    ver2="${resolved[$((idx + 1))]}"
    if jq -e --arg p "$pkg2" '(.dependencies[$p] // .devDependencies[$p]) != null' "$PROJECT_DIR/package.json" >/dev/null 2>&1; then
      skip "$pkg2 already in package.json"
    else
      to_add+=("$pkg2" "$ver2")
      add "$pkg2@$ver2"
    fi
  done

  if [ "${#to_add[@]}" -eq 0 ]; then
    log "   nothing to add; package.json already carries the adopted stack"
    print_gates "$FRAMEWORK"
    return 0
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    plan "backup $PROJECT_DIR/package.json -> package.json.bak-fe-<timestamp>"
    plan "add ${#to_add[@]} devDependencies... (listed above) via jq"
    if [ "$RUN_INSTALL" -eq 1 ]; then
      plan "( cd $PROJECT_DIR && $pm install )"
    else
      plan "--no-install: skipping $pm install"
    fi
    print_gates "$FRAMEWORK"
    return 0
  fi

  local backup
  backup="$PROJECT_DIR/package.json.bak-fe-$(timestamp)"
  cp -p "$PROJECT_DIR/package.json" "$backup" || { fail "could not back up package.json"; return 1; }
  ok "backed up package.json -> $backup"

  local updates tmp
  updates="{}"
  for ((idx = 0; idx < ${#to_add[@]}; idx += 2)); do
    updates="$(jq -cn --argjson u "$updates" --arg k "${to_add[$idx]}" --arg v "${to_add[$((idx + 1))]}" '$u + {($k): $v}')"
  done

  tmp="$(mktemp "$PROJECT_DIR/.package.json.XXXXXX")"
  if jq --argjson updates "$updates" '.devDependencies = (((.devDependencies // {}) + $updates) | to_entries | sort_by(.key) | from_entries)' "$PROJECT_DIR/package.json" > "$tmp"; then
    mv "$tmp" "$PROJECT_DIR/package.json"
    ok "added ${#to_add[@]} devDependencies (keys sorted)"
  else
    rm -f "$tmp"
    fail "package.json update failed; original preserved (backup: $backup)"
    return 1
  fi

  if [ "$RUN_INSTALL" -eq 1 ]; then
    log "   running: $pm install (in $PROJECT_DIR)"
    if ( cd "$PROJECT_DIR" && "$pm" install ); then
      ok "$pm install completed"
    else
      fail "$pm install failed; package.json edits remain (backup: $backup)"
      return 1
    fi
  else
    log "   --no-install: run '$pm install' in $PROJECT_DIR when ready"
  fi

  print_gates "$FRAMEWORK"
}

# --------------------------------------------------------------------------
# Crew-dispatch section
# --------------------------------------------------------------------------
FE_RULES_JSON='[
  {
    "when": "The task is a design review, UI audit, or visual-quality judgment (analysis, no implementation).",
    "use": { "harness": "mimo", "model": "neogen/swe-max-glm-53-flash", "effort": "xhigh" },
    "why": "Review and audit are ambiguous judgment work; standing effort policy assigns xhigh to ambiguous design work and the max tier is the strongest multimodal reasoner available."
  },
  {
    "when": "The task builds or restyles a page, screen, dashboard, or visual surface, or applies the design system (charte) to new UI.",
    "use": { "harness": "mimo", "model": "neogen/swe-max-glm-53-flash", "effort": "high" },
    "why": "Taste-sensitive implementation keeps the strongest vision tier; effort high because the intent is more explicit than an open review."
  },
  {
    "when": "The task builds or wires components against an existing design system, component library, or mock app shell.",
    "use": { "harness": "mimo", "model": "neogen/swe-high-glm-53-flash", "effort": "medium" },
    "why": "Explicit, well-understood work with tokens and patterns already fixed; the high reasoning tier is ample and cheaper."
  },
  {
    "when": "The task is a mechanical front-end edit: rote rename, spacing or copy sweep, class swap, or asset swap.",
    "use": { "harness": "mimo", "model": "neogen/swe-low-glm-53-flash", "effort": "low" },
    "why": "Low-ambiguity edits do not need design reasoning; cheapest fast profile."
  }
]'
FE_MARKS=("design review, UI audit" "builds or restyles a page" "builds or wires components" "mechanical front-end edit")
FE_NAMES=("design review" "visual build" "component wiring" "mechanical edit")

crew_config_path() { printf '%s/config/crew-dispatch.json' "$CREW_HOME"; }

valid_rule_block() {
  # $1 = JSON block; 0 when the block is a well-formed profile rule.
  local block="$1"
  jq -e 'type == "object"
    and (.when | type == "string" and length > 0)
    and (.use | type == "object")
    and ((.use.harness // "") | type == "string")
    and ((.use.model // "") | type == "string")
    and ((.use.effort // "") | type == "string")
    and ((.use.effort // "low") | IN("low", "medium", "high", "xhigh", "max"))
    and (.why | type == "string" and length > 0)' <<< "$block" >/dev/null 2>&1
}

fe_rule_status() {
  # Prints one line per canonical FE rule: "<name> present|missing|drift".
  local config="$1"
  local whens
  whens="$(jq -r '[.rules[]?.when] | join("\n")' "$config" 2>/dev/null || printf '')"
  local i mark name rule_json canon_use found_use
  for i in 0 1 2 3; do
    mark="${FE_MARKS[$i]}"
    name="${FE_NAMES[$i]}"
    rule_json="$(jq -c ".[$i]" <<< "$FE_RULES_JSON")"
    if printf '%s' "$whens" | grep -qF "$mark"; then
      canon_use="$(jq -c '.use' <<< "$rule_json")"
      found_use="$(jq -c --arg m "$mark" '[.rules[] | select(.when | contains($m))][0].use' "$config")"
      if [ "$canon_use" = "$found_use" ]; then
        printf '%s present\n' "$name"
      else
        printf '%s drift\n' "$name"
      fi
    else
      printf '%s missing\n' "$name"
    fi
  done
}

run_crew_dispatch() {
  log ""
  log "== Crew-dispatch section (home: $CREW_HOME) =="
  need_cmd jq

  local config
  config="$(crew_config_path)"

  if [ ! -f "$config" ]; then
    if [ "$DISPATCH_VALIDATE" -eq 1 ]; then
      fail "$config does not exist"
      return 1
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
      plan "create $config with the four kind-keyed FE rules"
      return 0
    fi
    mkdir -p "$CREW_HOME/config"
    printf '{\n  "rules": %s\n}\n' "$(jq -c . <<< "$FE_RULES_JSON")" > "$config"
    ok "created $config with the four FE rules"
    return 0
  fi

  if ! jq -e '.rules | type == "array"' "$config" >/dev/null 2>&1; then
    fail "$config is missing or malformed (jq cannot validate it); refusing to write anything"
    return 1
  fi

  local status_line statuses=()
  while IFS= read -r status_line; do
    statuses+=("$status_line")
    log "   $status_line"
  done < <(fe_rule_status "$config")

  local missing_count=0 drift_count=0 s
  for s in "${statuses[@]}"; do
    case "$s" in
      *" missing") missing_count=$((missing_count + 1)) ;;
      *" drift") drift_count=$((drift_count + 1)) ;;
    esac
  done
  [ "$drift_count" -gt 0 ] && warn "$drift_count FE rule(s) drifted from the shipped profile; existing rules are never modified - fix by hand or remove the rule so the installer can re-add it"

  # Extra rule blocks requested on the command line.
  local extra="[]" block
  for block in "${DISPATCH_RULES[@]}"; do
    if ! valid_rule_block "$block"; then
      fail "invalid --dispatch-rule block (needs when/use.harness/use.model/use.effort/why): $block"
      return 1
    fi
    extra="$(jq -c --argjson b "$block" '. + [$b]' <<< "$extra")"
  done

  local missing_json="[]" i rule_json
  for i in 0 1 2 3; do
    case "${statuses[$i]}" in
      *" missing")
        rule_json="$(jq -c ".[$i]" <<< "$FE_RULES_JSON")"
        missing_json="$(jq -c --argjson r "$rule_json" '. + [$r]' <<< "$missing_json")"
        ;;
    esac
  done

  if [ "$DISPATCH_VALIDATE" -eq 1 ]; then
    if [ "$missing_count" -gt 0 ]; then
      fail "validation failed: $missing_count FE rule(s) missing from $config"
      return 1
    fi
    ok "validation passed: all four FE rules present in $config"
    return 0
  fi

  if [ "$missing_count" -eq 0 ] && [ "$(jq -c 'length' <<< "$extra")" = "0" ]; then
    log "   no changes needed; $config left untouched (no backup written)"
    return 0
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    plan "backup $config -> crew-dispatch.json.bak-<timestamp>"
    plan "prepend $missing_count missing FE rule(s) before existing rules; append $(jq 'length' <<< "$extra") extra rule(s) at the end"
    return 0
  fi

  local backup
  backup="$config.bak-$(timestamp)"
  cp -p "$config" "$backup" || { fail "could not back up $config"; return 1; }
  ok "backed up $config -> $backup"

  local tmp
  tmp="$(mktemp "$CREW_HOME/config/.crew-dispatch.XXXXXX")"
  if jq --argjson fe "$missing_json" --argjson extra "$extra" '.rules = ($fe + .rules + $extra)' "$config" > "$tmp"; then
    if jq -e '.rules | type == "array"' "$tmp" >/dev/null 2>&1; then
      mv "$tmp" "$config"
      ok "wrote $config (FE rules prepended in canonical order, extra rules appended; existing rules untouched)"
    else
      rm -f "$tmp"
      fail "post-write validation failed; $config unchanged (backup: $backup)"
      return 1
    fi
  else
    rm -f "$tmp"
    fail "jq merge failed; $config unchanged (backup: $backup)"
    return 1
  fi
}

# --------------------------------------------------------------------------
# Argument parsing and main
# --------------------------------------------------------------------------
main() {
  while [ $# -gt 0 ]; do
    case "$1" in
      --only)
        [ $# -ge 2 ] || die "--only requires a value"
        ONLY="$2"; shift 2 ;;
      --dry-run) DRY_RUN=1; shift ;;
      --force) FORCE=1; shift ;;
      --latest) LATEST=1; shift ;;
      --no-install) RUN_INSTALL=0; shift ;;
      --tailwind-plugin)
        [ $# -ge 2 ] || die "--tailwind-plugin requires a value"
        TAILWIND_PLUGIN="$2"; shift 2 ;;
      --project)
        [ $# -ge 2 ] || die "--project requires a value"
        PROJECT_DIR="$2"; shift 2 ;;
      --framework)
        [ $# -ge 2 ] || die "--framework requires a value"
        FRAMEWORK="$2"; shift 2 ;;
      --crew-dispatch)
        [ $# -ge 2 ] || die "--crew-dispatch requires a value"
        CREW_HOME="$2"; shift 2 ;;
      --dispatch-validate) DISPATCH_VALIDATE=1; shift ;;
      --dispatch-rule)
        [ $# -ge 2 ] || die "--dispatch-rule requires a JSON block"
        DISPATCH_RULES+=("$2"); shift 2 ;;
      --skill)
        [ $# -ge 2 ] || die "--skill requires a name"
        REQUESTED_SKILLS+=("$2"); shift 2 ;;
      --skills-root)
        [ $# -ge 2 ] || die "--skills-root requires a value"
        SKILLS_ROOT="$2"; shift 2 ;;
      -h|--help) usage; exit 0 ;;
      --version) printf 'fe-installer %s\n' "$VERSION"; exit 0 ;;
      *) die "unknown flag: $1 (see --help)" ;;
    esac
  done

  case "$ONLY" in
    ""|skills|project|crew-dispatch) ;;
    *) die "--only must be one of: skills, project, crew-dispatch" ;;
  esac
  case "$TAILWIND_PLUGIN" in
    better|eslint) ;;
    *) die "--tailwind-plugin must be 'better' or 'eslint'" ;;
  esac

  # Which sections run.
  local run_skills=0 run_project=0 run_crew=0
  if [ -n "$ONLY" ]; then
    case "$ONLY" in
      skills) run_skills=1 ;;
      project) run_project=1 ;;
      crew-dispatch) run_crew=1 ;;
    esac
  else
    run_skills=1
    [ -n "$PROJECT_DIR" ] && run_project=1
    [ -n "$CREW_HOME" ] && run_crew=1
  fi

  [ "$run_skills" -eq 0 ] || need_cmd npx
  [ "$run_project" -eq 0 ] || need_cmd jq
  [ "$run_crew" -eq 0 ] || need_cmd jq

  if [ "$run_project" -eq 1 ]; then
    [ -n "$PROJECT_DIR" ] || die "--only project requires --project <dir>"
    [ -n "$FRAMEWORK" ] || die "--project requires --framework <react|angular|svelte>"
    case "$FRAMEWORK" in react|angular|svelte) ;; *) die "--framework must be react, angular, or svelte" ;; esac
    PROJECT_DIR="$(abs_dir "$PROJECT_DIR")"
  fi

  if [ "$run_crew" -eq 1 ]; then
    [ -n "$CREW_HOME" ] || die "--only crew-dispatch requires --crew-dispatch <home>"
    CREW_HOME="$(abs_dir "$CREW_HOME")"
  fi

  if [ "$run_skills" -eq 1 ]; then
    SKILLS_ROOT="$(abs_dir "$SKILLS_ROOT")"
    install_skills
  fi
  if [ "$run_project" -eq 1 ]; then
    install_project_deps || true
  fi
  if [ "$run_crew" -eq 1 ]; then
    run_crew_dispatch || true
  fi

  log ""
  if [ "$FAILS" -gt 0 ]; then
    log "fe-installer finished with $FAILS failure(s)."
    exit 1
  fi
  if [ "$DRY_RUN" -eq 1 ]; then
    log "dry run complete; nothing was written or installed."
  else
    log "fe-installer finished successfully."
  fi
}

main "$@"
