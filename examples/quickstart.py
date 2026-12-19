"""Runnable quickstart for shoshin-gate: blind-review diff anonymization and PR gating."""

from __future__ import annotations

import json

from shoshin_gate.gate_engine import audit_pr_bundle


def main() -> None:
    diff_text = (
        "From: alice@example.com\n"
        "Author: Alice Dev <alice@example.com>\n"
        "--- a/src/router.py\n"
        "+++ b/src/router.py\n"
        "@@ -1,3 +1,5 @@\n"
        " def route(path: str) -> str:\n"
        "-    return path.strip()\n"
        "+    cleaned = path.strip()\n"
        "+    return cleaned or '/'\n"
    )
    base_source = "def route(path: str) -> str:\n    return path.strip()\n"
    head_source = (
        "def route(path: str) -> str:\n    cleaned = path.strip()\n    return cleaned or '/'\n"
    )
    commit_message = "fix(router): fallback to root path when stripped path is empty"

    report = audit_pr_bundle(
        diff_text=diff_text,
        base_source=base_source,
        head_source=head_source,
        commit_message=commit_message,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
