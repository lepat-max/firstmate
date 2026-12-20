---
name: fe-installer
description: Install and configure the adopted front-end "ultimate" tooling stack end to end - user-level design/UX agent skills, per-project FE dependency stacks for React/Angular/Svelte (design lint, token pipeline, Storybook 11), and firstmate specialized harness profile rules in a home's config/crew-dispatch.json. Use when setting up a machine or project for the adopted FE stack, repairing or completing a skill install, or generating and validating FE crew-dispatch profiles.
user-invocable: true
---

# fe-installer

One installer for the front-end stack adopted by the design-system review board: the user-level skill layer, the per-project dependency stack, and the firstmate crew-dispatch harness profiles for FE work.

Everything is idempotent: already-installed skills and already-present dependencies are detected and skipped, so the installer is safe to re-run at any time.

## Quick start

```bash
# Preview everything that would happen, without writing or installing
~/.agents/skills/fe-installer/install.sh --dry-run

# Install/verify the user-level skill layer (default section)
~/.agents/skills/fe-installer/install.sh

# Add the adopted dependency stack to a project
~/.agents/skills/fe-installer/install.sh --project ~/code/my-app --framework react

# Ensure the four FE harness profile rules in a firstmate home
~/.agents/skills/fe-installer/install.sh --crew-dispatch ~/firstmate
```

## Section 1: skills

Installs or verifies the user-level skill layer under `<skills-root>/.agents/skills` (default root `$HOME`).

| Entry | Source | Behavior |
|---|---|---|
| fe-design | home-authored router | verified only; warned as missing (no upstream source exists) |
| frontend-design | `anthropics/skills --skill frontend-design` | `npx skills add` |
| web-artifacts-builder | `anthropics/skills --skill web-artifacts-builder` | `npx skills add` |
| webapp-testing | `anthropics/skills --skill webapp-testing` | `npx skills add` |
| impeccable | `pbakaus/impeccable` | `npx skills add`; the optional per-project design hook is `npx impeccable install` |
| emil-skills | `emilkowalski/skills` | the 23-skill motion/UX suite; refreshed when lock entries are missing |
| web-design-guidelines | `vercel-labs/agent-skills --skill web-design-guidelines` | `npx skills add` |
| a11y-debugging | chrome-devtools-mcp npm cache | copied from `~/.npm/_npx/*/node_modules/chrome-devtools-mcp/skills/a11y-debugging`; falls back to `npm pack chrome-devtools-mcp` when the cache is cold |
| product-design | MiMoCode builtin | verified under `~/.local/share/mimocode/builtin_skills` |

The nested-dir quirk: when `npx skills add` runs with the skills directory itself as cwd, skills land in `.agents/skills/.agents/skills/` and must be moved up one level.
The installer always runs the skills CLI from the skills root (the primary guard) and additionally detects and repairs any pre-existing nested copies, including stale `skills-lock.json` paths.
Fresh installs write `skills-lock.json` at the skills root, while older installs left it inside the skills directory; the installer checks both locations when reading lock entries.

## Section 2: project

`--project <dir> --framework react|angular|svelte` adds the adopted dependency stack to the project's `package.json` devDependencies, detects the package manager from lockfiles (npm, pnpm, bun), and runs its install by default (`--no-install` skips).

React and Svelte receive: `@shadcn/lint`, the stylelint stack (`stylelint` + `stylelint-config-standard`), a Tailwind class-lint plugin (`eslint-plugin-better-tailwindcss` by default, `--tailwind-plugin eslint` for `eslint-plugin-tailwindcss`), `prettier-plugin-tailwindcss` (plus `prettier` when absent), `eslint-plugin-boundaries`, `dependency-cruiser`, the token pipeline (`@terrazzo/parser`, `style-dictionary`, `@tokens-studio/sd-transforms`), and the Storybook 11 addons (`addon-a11y`, `addon-themes`, `addon-vitest`).
React additionally receives `eslint-plugin-jsx-a11y`; Svelte relies on its compiler's 42 `a11y_*` warnings instead.

Angular receives the shared enforcement stack minus the React-specific plugins: no `@shadcn/lint` (it supports React/Svelte/Vue only), no jsx-a11y, no Tailwind class plugins; the a11y lint is `@angular-eslint/eslint-plugin-template`.
Angular also prints the Material 22 note: M3 ships as CSS custom properties and M2 themes are deprecated.

Dependencies already present in `package.json` are never touched; added ones are written with keys sorted, after a `package.json.bak-fe-<timestamp>` backup.
Versions are pinned to the stack verified 2026-12-20 (`@shadcn/lint` 0.2.5, `impeccable` detector 4.13.16 via npx, Style Dictionary 5.8.1, `@terrazzo/parser` 2.11.0, Storybook addons 11.0.7, and so on); `--latest` resolves fresh versions from the npm registry instead.

After writing, the installer prints the review gates and design-system facts it encodes:

- G1 design-lint: `npx eslint "src/**/*.{ts,tsx}" --max-warnings 0 && npx stylelint "src/**/*.css" && npx impeccable detect --sarif src/` (exit 0 across all; impeccable exit 2 means findings to fix).
- G2 a11y: AxeBuilder over every route and state; pass is zero serious/critical violations.
- G3 visual: Playwright `toHaveScreenshot` baselines in-repo; baselines refresh only after an approved review.
- G4 UX-heuristics is an agent judgment pass (Nielsen-10 plus the product-design audit workflow), not a gate command.
- Tokens are authored as DTCG 2025.10 (a Community Group Report, not a W3C standard-track spec) in two tiers - primitives `--t-*`, semantics `--color-*`/`--space-*` - validated with `@terrazzo/parser` and generated with Style Dictionary into CSS custom properties.
- Motion policy: transitions over keyframes for rapidly-triggered elements, compositor-only properties, ease-out under 300ms and never ease-in for enters, a `prefers-reduced-motion` counterpart shipped with every animation, and no animation on keyboard-triggered actions.

The skills themselves own the details; see each skill's own SKILL.md (`@shadcn/lint` docs at github.com/shadcn-ui/lint, `npx impeccable --help`, the installed `animate` and `web-design-guidelines` skills).

## Section 3: crew-dispatch

`--crew-dispatch <home>` manages `<home>/config/crew-dispatch.json` and ensures the four kind-keyed FE harness profile rules, as shipped:
when the file does not exist, it is created with exactly those four rules.

1. design review / UI audit - strongest vision tier, effort xhigh.
2. visual build / restyle - strongest vision tier, effort high.
3. component wiring - high reasoning tier, effort medium.
4. mechanical edit - cheapest fast tier, effort low.

Rules are matched by their `when` text, so a home that already ships them is detected as up to date and left byte-identical.
Missing rules are prepended in canonical order (they are specific and must match before broader rules); existing rules are never modified or removed.
Drift (a rule whose `use` no longer matches the shipped profile) is reported as a warning, never auto-rewritten.

Safety mechanics: the whole file is validated with `jq` before and after any write; a malformed file is refused without writing; a timestamped `crew-dispatch.json.bak-<UTC timestamp>` backup is written before any change; and a failed post-write validation restores the file unchanged.
No change needed means no backup and no write.

`--dispatch-validate` checks only (exit non-zero when the file is malformed or rules are missing) and never writes.
`--dispatch-rule '<json>'` appends an extra validated profile block, repeatable; each block must be a JSON object with string `when`, object `use` (strings `harness`, `model`, `effort`; effort in low/medium/high/xhigh/max), and string `why`.

## All flags

| Flag | Section | Meaning |
|---|---|---|
| `--only <skills\|project\|crew-dispatch>` | all | run exactly one section |
| `--dry-run` | all | print the plan; write nothing, install nothing |
| `--force` | skills | reinstall even when already detected |
| `--skills-root <dir>` | skills | root whose `.agents/skills` is managed (default `$HOME`) |
| `--skill <name>` | skills | restrict to named entries, repeatable (entry names in the table above) |
| `--project <dir>` | project | project directory containing `package.json` |
| `--framework <react\|angular\|svelte>` | project | framework variant, required with `--project` |
| `--tailwind-plugin <better\|eslint>` | project | `eslint-plugin-better-tailwindcss` (default) or `eslint-plugin-tailwindcss` |
| `--no-install` | project | update `package.json` only, skip the package-manager install |
| `--latest` | project | resolve fresh versions from the npm registry instead of the pins |
| `--crew-dispatch <home>` | crew-dispatch | firstmate home whose `config/crew-dispatch.json` is managed |
| `--dispatch-validate` | crew-dispatch | validate only, never write |
| `--dispatch-rule '<json>'` | crew-dispatch | append one extra validated rule block, repeatable |
| `-h`, `--help` | - | full help text |
| `--version` | - | installer version |

## Examples

```bash
# One skill entry only, into a non-default skills root
install.sh --only skills --skills-root ~/testroot --skill web-design-guidelines

# Force-refresh the motion suite
install.sh --only skills --skill emil-skills --force

# Svelte project, class lint via eslint-plugin-tailwindcss, no install run
install.sh --project ~/code/svelte-app --framework svelte --tailwind-plugin eslint --no-install

# Validate a home's FE dispatch profile without writing
install.sh --only crew-dispatch --crew-dispatch ~/firstmate --dispatch-validate

# Add a custom profile block on top of the four FE rules
install.sh --crew-dispatch ~/firstmate --dispatch-rule '{"when":"The task is a chart audit.","use":{"harness":"mimo","model":"neogen/swe-max-glm-53-flash","effort":"high"},"why":"Data-ink judgment needs the vision tier."}'
```

## Exit codes and troubleshooting

Exit 0 when every requested section succeeded (warnings do not fail the run); exit 1 on usage errors, refused writes, or any failed step.

- `jq` and `npx` must be on PATH (checked up front with a clear message).
- A `npx skills add` failure prints the CLI's last output lines; re-run the single entry with `--skill <name>` to retry it alone.
- The a11y-debugging copy needs either a warm npx cache for chrome-devtools-mcp or network access for the `npm pack` fallback.
- A refused crew-dispatch write means the file is not valid JSON; fix or restore from the newest `.bak-<timestamp>` backup, then re-run.
