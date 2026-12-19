"""Rust-first dispatch layer with exact pure-Python fallback parity."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

from . import fallback
from .worker import call_worker, find_worker_binary


def using_rust_backend() -> bool:
    return find_worker_binary() is not None


def _dispatch(op: str, payload: dict[str, Any], backend: str) -> dict[str, Any] | None:
    if backend == "python":
        return None
    if backend in ("auto", "rust"):
        res = call_worker(op, payload)
        if res is not None:
            return res
        if backend == "rust":
            raise RuntimeError("Rust worker binary 'shoshin-pr-worker' is unavailable")
        return None
    raise ValueError(f"Unknown backend {backend!r}")


def ping_raw(*, backend: str = "auto") -> dict[str, Any]:
    res = _dispatch("ping", {}, backend)
    return res if res is not None else fallback.ping()


def anonymize_solomon_diff_raw(diff_text: str, *, backend: str = "auto") -> dict[str, Any]:
    res = _dispatch("anonymize_solomon_diff", {"diff_text": diff_text}, backend)
    return res if res is not None else fallback.anonymize_solomon_diff(diff_text)


def score_hyle_ast_raw(
    source: str,
    *,
    matter_weight: float = 1.0,
    form_weight: float = 1.5,
    backend: str = "auto",
) -> dict[str, Any]:
    res = _dispatch(
        "score_hyle_ast",
        {"source": source, "matter_weight": matter_weight, "form_weight": form_weight},
        backend,
    )
    return (
        res
        if res is not None
        else fallback.score_hyle_ast(source, matter_weight=matter_weight, form_weight=form_weight)
    )


def check_entropy_gate_raw(
    base_source: str,
    head_source: str,
    *,
    max_delta_cc: int = 5,
    max_delta_loc: int = 80,
    max_hyle_ratio: float = 3.0,
    backend: str = "auto",
) -> dict[str, Any]:
    res = _dispatch(
        "check_entropy_gate",
        {
            "base_source": base_source,
            "head_source": head_source,
            "max_delta_cc": max_delta_cc,
            "max_delta_loc": max_delta_loc,
            "max_hyle_ratio": max_hyle_ratio,
        },
        backend,
    )
    return (
        res
        if res is not None
        else fallback.check_entropy_gate(
            base_source,
            head_source,
            max_delta_cc=max_delta_cc,
            max_delta_loc=max_delta_loc,
            max_hyle_ratio=max_hyle_ratio,
        )
    )


def lint_rhetorical_commit_raw(message: str, *, backend: str = "auto") -> dict[str, Any]:
    res = _dispatch("lint_rhetorical_commit", {"message": message}, backend)
    return res if res is not None else fallback.lint_rhetorical_commit(message)


def compile_historia_changelog_raw(
    commits: Sequence[Mapping[str, Any]],
    *,
    version: str = "1.0.2",
    backend: str = "auto",
) -> dict[str, Any]:
    norm = [dict(c) for c in commits]
    res = _dispatch("compile_historia_changelog", {"commits": norm, "version": version}, backend)
    return res if res is not None else fallback.compile_historia_changelog(norm, version=version)


def benchmark_backends(iterations: int = 200) -> dict[str, Any]:
    iters = max(1, min(int(iterations), 5000))
    diff_sample = "Author: Dev <d@example.com>\n+def calc_x(val):\n+    # note\n+    return val + 1"
    src_sample = "def f(x):\n    if x > 0:\n        y = x + 1\n        return y\n    return 0\n"
    msg_sample = "feat: add gate\n\nWHY: Guard\nWHAT: Check\nIMPACT: Safe"

    t0 = time.perf_counter()
    for _ in range(iters):
        fallback.anonymize_solomon_diff(diff_sample)
        fallback.score_hyle_ast(src_sample)
        fallback.lint_rhetorical_commit(msg_sample)
    py_us = ((time.perf_counter() - t0) / iters) * 1_000_000.0

    rust_avail = using_rust_backend()
    rust_us: float | None = None
    if rust_avail:
        r_iters = min(iters, 100)
        t1 = time.perf_counter()
        for _ in range(r_iters):
            anonymize_solomon_diff_raw(diff_sample, backend="rust")
            score_hyle_ast_raw(src_sample, backend="rust")
            lint_rhetorical_commit_raw(msg_sample, backend="rust")
        rust_us = ((time.perf_counter() - t1) / r_iters) * 1_000_000.0

    speedup = round(py_us / rust_us, 2) if (rust_us is not None and rust_us > 0) else None
    return {
        "ok": True,
        "iterations": iters,
        "rust_available": rust_avail,
        "rust_forbid_unsafe": True,
        "backend_active": "rust" if rust_avail else "python",
        "python_us_per_call": round(py_us, 2),
        "rust_us_per_call": round(rust_us, 2) if rust_us is not None else None,
        "speedup": speedup,
    }
