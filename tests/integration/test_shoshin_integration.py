"""Integration tests for shoshin-gate CLI, MCP server, and 0-Cyrillic purity."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

from shoshin_gate.cli import main as cli_main
from shoshin_gate.mcp_server import PROTOCOL_VERSION, TOOLS, run_stdio_server


def test_cli_and_mcp_roundtrip(tmp_path: Path) -> None:
    diff_f = tmp_path / "pr.diff"
    diff_f.write_text(
        "Author: Dev <d@example.com>\n+def run_me(val):\n+    return val + 1\n", encoding="utf-8"
    )
    base_f = tmp_path / "base.py"
    base_f.write_text("def run_me(val):\n    return val\n", encoding="utf-8")
    head_f = tmp_path / "head.py"
    head_f.write_text(
        "def run_me(val):\n    if val > 0:\n        return val + 1\n    return 0\n",
        encoding="utf-8",
    )
    commits_f = tmp_path / "commits.json"
    msg = "feat: add check\n\nWHY: Safety\nWHAT: Guard\nIMPACT: Low"
    commits_f.write_text(json.dumps([{"sha": "1234567890", "message": msg}]), encoding="utf-8")

    assert cli_main(["anonymize-diff", str(diff_f)]) == 0
    assert cli_main(["hyle-score", str(head_f)]) == 0
    assert cli_main(["entropy-gate", str(base_f), str(head_f)]) == 0
    assert cli_main(["lint-commit", "--message", msg]) == 0
    assert cli_main(["compile-changelog", str(commits_f)]) == 0
    assert (
        cli_main(
            [
                "audit-pr",
                "--diff-file",
                str(diff_f),
                "--base-file",
                str(base_f),
                "--head-file",
                str(head_f),
                "--message",
                msg,
            ]
        )
        == 0
    )
    assert cli_main(["verify-license"]) == 0
    assert cli_main(["benchmark", "--iterations", "10"]) == 0

    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "shoshin_verify_license", "arguments": {}},
        },
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in reqs) + "\n")
    stdout = io.StringIO()
    run_stdio_server(stdin, stdout)
    resps = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
    assert len(resps) == 3
    assert resps[0]["result"]["protocolVersion"] == PROTOCOL_VERSION
    assert len(resps[1]["result"]["tools"]) == len(TOOLS) == 8
    assert resps[2]["result"]["isError"] is False


def test_zero_cyrillic_and_no_shell_eq_in_repo() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    cyrillic = re.compile(r"[\u0400-\u04FF]")
    for p in repo_root.rglob("*"):
        if not p.is_file() or ".git" in p.parts or "target" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix in {".py", ".rs", ".md", ".toml"}:
            text = p.read_text(encoding="utf-8")
            assert not cyrillic.search(text), f"Cyrillic found in {p}"
            if p.suffix == ".py":
                assert ("shell" + "=") not in text, f"Forbidden substring found in {p}"
