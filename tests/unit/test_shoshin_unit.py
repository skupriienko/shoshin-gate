"""Unit tests for shoshin-gate."""

from __future__ import annotations

from shoshin_gate import (
    anonymize_solomon_diff_raw,
    audit_pr_bundle,
    check_entropy_gate_raw,
    compile_historia_changelog_raw,
    lint_rhetorical_commit_raw,
    ping_raw,
    score_hyle_ast_raw,
    using_rust_backend,
    verify_license_status,
)


def test_rust_parity_across_all_engines() -> None:
    assert using_rust_backend()
    assert ping_raw(backend="rust")["forbid_unsafe"] is True

    diff = (
        "Author: Alice <alice@example.com>\n"
        "Signed-off-by: Alice <alice@example.com>\n"
        "diff --git a/app.py b/app.py\n"
        "@@ -1,2 +1,4 @@\n"
        "+def compute_tax(income):\n"
        "+    # personal note\n"
        "+    tax_rate = 0.2\n"
        "+    return income * tax_rate"
    )
    r_anon = anonymize_solomon_diff_raw(diff, backend="rust")
    p_anon = anonymize_solomon_diff_raw(diff, backend="python")
    assert r_anon == p_anon
    assert r_anon["stripped_metadata_count"] == 2
    assert r_anon["stripped_comment_count"] == 1
    assert "Alice" not in r_anon["anonymized_diff"]
    assert "personal note" not in r_anon["anonymized_diff"]
    assert "fn_1" in r_anon["anonymized_diff"]
    assert "var_1" in r_anon["anonymized_diff"]

    base_src = "def f(x):\n    return x + 1\n"
    head_src = "def f(x):\n    if x > 0:\n        y = x + 1\n        return y\n    return 0\n"
    assert score_hyle_ast_raw(head_src, backend="rust") == score_hyle_ast_raw(
        head_src, backend="python"
    )
    assert check_entropy_gate_raw(base_src, head_src, backend="rust") == check_entropy_gate_raw(
        base_src, head_src, backend="python"
    )

    msg = "feat: add entropy gate\n\nWHY: Prevent complexity drift\nWHAT: Add Fire-Filter check\nIMPACT: Safer PR merges"
    assert lint_rhetorical_commit_raw(msg, backend="rust") == lint_rhetorical_commit_raw(
        msg, backend="python"
    )

    commits = [{"sha": "abcdef123456", "message": msg}]
    assert compile_historia_changelog_raw(
        commits, version="1.0.2", backend="rust"
    ) == compile_historia_changelog_raw(commits, version="1.0.2", backend="python")


def test_audit_bundle_and_license() -> None:
    bundle = audit_pr_bundle(
        diff_text="Author: Bob <b@example.com>\n+x = 1",
        base_source="x = 1\n",
        head_source="def f(x):\n    return x + 1\n",
        commit_message="fix: clean helper\n\nWHY: Simplify\nWHAT: Wrap in function\nIMPACT: Better reuse",
    )
    assert bundle["ok"] is True
    assert bundle["verdict"] == "PASS"

    lic = verify_license_status()
    assert lic["valid"] is True
    assert lic["license"] == "Apache-2.0"
