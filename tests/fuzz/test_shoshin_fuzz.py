"""Fuzz tests for shoshin-pr-gate."""
from __future__ import annotations

import io

from shoshin_pr_gate import (
    anonymize_solomon_diff_raw,
    compile_historia_changelog_raw,
    lint_rhetorical_commit_raw,
    score_hyle_ast_raw,
)
from shoshin_pr_gate.mcp_server import MAX_STDIN_LINE_BYTES, run_stdio_server


def test_fuzz_empty_and_malformed_inputs() -> None:
    assert anonymize_solomon_diff_raw("")["identifier_map_size"] == 0
    assert score_hyle_ast_raw("")["verdict"] == "empty"
    assert lint_rhetorical_commit_raw("")["ok"] is False
    assert compile_historia_changelog_raw([])["commit_count"] == 0
    assert compile_historia_changelog_raw([{"sha": "", "message": ""}])["commit_count"] == 0


def test_fuzz_mcp_4mib_guard() -> None:
    oversized = "y" * (MAX_STDIN_LINE_BYTES + 10) + "\n"
    stdin = io.StringIO(oversized + "{broken\n")
    stdout = io.StringIO()
    run_stdio_server(stdin, stdout)
    lines = stdout.getvalue().strip().splitlines()
    assert len(lines) == 2
    assert "4 MiB" in lines[0]
    assert "-32700" in lines[1]
