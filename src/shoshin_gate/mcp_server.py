"""Zero-dependency Stdio JSON-RPC 2.0 MCP Server (protocolVersion 2026-07-28) for shoshin-gate."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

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

SERVER_NAME = "shoshin-gate-mcp"
SERVER_VERSION = "1.0.2"
PROTOCOL_VERSION = "2026-07-28"
MAX_STDIN_LINE_BYTES = 4_194_304

TOOLS: list[dict[str, Any]] = [
    {
        "name": "shoshin_anonymize_diff",
        "description": "Strip author metadata, comments, and normalize identifiers in a unified diff.",
        "inputSchema": {
            "type": "object",
            "required": ["diff_text"],
            "properties": {"diff_text": {"type": "string"}},
        },
    },
    {
        "name": "shoshin_hyle_score",
        "description": "Score Python source Matter-vs-Form AST complexity.",
        "inputSchema": {
            "type": "object",
            "required": ["source"],
            "properties": {
                "source": {"type": "string"},
                "matter_weight": {"type": "number"},
                "form_weight": {"type": "number"},
            },
        },
    },
    {
        "name": "shoshin_entropy_gate",
        "description": "Run differential complexity and LoC Fire-Filter gate between base and head source.",
        "inputSchema": {
            "type": "object",
            "required": ["base_source", "head_source"],
            "properties": {
                "base_source": {"type": "string"},
                "head_source": {"type": "string"},
                "max_delta_cc": {"type": "integer"},
                "max_delta_loc": {"type": "integer"},
                "max_hyle_ratio": {"type": "number"},
            },
        },
    },
    {
        "name": "shoshin_lint_commit",
        "description": "Lint commit message for WHY/WHAT/IMPACT rhetorical structure.",
        "inputSchema": {
            "type": "object",
            "required": ["message"],
            "properties": {"message": {"type": "string"}},
        },
    },
    {
        "name": "shoshin_compile_changelog",
        "description": "Compile Historia Markdown release narrative from commit records.",
        "inputSchema": {
            "type": "object",
            "required": ["commits"],
            "properties": {"commits": {"type": "array"}, "version": {"type": "string"}},
        },
    },
    {
        "name": "shoshin_audit_pr",
        "description": "Run composite Solomon, Hyle, entropy gate, and rhetorical commit audit.",
        "inputSchema": {
            "type": "object",
            "required": ["diff_text", "base_source", "head_source", "commit_message"],
            "properties": {
                "diff_text": {"type": "string"},
                "base_source": {"type": "string"},
                "head_source": {"type": "string"},
                "commit_message": {"type": "string"},
            },
        },
    },
    {
        "name": "shoshin_verify_license",
        "description": "Verify Apache-2.0 OSS license status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "shoshin_benchmark",
        "description": "Benchmark Python fallback vs Pure Safe Rust worker.",
        "inputSchema": {"type": "object", "properties": {"iterations": {"type": "integer"}}},
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "shoshin_anonymize_diff":
        return anonymize_solomon_diff_raw(str(args["diff_text"]))
    if name == "shoshin_hyle_score":
        return score_hyle_ast_raw(
            str(args["source"]),
            matter_weight=float(args.get("matter_weight", 1.0)),
            form_weight=float(args.get("form_weight", 1.5)),
        )
    if name == "shoshin_entropy_gate":
        return check_entropy_gate_raw(
            str(args["base_source"]),
            str(args["head_source"]),
            max_delta_cc=int(args.get("max_delta_cc", 5)),
            max_delta_loc=int(args.get("max_delta_loc", 80)),
            max_hyle_ratio=float(args.get("max_hyle_ratio", 3.0)),
        )
    if name == "shoshin_lint_commit":
        return lint_rhetorical_commit_raw(str(args["message"]))
    if name == "shoshin_compile_changelog":
        return compile_historia_changelog_raw(
            args["commits"], version=str(args.get("version", "1.0.2"))
        )
    if name == "shoshin_audit_pr":
        return audit_pr_bundle(
            diff_text=str(args["diff_text"]),
            base_source=str(args["base_source"]),
            head_source=str(args["head_source"]),
            commit_message=str(args["commit_message"]),
        )
    if name == "shoshin_verify_license":
        return verify_license_status()
    if name == "shoshin_benchmark":
        return benchmark_backends(int(args.get("iterations", 200)))
    raise KeyError(f"Unknown tool {name!r}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        try:
            payload = _call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload)}],
                    "isError": False,
                },
            }
        except (KeyError, TypeError, ValueError, OSError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        if len(line.encode("utf-8")) > MAX_STDIN_LINE_BYTES:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Request line exceeds 4 MiB guard"},
            }
        else:
            raw = line.strip()
            if not raw:
                continue
            try:
                req = json.loads(raw)
                resp = handle_rpc_request(req)
            except json.JSONDecodeError as exc:
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": str(exc)},
                }
        if resp is not None:
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()


def main() -> None:
    run_stdio_server()


if __name__ == "__main__":
    main()
