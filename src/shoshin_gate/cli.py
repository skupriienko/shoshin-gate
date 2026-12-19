"""Command-line interface for shoshin-gate (9 subcommands)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .gate_engine import audit_pr_bundle
from .license_guard import verify_license_status
from .rust_core import (
    anonymize_solomon_diff_raw,
    benchmark_backends,
    check_entropy_gate_raw,
    compile_historia_changelog_raw,
    lint_rhetorical_commit_raw,
    score_hyle_ast_raw,
)


def _emit(data: Any) -> None:
    print(json.dumps(data, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shoshin-gate",
        description="Solomon blind-review diff anonymizer, Hyle AST scorer, entropy gate, and Historia compiler.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_anon = sub.add_parser(
        "anonymize-diff", help="Anonymize diff metadata, comments, and identifiers"
    )
    p_anon.add_argument("diff_file", type=Path)

    p_hyle = sub.add_parser("hyle-score", help="Score Python file Matter vs Form complexity")
    p_hyle.add_argument("source_file", type=Path)
    p_hyle.add_argument("--matter-weight", type=float, default=1.0)
    p_hyle.add_argument("--form-weight", type=float, default=1.5)

    p_ent = sub.add_parser("entropy-gate", help="Run differential complexity/LoC Fire-Filter gate")
    p_ent.add_argument("base_file", type=Path)
    p_ent.add_argument("head_file", type=Path)
    p_ent.add_argument("--max-delta-cc", type=int, default=5)
    p_ent.add_argument("--max-delta-loc", type=int, default=80)
    p_ent.add_argument("--max-hyle-ratio", type=float, default=3.0)

    p_lint = sub.add_parser("lint-commit", help="Lint commit message for WHY/WHAT/IMPACT sections")
    p_lint.add_argument("--message", default=None)
    p_lint.add_argument("--file", type=Path, default=None)

    p_hist = sub.add_parser(
        "compile-changelog", help="Compile Historia Markdown changelog from commits JSON"
    )
    p_hist.add_argument("commits_json", type=Path)
    p_hist.add_argument("--version", default="1.0.2")

    p_audit = sub.add_parser("audit-pr", help="Run composite Shoshin PR gate audit")
    p_audit.add_argument("--diff-file", type=Path, required=True)
    p_audit.add_argument("--base-file", type=Path, required=True)
    p_audit.add_argument("--head-file", type=Path, required=True)
    p_audit.add_argument("--message", required=True)

    sub.add_parser("verify-license", help="Verify Apache-2.0 OSS license status")

    p_bench = sub.add_parser("benchmark", help="Benchmark Python fallback vs Pure Safe Rust worker")
    p_bench.add_argument("--iterations", type=int, default=200)

    sub.add_parser("mcp", help="Run stdio JSON-RPC 2.0 MCP server (2026-07-28)")

    args = parser.parse_args(argv)
    if args.command == "anonymize-diff":
        text = args.diff_file.read_text(encoding="utf-8")
        _emit(anonymize_solomon_diff_raw(text))
        return 0
    if args.command == "hyle-score":
        src = args.source_file.read_text(encoding="utf-8")
        _emit(
            score_hyle_ast_raw(src, matter_weight=args.matter_weight, form_weight=args.form_weight)
        )
        return 0
    if args.command == "entropy-gate":
        base = args.base_file.read_text(encoding="utf-8")
        head = args.head_file.read_text(encoding="utf-8")
        res = check_entropy_gate_raw(
            base,
            head,
            max_delta_cc=args.max_delta_cc,
            max_delta_loc=args.max_delta_loc,
            max_hyle_ratio=args.max_hyle_ratio,
        )
        _emit(res)
        return 0 if res["passed"] else 1
    if args.command == "lint-commit":
        msg = (
            args.message
            if args.message is not None
            else (args.file.read_text(encoding="utf-8") if args.file else "")
        )
        res = lint_rhetorical_commit_raw(msg)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.command == "compile-changelog":
        raw = json.loads(args.commits_json.read_text(encoding="utf-8"))
        commits = raw["commits"] if isinstance(raw, dict) else raw
        _emit(compile_historia_changelog_raw(commits, version=args.version))
        return 0
    if args.command == "audit-pr":
        res = audit_pr_bundle(
            diff_text=args.diff_file.read_text(encoding="utf-8"),
            base_source=args.base_file.read_text(encoding="utf-8"),
            head_source=args.head_file.read_text(encoding="utf-8"),
            commit_message=args.message,
        )
        _emit(res)
        return 0 if res["ok"] else 1
    if args.command == "verify-license":
        _emit(verify_license_status())
        return 0
    if args.command == "benchmark":
        _emit(benchmark_backends(args.iterations))
        return 0
    if args.command == "mcp":
        from .mcp_server import run_stdio_server

        run_stdio_server()
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
