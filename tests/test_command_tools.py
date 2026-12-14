"""Check the tool names that commands and skills pre-approve.

Claude Code registers a plugin's MCP tools as
``mcp__plugin_<plugin>_<server>__<tool>``. An ``allowed-tools`` entry in any
other form matches nothing. Runs under pytest or as a plain script (CI has no
pytest).
"""

import ast
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _manifest():
    with open(
        os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8"
    ) as fh:
        return json.load(fh)


def _server_tools():
    with open(os.path.join(ROOT, "mcp", "server.py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "TOOLS" for t in node.targets
        ):
            return {k.value for k in node.value.keys}
    raise AssertionError("TOOLS not found in mcp/server.py")


def _prefixes():
    m = _manifest()
    return [f"mcp__plugin_{m['name']}_{server}__" for server in m.get("mcpServers", {})]


def _surfaces():
    files = glob.glob(os.path.join(ROOT, "commands", "*.md"))
    files += glob.glob(os.path.join(ROOT, "skills", "*", "SKILL.md"))
    for path in sorted(files):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
        if not m:
            continue
        front, body = m.groups()
        tools = []
        for line in front.splitlines():
            if line.startswith("allowed-tools:"):
                raw = line.split(":", 1)[1]
                tools = [
                    t.strip() for t in re.split(r",\s*(?![^()]*\))", raw) if t.strip()
                ]
        yield os.path.relpath(path, ROOT), tools, body


def test_mcp_entries_use_plugin_namespace():
    prefixes = _prefixes()
    known = _server_tools()
    bad = []
    for rel, tools, _ in _surfaces():
        for t in tools:
            if not t.startswith("mcp__"):
                continue
            prefix = next((p for p in prefixes if t.startswith(p)), None)
            if prefix is None or t[len(prefix) :] not in known:
                bad.append(f"{rel}: {t}")
    assert not bad, "allowed-tools entries that match no tool: " + "; ".join(bad)


def test_body_tools_are_preapproved():
    known = _server_tools()
    bad = []
    for rel, tools, body in _surfaces():
        if not tools:
            continue
        approved = {t.rsplit("__", 1)[-1] for t in tools if t.startswith("mcp__")}
        for name in sorted(set(re.findall(r"`(drift_\w+)`", body)) & known):
            if name not in approved:
                bad.append(f"{rel}: {name}")
    assert not bad, "tools the body calls but allowed-tools omits: " + "; ".join(bad)


def test_no_rootless_script_paths():
    bad = [
        f"{rel}: {t}"
        for rel, tools, _ in _surfaces()
        for t in tools
        if re.match(r"Bash\(/scripts/", t)
    ]
    assert not bad, "Bash rules with an empty plugin root: " + "; ".join(bad)


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  ok: {name}")
            except AssertionError as exc:
                failed += 1
                print(f"  FAIL: {name}: {exc}")
    sys.exit(1 if failed else 0)
