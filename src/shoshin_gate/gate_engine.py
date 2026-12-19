"""Composite PR audit engine combining Solomon anonymization, Hyle AST, entropy gate, and rhetorical lint."""

from __future__ import annotations

from typing import Any

from .rust_core import (
    anonymize_solomon_diff_raw,
    check_entropy_gate_raw,
    lint_rhetorical_commit_raw,
    score_hyle_ast_raw,
)


def audit_pr_bundle(
    *,
    diff_text: str,
    base_source: str,
    head_source: str,
    commit_message: str,
    max_delta_cc: int = 5,
    max_delta_loc: int = 80,
    max_hyle_ratio: float = 3.0,
    backend: str = "auto",
) -> dict[str, Any]:
    """Run all Shoshin PR gate checks and return a unified verdict."""
    solomon = anonymize_solomon_diff_raw(diff_text, backend=backend)
    hyle_head = score_hyle_ast_raw(head_source, backend=backend)
    entropy = check_entropy_gate_raw(
        base_source,
        head_source,
        max_delta_cc=max_delta_cc,
        max_delta_loc=max_delta_loc,
        max_hyle_ratio=max_hyle_ratio,
        backend=backend,
    )
    commit_lint = lint_rhetorical_commit_raw(commit_message, backend=backend)
    passed = bool(entropy["passed"]) and bool(commit_lint["ok"])
    return {
        "ok": passed,
        "verdict": "PASS" if passed else "BLOCK",
        "solomon": solomon,
        "hyle_head": hyle_head,
        "entropy_gate": entropy,
        "commit_lint": commit_lint,
    }
