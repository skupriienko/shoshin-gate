"""Deterministic mutation tests for shoshin-pr-gate."""
from __future__ import annotations

from shoshin_pr_gate import (
    anonymize_solomon_diff_raw,
    check_entropy_gate_raw,
    lint_rhetorical_commit_raw,
)


def test_mutation_removing_impact_fails_commit_lint() -> None:
    good = "feat: add check\n\nWHY: Safety\nWHAT: Check\nIMPACT: Low risk"
    mutated = "feat: add check\n\nWHY: Safety\nWHAT: Check"
    assert lint_rhetorical_commit_raw(good)["ok"] is True
    assert lint_rhetorical_commit_raw(mutated)["ok"] is False
    assert "IMPACT" in lint_rhetorical_commit_raw(mutated)["missing_sections"]


def test_mutation_entropy_spike_triggers_block() -> None:
    base = "def f(x):\n    return x\n"
    head = (
        "def f(x):\n"
        "    if x > 1:\n        return 1\n"
        "    elif x > 2:\n        return 2\n"
        "    elif x > 3:\n        return 3\n"
        "    return 0\n"
    )
    assert check_entropy_gate_raw(base, head, max_delta_cc=1)["passed"] is False
    assert check_entropy_gate_raw(base, head, max_delta_cc=1)["fire_filter_status"] == "BLOCK"


def test_mutation_author_header_increments_stripped_count() -> None:
    clean = "+x = 1"
    with_meta = "Author: Dev <d@example.com>\n+x = 1"
    assert anonymize_solomon_diff_raw(clean)["stripped_metadata_count"] == 0
    assert anonymize_solomon_diff_raw(with_meta)["stripped_metadata_count"] == 1
