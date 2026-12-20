"""A call with no session id must not read the previous session."""

import json
import os
import sqlite3
import subprocess
import sys
import textwrap

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "mcp"))

import server  # noqa: E402


def test_bound_session_ignores_latest_row(tmp_path, monkeypatch):
    db = tmp_path / "drift.db"
    con = sqlite3.connect(db)
    con.execute(
        """CREATE TABLE sessions(
             session_id TEXT PRIMARY KEY, first_ts TEXT, last_ts TEXT,
             turns INT, drift_turns INT, last_score REAL, max_score REAL,
             ewma_score REAL, profile TEXT)"""
    )
    con.execute(
        "INSERT INTO sessions VALUES('old', 't', 't', 4, 4, 100, 100, 100, 'x')"
    )
    con.commit()
    con.close()
    monkeypatch.setenv("DD_DB", str(db))
    monkeypatch.delenv("DD_SESSION_ID", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.delenv("GROK_SESSION_ID", raising=False)

    empty = server.tool_drift_status({})
    assert empty["verdict"] == "ok"
    assert empty["turns"] == 0
    assert empty.get("session_id") in (None, "")

    named = server.tool_drift_status({"session_id": "old"})
    assert named["session_id"] == "old"
    assert named["score"] == 100.0


def test_opencode_meta_becomes_the_session_argument():
    args = {}
    meta = {"ai.opencode/sessionID": "oc-1"}
    if isinstance(meta.get("ai.opencode/sessionID"), str) and not args.get("session_id"):
        args = {**args, "session_id": meta["ai.opencode/sessionID"]}
    assert server._bound_session(args) == "oc-1"


def test_statusline_new_session_is_ok(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    stale = tmp_path / ".claude"
    stale.mkdir()
    (stale / ".drift-state").write_text("drift|100\n")
    script = os.path.join(ROOT, "scripts/statusline.sh")
    proc = subprocess.run(
        ["bash", script],
        input=json.dumps({"session_id": "brand-new"}),
        text=True,
        capture_output=True,
        env={**os.environ, "CLAUDE_PLUGIN_DATA": str(tmp_path), "HOME": str(tmp_path)},
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "fit" in proc.stdout
    assert "DRIFT" not in proc.stdout


def test_statusline_reads_only_its_session(tmp_path):
    badge_dir = tmp_path / "badges"
    badge_dir.mkdir()
    (badge_dir / "mine").write_text("drift|80")
    (badge_dir / "other").write_text("ok|0")
    script = os.path.join(ROOT, "scripts/statusline.sh")
    proc = subprocess.run(
        ["bash", script],
        input=json.dumps({"session_id": "mine"}),
        text=True,
        capture_output=True,
        env={**os.environ, "CLAUDE_PLUGIN_DATA": str(tmp_path)},
        check=False,
    )
    assert "DRIFT" in proc.stdout
    assert "80%" in proc.stdout


def test_session_init_seeds_ok_and_keeps_resume(tmp_path):
    env = {
        **os.environ,
        "CLAUDE_PLUGIN_ROOT": ROOT,
        "CLAUDE_PLUGIN_DATA": str(tmp_path),
        "HOME": str(tmp_path),
    }
    script = os.path.join(ROOT, "hooks/session-init.sh")
    first = subprocess.run(
        ["bash", script],
        input=json.dumps({"session_id": "s1"}),
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    assert first.returncode == 0, first.stderr
    badge = tmp_path / "badges" / "s1"
    assert badge.read_text().strip() == "ok|0"
    badge.write_text("drift|40")
    second = subprocess.run(
        ["bash", script],
        input=json.dumps({"sessionId": "s1"}),
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    assert second.returncode == 0, second.stderr
    assert badge.read_text().strip() == "drift|40"
    con = sqlite3.connect(tmp_path / "drift.db")
    row = con.execute(
        "SELECT turns, last_score FROM sessions WHERE session_id='s1'"
    ).fetchone()
    con.close()
    assert row == (0, 0.0)


def test_first_score_does_not_blend_with_the_seed_zero(tmp_path):
    src = textwrap.dedent(
        """
        import json, os, sqlite3, sys
        sys.path.insert(0, os.path.join(sys.argv[1], "src/lib"))
        sys.path.insert(0, os.path.join(sys.argv[1], "scripts"))
        import score
        db = sys.argv[2]
        con = sqlite3.connect(db)
        con.execute(
            '''CREATE TABLE sessions(
                 session_id TEXT PRIMARY KEY, first_ts TEXT, last_ts TEXT,
                 turns INT, drift_turns INT, last_score REAL, max_score REAL,
                 ewma_score REAL, profile TEXT)'''
        )
        con.execute(
            '''CREATE TABLE scores(
                 id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT,
                 ts TEXT, profile TEXT, engine_version TEXT, score REAL,
                 threshold REAL, verdict TEXT, word_count INT,
                 top_offenders TEXT, components TEXT, transcript_hash TEXT)'''
        )
        con.execute(
            '''INSERT INTO sessions(session_id, first_ts, last_ts, turns,
                 drift_turns, last_score, max_score, ewma_score, profile)
               VALUES('s', 't', 't', 0, 0, 0, 0, 0, 'caveman')'''
        )
        result = {"score": 80.0, "threshold": 50.0, "verdict": "drift",
                  "profile": "caveman", "engine_version": "t",
                  "stats": {"word_count": 10}, "top_offenders": [], "components": {}}
        assert score.persist(con, "s", result, "h1")
        ewma = con.execute("SELECT ewma_score, turns FROM sessions").fetchone()
        print(json.dumps({"ewma": ewma[0], "turns": ewma[1]}))
        """
    )
    proc = subprocess.run(
        [sys.executable, "-c", src, ROOT, str(tmp_path / "ewma.db")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    got = json.loads(proc.stdout)
    assert got["turns"] == 1
    assert got["ewma"] == 80.0
