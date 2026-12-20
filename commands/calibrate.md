---
description: Show this session's drift rollup from the database. Does not edit project files.
allowed-tools: Bash(bash:*), mcp__plugin_drift-detector_drift-detector__drift_status, mcp__plugin_drift-detector_drift-detector__drift_recent
---

# Drift report

Read this session from the drift database. Do not create or edit `CLAUDE.md`,
`AGENTS.md`, or any other markdown file.

## What to do

1. Call `drift_status` with this session's id. A missing id is an empty ok
   session. Do not substitute another session.
2. If the user wants the turns, call `drift_recent` with the same id.
3. Report the profile, score, verdict, drift rate, and smoothed score.
   A new session with zero turns is ok.

The database lives under the harness data directory
(`CLAUDE_PLUGIN_DATA`, `GROK_PLUGIN_DATA`, or `DD_DB`). Historical rows stay
there. They are not copied into the project.
