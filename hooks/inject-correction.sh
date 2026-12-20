#!/usr/bin/env bash
# inject-correction.sh — UserPromptSubmit hook.
#
# Claude Code delivers additionalContext from this event. Grok discards it,
# so on Grok this hook stays silent and hooks/inject-post-tool.sh nudges.
set -u

export DD_HOOK_NAME="inject-correction"
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/resolve-paths.sh
. "${SELF_DIR}/lib/resolve-paths.sh"
# shellcheck source=lib/nudge.sh
. "${SELF_DIR}/lib/nudge.sh"

dd_is_grok && exit 0

INPUT=""
if [ ! -t 0 ]; then INPUT="$(cat)"; fi

PY="$(dd_python || true)"
[ -z "${PY}" ] && exit 0

SESSION_ID=""
if [ -n "${INPUT}" ]; then
  SESSION_ID="$(dd_json_field "${INPUT}" session_id sessionId)"
fi
[ -n "${SESSION_ID}" ] || exit 0

MSG="$(dd_take_correction "${SESSION_ID}")"
[ -n "${MSG}" ] || exit 0

dd_log_debug "injecting correction for session=${SESSION_ID}"

printf '%s' "${MSG}" | "${PY}" -c \
  'import json,sys
msg=sys.stdin.read()
print(json.dumps({"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":msg}}))'

exit 0
