"""Local desired/deployed state and recovery evidence."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from .release import sha256_file


def _path(state_root: Path, environment: str) -> Path:
    if not environment.replace("-", "").isalnum():
        raise ValueError("environment must use letters, numbers, or hyphens")
    return state_root / "environments" / f"{environment}.json"


def _read(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"current": None, "history": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def deploy(
    state_root: Path,
    environment: str,
    manifest_path: Path,
    artifact_path: Path,
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    actual_digest = sha256_file(artifact_path)
    expected_digest = manifest.get("artifact_sha256")
    expected_file = manifest.get("artifact_file")
    if expected_digest is None or expected_file is None:
        raise ValueError("release manifest is missing artifact identity")
    if artifact_path.name != expected_file or actual_digest != expected_digest:
        raise ValueError("artifact identity does not match release manifest")

    target = _path(state_root, environment)
    state = _read(target)
    if state["current"] is not None:
        state["history"].append(deepcopy(state["current"]))
    current = {
        "environment": environment,
        "version": manifest["version"],
        "artifact_name": artifact_path.name,
        "artifact_sha256": actual_digest,
        "source_digest": manifest["source_digest"],
        "process_status": "up",
        "dependency_state": "up",
    }
    state["current"] = current
    _write(target, state)
    return current


def inject_dependency_failure(state_root: Path, environment: str) -> dict[str, Any]:
    target = _path(state_root, environment)
    state = _read(target)
    if state["current"] is None:
        raise ValueError("cannot inject a failure before a deployment")
    state["current"]["dependency_state"] = "down"
    _write(target, state)
    return deepcopy(state["current"])


def probe(state_root: Path, environment: str) -> dict[str, Any]:
    state = _read(_path(state_root, environment))
    current = state["current"]
    if current is None:
        return {
            "environment": environment,
            "process_up": False,
            "ready": False,
            "user_probe": "failed",
            "decision": "HOLD",
            "reason": "not_deployed",
        }
    process_up = current["process_status"] == "up"
    ready = process_up and current["dependency_state"] == "up"
    return {
        "environment": environment,
        "version": current["version"],
        "artifact_sha256": current["artifact_sha256"],
        "process_up": process_up,
        "ready": ready,
        "user_probe": "passed" if ready else "failed",
        "decision": "SERVE" if ready else "RECOVER",
        "reason": "healthy" if ready else "dependency_unavailable",
    }


def rollback(state_root: Path, environment: str) -> dict[str, Any]:
    target = _path(state_root, environment)
    state = _read(target)
    if not state["history"]:
        raise ValueError("no previous state is available for rollback")
    failed = deepcopy(state["current"])
    restored = state["history"].pop()
    state["current"] = restored
    _write(target, state)
    return {"failed_state": failed, "restored_state": deepcopy(restored)}


def export_state(state_root: Path, environment: str) -> dict[str, Any]:
    return _read(_path(state_root, environment))
