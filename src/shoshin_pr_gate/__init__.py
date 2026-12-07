"""shoshin-pr-gate: Solomon blind-review diff anonymizer, Hyle AST scorer, entropy gate, and Historia compiler."""
from __future__ import annotations

from .gate_engine import audit_pr_bundle
from .license_guard import verify_license_status
from .models import EntropyGateResult, HyleAstScore, RhetoricalCommitLint, SolomonDiffResult
from .rust_core import (
    anonymize_solomon_diff_raw,
    benchmark_backends,
    check_entropy_gate_raw,
    compile_historia_changelog_raw,
    lint_rhetorical_commit_raw,
    ping_raw,
    score_hyle_ast_raw,
    using_rust_backend,
)

__all__ = [
    "EntropyGateResult",
    "HyleAstScore",
    "RhetoricalCommitLint",
    "SolomonDiffResult",
    "anonymize_solomon_diff_raw",
    "audit_pr_bundle",
    "benchmark_backends",
    "check_entropy_gate_raw",
    "compile_historia_changelog_raw",
    "lint_rhetorical_commit_raw",
    "ping_raw",
    "score_hyle_ast_raw",
    "using_rust_backend",
    "verify_license_status",
]

__version__ = "1.0.0"
