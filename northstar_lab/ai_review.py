"""Training-only lexical review of saved AI candidates.

This is deliberately small and explainable. It teaches review habits; it is
not a substitute for a production policy engine or security scanner.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def review_candidate(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if path.name.lower().startswith("dockerfile") or suffix == ".dockerfile":
        candidate_type = "container"
        rules = {
            "FROM python:latest": "base image uses a mutable latest tag",
            "USER root": "container explicitly runs as root",
            "ADD https://": "remote content enters the image without an integrity check",
            "curl -fsSL": "download-and-execute pattern needs provenance and integrity review",
        }
    elif suffix == ".tf":
        candidate_type = "infrastructure"
        rules = {
            '"0.0.0.0/0"': "network scope allows every IPv4 address",
            "public-read": "resource is configured for public read access",
            "password     =": "candidate appears to hard-code a password-like value",
            "auto_approve = true": "candidate bypasses a human plan review boundary",
        }
    else:
        candidate_type = "ci_workflow"
        rules = {
            "permissions: write-all": "workflow requests repository-wide write access",
            "pull_request_target": "workflow runs privileged code from a pull request context",
            "actions/checkout@master": "action is pinned to a mutable branch",
            "echo ${{ secrets": "workflow attempts to print a secret expression",
        }
    findings = [
        {"pattern": pattern, "finding": finding}
        for pattern, finding in rules.items()
        if pattern in text
    ]
    return {
        "candidate": path.name,
        "candidate_type": candidate_type,
        "findings": findings,
        "finding_count": len(findings),
        "verdict": "REJECT" if findings else "ACCEPT_FOR_NEXT_GATE",
        "accepted_claims": [],
        "unknowns": [
            "whether the candidate fully satisfies the requirement",
            "whether referenced dependencies are trustworthy",
            "whether a stronger policy engine would find additional issues",
        ],
    }
