---
description: Show the current drift status for this session (live score, trend, drift rate).
allowed-tools: Bash(bash:*), mcp__plugin_drift-detector_drift-detector__drift_status, mcp__plugin_drift-detector_drift-detector__drift_recent, mcp__plugin_drift-detector_drift-detector__drift_explain
---

Report the current drift status concisely.

Prefer the `drift_status` MCP tool and pass this session's id. With no id the
tool returns an empty ok session. Do not read another session to fill it in.

If the tool is unavailable, read this session's badge file. A missing file is
`ok|0`. Do not read `~/.claude/.drift-state`.

```bash
DATA="${CLAUDE_PLUGIN_DATA:-${GROK_PLUGIN_DATA:-${HOME}/.claude/plugins/data/drift-detector-88plug}}"
SID="${CLAUDE_CODE_SESSION_ID:-${GROK_SESSION_ID:-}}"
SLUG="$(printf '%s' "$SID" | tr -c 'A-Za-z0-9._-' '-' | sed 's/^-*//;s/-*$//' | cut -c1-80)"
if [ -n "$SLUG" ] && [ -f "$DATA/badges/$SLUG" ]; then cat "$DATA/badges/$SLUG"; else echo "ok|0"; fi
```

Present: the active profile, the live drift score and verdict, the session
drift rate (drift turns / total turns), and the smoothed trend. If drift is
high, state plainly which behaviors are driving it (call `drift_explain`). Keep
the summary to a few lines.
