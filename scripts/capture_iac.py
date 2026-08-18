"""Run the local OpenTofu plan/apply/drift/reconcile evidence path."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def execute(
    label: str,
    command: list[str],
    cwd: Path,
    expected: tuple[int, ...] = (0,),
) -> dict[str, object]:
    completed = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        check=False,
        text=True,
    )
    if completed.returncode not in expected:
        raise RuntimeError(
            f"{label} returned {completed.returncode}; expected {expected}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return {
        "label": label,
        "command": " ".join([Path(command[0]).name, *command[1:]]),
        "expected_exits": list(expected),
        "actual_exit": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tofu", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    tofu = args.tofu.resolve()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise SystemExit(f"refusing to overwrite existing evidence directory: {output}")
    work = output / "work"
    work.mkdir(parents=True)
    for source in sorted((ROOT / "iac").glob("*.tf")):
        shutil.copy2(source, work / source.name)

    records = [
        execute("version", [str(tofu), "version"], work),
        execute("format check", [str(tofu), "fmt", "-check", "-diff"], work),
        execute("initialize", [str(tofu), "init", "-input=false"], work),
        execute("validate", [str(tofu), "validate"], work),
        execute(
            "create saved plan",
            [str(tofu), "plan", "-input=false", "-out=approved.tfplan"],
            work,
        ),
        execute(
            "apply saved plan",
            [str(tofu), "apply", "-input=false", "approved.tfplan"],
            work,
        ),
    ]

    managed = work / "generated" / "development" / "release.json"
    approved_content = json.loads(managed.read_text(encoding="utf-8"))
    managed.write_text('{"changed_outside_opentofu":true}\n', encoding="utf-8")
    records.append(
        execute(
            "detect drift",
            [str(tofu), "plan", "-input=false", "-detailed-exitcode"],
            work,
            expected=(2,),
        )
    )
    records.append(
        execute(
            "reconcile desired state",
            [str(tofu), "apply", "-auto-approve", "-input=false"],
            work,
        )
    )
    restored_content = json.loads(managed.read_text(encoding="utf-8"))
    if restored_content != approved_content:
        raise RuntimeError("reconciliation did not restore the approved release record")

    summary = {
        "status": "PASS",
        "checks_run": len(records),
        "drift_exit_code": 2,
        "reconciled": True,
        "environment": restored_content["environment"],
        "release_version": restored_content["version"],
        "cloud_resources_created": 0,
    }
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output / "transcript.json").write_text(
        json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
