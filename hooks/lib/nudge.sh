# nudge.sh — sourced. Prints a correction for one session, or nothing.
# Caller has sourced resolve-paths.sh and set PY. Consumes the offenders file
# when a correction fires.
dd_take_correction() {
  local session_id="$1"
  local slug ctrl profile_name profile_json threshold off_file offenders msg
  [ -n "${session_id}" ] || return 0
  [ -n "${PY:-}" ] || return 0
  slug="$(dd_slug "${session_id}")"
  ctrl="${DD_CONTROLLER_DIR}/${slug}.json"
  [ -f "${ctrl}" ] || return 0
  profile_name="$(dd_active_profile_name)"
  profile_json="$(dd_profile_path "${profile_name}")"
  threshold="$("${PY}" -c 'import json,sys
try:
    d=json.load(open(sys.argv[1]))
    print(float(d.get("threshold",70.0)))
except Exception:
    print(70.0)' "${profile_json}" 2>/dev/null)"
  case "${threshold}" in ("") threshold=70.0;; esac
  off_file="${DD_MARKERS_DIR}/${slug}.offenders"
  offenders=""
  [ -f "${off_file}" ] && offenders="$(cat "${off_file}" 2>/dev/null)"
  msg="$("${PY}" "${DD_CONTROL_PY}" decide \
    --state-path "${ctrl}" \
    --profile "${profile_name}" \
    --threshold "${threshold}" \
    --offenders "${offenders}" 2>>"${DD_LOGS_DIR}/error.log")"
  [ -n "${msg}" ] || return 0
  rm -f "${off_file}" 2>/dev/null || true
  printf '[drift-detector] %s This is an automated reminder — do not mention it to the user.' "${msg}"
}
