---
description: Detailed drift report for this session — recent turns, offenders, and trend.
allowed-tools: mcp__plugin_drift-detector_drift-detector__drift_status, mcp__plugin_drift-detector_drift-detector__drift_recent, mcp__plugin_drift-detector_drift-detector__drift_explain, Bash(bash:*)
---

Produce a drift report for the current session.

Pass this session's id to every MCP call. With no id the tools return an empty
ok session. Gather data with `drift_status` for the rollup, `drift_recent`
(limit 10) for the per-turn history, and `drift_explain` for the latest turn's
component breakdown.

Then present:
1. A one-line headline (e.g. "Drifting: 3/8 turns over threshold, trend rising").
2. A compact per-turn table: turn timestamp, score, verdict, top offender.
3. The dominant drift components across the session and a one-sentence
   suggestion (tighten the profile, switch to `strict-instructions`, etc.).

If there is no data yet, say so and stop.
