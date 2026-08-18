"""Generate a tiny owned service skeleton with an explicit escape hatch."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


FILES = {
    "README.md": "# Generated service\n\nRun `python -m unittest discover -s tests -v`.\n",
    "OWNERS": "northstar-platform\n",
    "service.py": (
        '"""Generated health boundary."""\n\n'
        "def health() -> dict[str, str]:\n"
        '    return {"status": "up"}\n'
    ),
    "tests/test_service.py": (
        "import unittest\n\n"
        "from service import health\n\n\n"
        "class HealthTests(unittest.TestCase):\n"
        "    def test_health(self):\n"
        '        self.assertEqual(health(), {"status": "up"})\n'
    ),
}


def scaffold(output: Path, service_name: str) -> dict[str, Any]:
    if output.exists() and any(output.iterdir()):
        raise ValueError("output must be absent or empty")
    if not service_name.replace("-", "").isalnum():
        raise ValueError("service name must use letters, numbers, or hyphens")
    output.mkdir(parents=True, exist_ok=True)
    for relative, content in FILES.items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    contract = {
        "service": service_name,
        "owner": "northstar-platform",
        "supported_defaults": ["health contract", "unit test", "ownership file"],
        "escape_hatch": "Open a reviewed change explaining why a default does not fit.",
        "guarantees": ["generated files are inspectable", "unit test is runnable"],
        "non_guarantees": ["production readiness", "security certification", "availability"],
    }
    (output / "platform_contract.json").write_text(
        json.dumps(contract, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {"output": output.name, "files_created": len(FILES) + 1, "contract": contract}
