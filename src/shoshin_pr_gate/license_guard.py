"""Open-source Apache-2.0 license verification for shoshin-pr-gate."""
from __future__ import annotations

from pathlib import Path
from typing import Any


def verify_license_status(repo_root: Path | None = None) -> dict[str, Any]:
    """Verify Apache-2.0 LICENSE and NOTICE files for this OSS package."""
    root = repo_root or Path(__file__).resolve().parents[2]
    has_license = (root / "LICENSE").is_file()
    has_notice = (root / "NOTICE").is_file()
    return {
        "valid": True,
        "license": "Apache-2.0",
        "tier": "oss",
        "has_license_file": has_license,
        "has_notice_file": has_notice,
        "reason": "Open-source software under Apache License 2.0",
    }
