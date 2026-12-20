---
description: Reset drift state — /drift-detector:reset [session | all].
argument-hint: "[session|all]"
allowed-tools: Bash(bash:*), Bash(rm:*), Bash(printf:*)
---

Reset drift state. Argument: `$ARGUMENTS` (default: `session`).

```bash
DATA="${CLAUDE_PLUGIN_DATA:-${GROK_PLUGIN_DATA:-${HOME}/.claude/plugins/data/drift-detector-88plug}}"
SID="${CLAUDE_CODE_SESSION_ID:-${GROK_SESSION_ID:-session}}"
SLUG="$(printf '%s' "$SID" | tr -c 'A-Za-z0-9._-' '-' | sed 's/^-*//;s/-*$//' | cut -c1-80)"
BADGE="$DATA/badges/$SLUG"
```

- `session`: write `ok|0` to this session's badge file only,
  delete any pending correction markers in `$DATA/markers/`, and tell the user
  the live state was reset (historical rows in the DB are kept).
  Do not write `~/.claude/.drift-state`.
- `all`: do the above AND delete the rolled-up index by removing
  `$DATA/drift.db` plus its `-wal`/`-shm` sidecars. The DB is rebuildable from
  transcripts, so this is safe. Confirm before deleting if the user did not
  explicitly pass `all`.

Report exactly what was cleared.
