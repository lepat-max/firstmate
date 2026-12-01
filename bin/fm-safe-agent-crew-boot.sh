#!/bin/sh
# fm-safe-agent-crew-boot.sh - the in-sandbox crew boot wrapper for the
# safe-agent harness (crewmate/scout adapter).
#
# bin/fm-safe-agent-crew.sh uploads this script into the sandbox at
# /sandbox/scratch/safe-agent-crew-boot and launches it as the FOREGROUND
# command of `sandbox exec --tty` (the runtime allocates the pty outside the
# sandbox and keeps the session alive across client disconnects, so the task
# pane carries the crew session while it works). The task brief is the boot
# input (uploaded by the driver as /sandbox/scratch/<label>-boot.md - the
# prompt never travels as an --env value: the CLI refuses any --env value
# over 8,192 characters or containing a newline), and steering arrives
# through the durable exchange inbox - never keystrokes.
#
# Boot modes (SAFE_AGENT_CREW_BOOT_MODE, set at create by the driver from
# FM_BACKEND_SANDBOX_CREW_BOOT_MODE; default tui):
#   tui      - the default. The agent TUI runs in the foreground of the
#              sandbox console with the boot prompt as its initial
#              instruction (delivered by file/stdin, never inline as argv -
#              a multi-KB prompt in a path slot is fatal: the mimo TUI
#              resolves its positional as the project directory and dies
#              with ENAMETOOLONG at realpathSync before the TUI renders).
#              The TUI is a rendering surface, never a new control plane:
#              exchange reporting (status record, output-record markers,
#              inbox drain) stays file-based and unchanged, and no path
#              here types into the TUI. A blocking prompt inside a sandbox
#              in tui mode is a defect (the permission backstops below).
#   headless - the opt-out. The boot prompt runs through the delegate
#              stream `mimo run --format <fmt> "<prompt>"`, one run per
#              record, exactly as every steering record runs below.
# An unknown value refuses loudly before anything runs - a typoed mode must
# never silently degrade the dispatch. The TUI command is
# SAFE_AGENT_CREW_TUI_CMD when set (validated present); otherwise the first
# available of pi/mimo is used - pi first, the compat-matrix-proven TUI.
# A tui boot whose TUI cannot resolve is a loud refusal, never a silent
# headless fall-through of a task dispatched as tui.
#
# Sequence:
#   1. cd into the task worktree (/sandbox/worktree/<label>, the per-task
#      bind of the task worktree - the image's /sandbox/worktree itself is
#      the OpenShell workspace root and refuses a mount).
#   2. Reattach git (SAFE_AGENT_CREW_GIT_* set at create by the driver):
#      a linked worktree's host gitdir lives in the bound common dir, so the
#      wrapper exports GIT_DIR/GIT_COMMON_DIR/GIT_WORK_TREE and marks the
#      bound paths safe, making the crew's commits the host worktree's own.
#   3. Write status=running, then present the boot prompt: the agent TUI
#      (tui mode, the default) or the delegate stream (headless).
#   4. Drain the steering inbox: every record found by the fixed-interval
#      drain poll becomes one follow-up `mimo run` with the record's text
#      (the doorbell is only a delivery confirmation, never a wake-up
#      signal). The drain is mode-agnostic and keeps running after a tui
#      boot's TUI exits. firstmate's fm-task-inbox.v1 .msg records are
#      acknowledged by moving them to inbox/handled/ (the worker's
#      acknowledgement contract, which firstmate's sequence allocation
#      scans; never executed/); legacy timestamp-first-line .md records
#      are archived to executed/. A record moves only after its run
#      succeeds, so a failed steer stays in the inbox for the relaunch
#      path; a record that vanishes mid-drain was acknowledged by the
#      worker, which consumes records mid-run (this wrapper only
#      re-drains on relaunch).
#   5. After the drain wait elapses with no new steering, append status=done
#      (or failed, when a run exited nonzero - a failed run exits
#      immediately, leaving its record and the undrained steering in the
#      inbox for the relaunch path) and exit. The status record is
#      append-only: the worker appends its own status history, and the
#      host-side mirror reads the last line.
#
# Resume (argv 2 = 1, passed by the driver when the sandbox already exists):
# the boot prompt already ran in the persisted session, so the wrapper skips
# it in BOTH modes and goes straight to the drain - pending steering is
# executed, and the crew continues its task.
#
# The sandbox persists after this process exits: the persisted scratch and
# worktree survive for the relaunch path, which reattaches to them instead
# of losing the crew session's home.

set -eu

# The pane's typed doorbell (the standard inbox ring) lands in the exec pty's
# input queue, never in a consumer: the boot process reads no stdin, so a
# typed line is discarded harmlessly (it may echo into the pane and be read
# by the pane's shell after the exec ends, the ring's documented residual
# race). The exchange drain is the only steering transport.
exec 0</dev/null

prog=safe-agent-crew-boot
label=${1:-}
resume=${2:-0}
[ -n "$label" ] || { printf '%s: task label required\n' "$prog" >&2; exit 2; }

task_root=${SAFE_AGENT_CREW_TASK_ROOT:-/sandbox/exchange}
task_dir="$task_root/$label"
fmt=${SAFE_AGENT_CREW_FORMAT:-json}
drain_wait=${SAFE_AGENT_CREW_DRAIN_WAIT:-300}
poll_interval=${SAFE_AGENT_CREW_POLL_INTERVAL:-5}
# Boot mode (SAFE_AGENT_CREW_BOOT_MODE, the driver passes it at create):
# tui (the default - the agent TUI in the console foreground) or headless
# (the delegate stream). Unknown values refuse loudly before anything runs -
# a typoed mode must never silently degrade the dispatch.
boot_mode=${SAFE_AGENT_CREW_BOOT_MODE:-tui}
case $boot_mode in
  tui|headless) ;;
  *) printf '%s: unknown SAFE_AGENT_CREW_BOOT_MODE %s (tui or headless)\n' "$prog" "$boot_mode" >&2; exit 2 ;;
esac
# The TUI command (tui mode only): SAFE_AGENT_CREW_TUI_CMD overrides;
# otherwise the first available of pi/mimo is used - pi-first, the
# compat-matrix-proven TUI. Validated present: a TUI command that cannot
# resolve is a loud refusal, never a silent headless fall-through of a task
# dispatched as tui.
tui_cmd=
if [ "$boot_mode" = tui ]; then
  tui_cmd=${SAFE_AGENT_CREW_TUI_CMD:-}
  if [ -n "$tui_cmd" ]; then
    command -v "$tui_cmd" >/dev/null 2>&1 \
      || { printf '%s: SAFE_AGENT_CREW_TUI_CMD not found: %s\n' "$prog" "$tui_cmd" >&2; exit 2; }
  else
    for tui_cmd in pi mimo; do
      command -v "$tui_cmd" >/dev/null 2>&1 && break
      tui_cmd=
    done
    [ -n "$tui_cmd" ] \
      || { printf '%s: tui boot mode requires an agent TUI (set SAFE_AGENT_CREW_TUI_CMD; pi/mimo not found)\n' "$prog" >&2; exit 2; }
  fi
fi
case $resume in
  0|1) ;;
  *) printf '%s: unknown resume flag %s (0 or 1)\n' "$prog" "$resume" >&2; exit 2 ;;
esac

# The boot prompt transport: the driver uploads the dispatch's boot record
# into the scratch mount and places it at /sandbox/scratch/<label>-boot.md
# (an exec step proves the file before the launch). The prompt is the
# record's line 2+ - line 1 is the record's UTC timestamp. On resume the
# boot record already ran, so it is not required.
boot_file=${SAFE_AGENT_CREW_BOOT_FILE:-/sandbox/scratch/$label-boot.md}
prompt=
if [ "$resume" = 0 ]; then
  if [ -f "$boot_file" ]; then
    prompt=$(sed -n '2,$p' "$boot_file")
  fi
  [ -n "$prompt" ] \
    || { printf '%s: no boot prompt (%s missing or carries no prompt below its timestamp line)\n' "$prog" "$boot_file" >&2; exit 2; }
fi

# TMPDIR: the driver sets it to the scratch mount at create (the runtime's
# tmp-only delete exemption then covers /sandbox/scratch and /tmp for
# resolvable literal delete paths). The fallback keeps the same posture for
# a sandbox created without the env: scratch is the image's declared
# writable scratch mount.
: "${TMPDIR:=/sandbox/scratch}"
export TMPDIR

# MIMOCODE_HOME: the driver sets it to the scratch home at create, where the
# crew runtime permission profile is uploaded (config/mimocode.json). The
# exec session's env is synthesized (the image's Dockerfile ENV is not
# inherited), so the fallback keeps the same posture for a sandbox created
# without the env.
: "${MIMOCODE_HOME:=/sandbox/scratch/mimocode-home}"
export MIMOCODE_HOME

# The Firstmate-owned harness identity marker (bin/fm-harness.sh's safe-agent
# arm): processes inside the sandbox detect as safe-agent rather than as the
# delegate runtime (mimo), whose own MIMOCODE marker this outranks. The task
# env the driver passes at create corroborates it.
FM_SAFE_AGENT_HARNESS=safe-agent
export FM_SAFE_AGENT_HARNESS

# The permission backstops (the driver passes both at create; the fallback
# keeps the same posture for a sandbox created without the env).
# MIMOCODE_AUTO_APPROVE_DELETE=1 covers the bash_delete forced-ask class (a
# config allow cannot satisfy a forced-ask: rules there can only deny), and
# MIMOCODE_SKIP_ALL_FORCED_ASK_TIMEOUT_MS=60000 auto-rejects any
# still-unanswered ask after 60s instead of parking the session forever.
: "${MIMOCODE_AUTO_APPROVE_DELETE:=1}"
export MIMOCODE_AUTO_APPROVE_DELETE
: "${MIMOCODE_SKIP_ALL_FORCED_ASK_TIMEOUT_MS:=60000}"
export MIMOCODE_SKIP_ALL_FORCED_ASK_TIMEOUT_MS

command -v mimo >/dev/null 2>&1 \
  || { printf '%s: required command not found: mimo\n' "$prog" >&2; exit 1; }
command -v tee >/dev/null 2>&1 \
  || { printf '%s: required command not found: tee\n' "$prog" >&2; exit 1; }

# Git reattachment (see header step 2): export the GIT_* trio only when the
# driver's create env provided it, and mark every bound path safe - the
# bind remaps the repository's host path, which git would otherwise refuse
# as a dubious ownership. Without a provided trio (no git, or a layout the
# driver refused at launch) nothing is exported.
if [ -n "${SAFE_AGENT_CREW_GIT_DIR:-}" ]; then
  GIT_DIR=$SAFE_AGENT_CREW_GIT_DIR
  GIT_COMMON_DIR=$SAFE_AGENT_CREW_GIT_COMMON_DIR
  GIT_WORK_TREE=$SAFE_AGENT_CREW_GIT_WORK_TREE
  export GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE
  GIT_CONFIG_COUNT=${GIT_CONFIG_COUNT:-0}
  for gi_path in "$GIT_DIR" "$GIT_COMMON_DIR" "$GIT_WORK_TREE"; do
    GIT_CONFIG_COUNT=$((GIT_CONFIG_COUNT + 1))
    eval "GIT_CONFIG_KEY_$GIT_CONFIG_COUNT=safe.directory"
    eval "GIT_CONFIG_VALUE_$GIT_CONFIG_COUNT=$gi_path"
  done
  export GIT_CONFIG_COUNT
  eval "export $(for gi_i in $(seq 1 "$GIT_CONFIG_COUNT"); do printf 'GIT_CONFIG_KEY_%s GIT_CONFIG_VALUE_%s ' "$gi_i" "$gi_i"; done)"
fi

# The pane stream capability: with a tty stdout (the `exec --tty` launch)
# the run's session streams to the pane. The runtime pty is saved as fd 3
# because the exchange drain reads its result through a command substitution
# (`drained=$(drain_inbox)`), which captures fd 1 - the steering runs'
# sessions must stream to the pane, never into that variable. A plain exec
# (a relaunch against a live sandbox, a manual exec) answers no and keeps
# the plain run into the output record. SAFE_AGENT_CREW_PTY_CAPTURE=1
# forces the capture path for tests (a test host has no runtime pty; the
# run's stdout is then the test's capture pipe).
tui_stream=${TMPDIR%/}/$label/tui-stream
pty_capture=0
case ${SAFE_AGENT_CREW_PTY_CAPTURE:-} in
  1) pty_capture=1 ;;
  *)
    # set -e-safe: the tty test lives in an if condition, never as a
    # bare failing command.
    if [ -t 1 ]; then
      pty_capture=1
    fi ;;
esac
if [ "$pty_capture" -eq 1 ] && ! mkdir -p "${tui_stream%/*}" 2>/dev/null; then
  # An unwritable staging dir silently keeps the plain run - the pane
  # stream is display-only, never a run precondition.
  pty_capture=0
fi
if [ "$pty_capture" -eq 1 ]; then
  exec 3>&1
fi

mkdir -p "$task_dir/inbox" || { printf '%s: cannot create %s\n' "$prog" "$task_dir" >&2; exit 1; }
executed_dir="$task_dir/executed"
mkdir -p "$executed_dir" || { printf '%s: cannot create %s\n' "$prog" "$executed_dir" >&2; exit 1; }
handled_dir="$task_dir/inbox/handled"
mkdir -p "$handled_dir" || { printf '%s: cannot create %s\n' "$prog" "$handled_dir" >&2; exit 1; }
output="$task_dir/output.log"
status_file="$task_dir/status"

set_status() {
  # Append, never overwrite: the worker appends its own status history to
  # the same record, and the host-side mirror reads the last line - the
  # append keeps both the worker's history and this wrapper's terminal
  # state.
  printf '%s %s\n' "$1" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$status_file"
}

run_prompt() {  # <prompt>
  printf '=== %s run start ===\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$output"
  if [ "$pty_capture" -eq 1 ]; then
    # The pane stream: the run's stdout IS the runtime pty (fd 3, the saved
    # original stdout - the drain's command substitutions capture fd 1), so
    # its output streams live to the pane. The run markers are appended to
    # the stream directly so the pane shows the run boundaries too. The
    # run's exit code travels directly - there is no script layer to
    # swallow it.
    printf '=== %s run start ===\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$tui_stream"
    rc=0
    mimo run --format "$fmt" "$1" >&3 || rc=$?
    printf '=== %s run end ===\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$tui_stream"
    return "$rc"
  fi
  mimo run --format "$fmt" "$1" >>"$output" 2>&1
}

run_tui() {
  # The agent TUI in the foreground of the sandbox console (tui boot mode,
  # the default): the console stays the TUI's - the exec --tty pane IS the
  # TUI - so nothing here tees the TUI output into the output record; that
  # record keeps its role in this mode as the marker trail below. A TUI
  # exit is judged like a run: nonzero fails closed (status failed,
  # steering left for relaunch), zero continues into the drain.
  #
  # Prompt transport: the prompt never travels inline as the TUI's argv.
  # A multi-KB role overlay in a path slot is fatal - the mimo TUI resolves
  # its positional as the project directory and dies with ENAMETOOLONG at
  # realpathSync before the TUI ever renders. The prompt is written to the
  # scratch mount and delivered by the transport the resolved TUI
  # documents:
  #   pi   - `pi @<file>`: the @-form includes the file contents in the
  #          initial message.
  #   mimo - stdin: the TUI reads a non-TTY stdin as the initial prompt
  #          and runs the interactive session on the console itself. The
  #          stdin redirect does not break the TUI's console ownership:
  #          with a non-TTY stdin the TUI consumes the prompt and takes
  #          the session from /dev/tty.
  # An unknown SAFE_AGENT_CREW_TUI_CMD override keeps the legacy
  # inline-text transport - its interface is the override owner's contract.
  printf '=== %s tui boot mode (%s) ===\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$tui_cmd" >>"$output"
  prompt_file="$TMPDIR/crew-prompt.md"
  printf '%s\n' "$prompt" >"$prompt_file" \
    || { printf '%s: cannot write the TUI prompt file %s\n' "$prog" "$prompt_file" >&2; return 1; }
  case ${tui_cmd##*/} in
    pi) "$tui_cmd" "@$prompt_file" ;;
    mimo) "$tui_cmd" <"$prompt_file" ;;
    *) "$tui_cmd" "$prompt" ;;
  esac
}

cd_worktree() {
  wt_root=${SAFE_AGENT_CREW_WORKTREE_ROOT:-/sandbox/worktree}
  if [ -d "$wt_root/$label" ]; then
    cd "$wt_root/$label"
  elif [ -d "$wt_root" ]; then
    cd "$wt_root"
  else
    printf '%s: no %s in the sandbox; the declared read-write mount is missing\n' "$prog" "$wt_root" >&2
    exit 1
  fi
}

drain_next_record() {
  # The first record candidate in the inbox, in sort order: a regular
  # file, never the handled/ acknowledgement directory (or any other
  # directory). The caller re-checks existence: the worker may
  # acknowledge a record between this listing and the drain's read.
  bi_name=
  # deliberate `ls | sort`: the records are firstmate's seq-named ASCII
  # files and the sandbox offers no guarantee of GNU find's -printf.
  # shellcheck disable=SC2012
  for bi_name in $(ls "$task_dir/inbox" 2>/dev/null | sort); do
    if [ -f "$task_dir/inbox/$bi_name" ]; then
      break
    fi
    bi_name=
  done
  printf '%s' "$bi_name"
}

drain_inbox() {
  # POSIX sh has no `local`; the bi_ prefix keeps these off the caller's
  # namespace (the caller's `drained` is assigned from this function's
  # stdout, not shared).
  bi_drained=0
  bi_record=$(drain_next_record)
  while [ -n "$bi_record" ]; do
    bi_path="$task_dir/inbox/$bi_record"
    if [ ! -f "$bi_path" ]; then
      bi_record=$(drain_next_record)
      continue
    fi
    case $(sed -n '1p' "$bi_path") in
      'schema=fm-task-inbox.v1')
        # firstmate's fm-task-inbox.v1 record (bin/fm-task-inbox-lib.sh
        # owns the format): the steering text is the body below the `--`
        # separator - the header (schema/at/body-terminator) is metadata,
        # never a stamp. The body-terminator mark only records a synthetic
        # final newline; command substitution drops it with the rest. The
        # record is acknowledged into inbox/handled/ - the worker's
        # acknowledgement contract, which firstmate's sequence allocation
        # scans (it does not scan executed/, so an executed/ ack could let
        # a sequence be reissued).
        bi_text=$(awk 'bi_body { print } $0 == "--" { bi_body = 1 }' "$bi_path")
        bi_stamp=$(sed -n 's/^at=//p' "$bi_path")
        bi_stamp=${bi_stamp:-"$bi_record"}
        bi_archive="$handled_dir"
        ;;
      *)
        # Legacy record: line 1 the UTC stamp, line 2+ the text.
        bi_stamp=$(sed -n '1p' "$bi_path")
        bi_text=$(sed -n '2,$p' "$bi_path")
        bi_archive="$executed_dir"
        ;;
    esac
    printf '=== %s steering (%s) ===\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$bi_stamp" >>"$output"
    if ! run_prompt "$bi_text"; then
      set_status failed
      printf '%s: steering run failed; the record stays in the inbox for the relaunch path\n' "$prog" >&2
      exit 1
    fi
    mkdir -p "$bi_archive" || { printf '%s: cannot create %s\n' "$prog" "$bi_archive" >&2; exit 1; }
    # Race-tolerant acknowledgement: the worker consumes records mid-run
    # and moves its own handled/ acknowledgement; if the record vanished
    # while its run was executing, the worker's move won - that is
    # success, not an error. A move that failed with the record still in
    # place is a real error, named loudly.
    if ! mv "$bi_path" "$bi_archive/$bi_record" 2>/dev/null && [ -e "$bi_path" ]; then
      printf '%s: cannot archive the steering record %s\n' "$prog" "$bi_path" >&2
      exit 1
    fi
    bi_drained=1
    bi_record=$(drain_next_record)
  done
  printf '%s\n' "$bi_drained"
}

cd_worktree
set_status running

if [ "$resume" = 1 ]; then
  printf '=== %s resume (boot prompt skipped) ===\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$output"
elif [ "$boot_mode" = tui ]; then
  # The TUI is the console foreground app; the exchange drain (below) is
  # kept alive after it exits.
  if ! run_tui; then
    set_status failed
    printf '%s: tui boot run failed\n' "$prog" >&2
    exit 1
  fi
elif ! run_prompt "$prompt"; then
  set_status failed
  printf '%s: boot run failed\n' "$prog" >&2
  exit 1
fi

while :; do
  drained=$(drain_inbox)
  [ "$drained" = 1 ] && continue
  waited=0
  while [ "$waited" -lt "$drain_wait" ]; do
    sleep "$poll_interval"
    waited=$((waited + poll_interval))
    drained=$(drain_inbox)
    [ "$drained" = 1 ] && break
  done
  [ "$drained" = 1 ] && continue
  break
done

set_status "done"
