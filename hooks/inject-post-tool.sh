#!/usr/bin/env bash
# inject-post-tool.sh — PostToolUse hook.
#
# Grok delivers additionalContext from PostToolUse and drops it from
# UserPromptSubmit. Claude already got the nudge on UserPromptSubmit, so
# this hook is silent there. One decide per prompt, not per tool call.
set -u

export DD_HOOK_NAME="inject-post-tool"
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/resolve-paths.sh
. "${SELF_DIR}/lib/resolve-paths.sh"
# shellcheck source=lib/nudge.sh
. "${SELF_DIR}/lib/nudge.sh"

dd_is_grok || exit 0

INPUT=""
if [ ! -t 0 ]; then INPUT="$(cat)"; fi

PY="$(dd_python || true)"
[ -z "${PY}" ] && exit 0

SESSION_ID=""
PROMPT_ID=""
if [ -n "${INPUT}" ]; then
  SESSION_ID="$(dd_json_field "${INPUT}" session_id sessionId)"
  PROMPT_ID="$(dd_json_field "${INPUT}" promptId prompt_id)"
fi
[ -n "${SESSION_ID}" ] || exit 0

MARK="${DD_MARKERS_DIR}/$(dd_slug "${SESSION_ID}").post-nudge"
if [ -n "${PROMPT_ID}" ] && [ -f "${MARK}" ]; then
  [ "$(cat "${MARK}" 2>/dev/null)" = "${PROMPT_ID}" ] && exit 0
fi
if [ -n "${PROMPT_ID}" ]; then
  printf '%s' "${PROMPT_ID}" | dd_atomic_write "${MARK}" 0600
fi

MSG="$(dd_take_correction "${SESSION_ID}")"
[ -n "${MSG}" ] || exit 0

dd_log_debug "post-tool correction for session=${SESSION_ID}"

printf '%s' "${MSG}" | "${PY}" -c \
  'import json,sys
msg=sys.stdin.read()
print(json.dumps({"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":msg}}))'

exit 0
