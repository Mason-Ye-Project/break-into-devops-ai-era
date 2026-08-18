"""Small deterministic scanner for the lab's explicitly synthetic token form."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


SYNTHETIC_TOKEN = re.compile(r"NORTHSTAR_SYNTHETIC_TOKEN_[A-Z0-9]{16,}")


def scan_file(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    matches = list(SYNTHETIC_TOKEN.finditer(text))
    return {
        "path": path.name,
        "finding_count": len(matches),
        "findings": [
            {
                "line": text.count("\n", 0, match.start()) + 1,
                "kind": "synthetic_token_pattern",
                "value_disclosed": False,
            }
            for match in matches
        ],
        "verdict": "REJECT" if matches else "PASS",
    }
