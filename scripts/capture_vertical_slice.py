"""Capture the book's first end-to-end evidence run without external services."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(
    label: str,
    arguments: list[str],
    expected: int = 0,
    env_updates: dict[str, str] | None = None,
) -> dict[str, object]:
    command = [sys.executable, *arguments]
    environment = os.environ.copy()
    environment.update(env_updates or {})
    completed = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
        env=environment,
    )
    if completed.returncode != expected:
        raise RuntimeError(
            f"{label} returned {completed.returncode}; expected {expected}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return {
        "label": label,
        "command": "python " + " ".join(arguments),
        "expected_exit": expected,
        "actual_exit": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output
    if not output.is_absolute():
        output = ROOT / output
    if output.exists():
        raise SystemExit(f"refusing to overwrite existing evidence directory: {output}")
    output.mkdir(parents=True)
    relative = output.relative_to(ROOT)
    state = relative / "state"
    dist_v1 = relative / "dist-v1"
    dist_v2 = relative / "dist-v2"

    records = [
        run("unit tests", ["-m", "unittest", "discover", "-s", "tests", "-v"]),
        run("environment doctor", ["-m", "northstar_lab", "doctor"]),
        run("accepted request trace", ["-m", "northstar_lab", "trace"]),
        run(
            "held request trace",
            ["-m", "northstar_lab", "trace", "--dependency", "down"],
        ),
        run(
            "build v0.1.0",
            [
                "-m",
                "northstar_lab",
                "build",
                "--output",
                str(dist_v1),
                "--version",
                "0.1.0",
            ],
        ),
        run(
            "deploy v0.1.0",
            [
                "-m",
                "northstar_lab",
                "--state-root",
                str(state),
                "deploy",
                "--manifest",
                str(dist_v1 / "release_manifest.json"),
                "--artifact",
                str(dist_v1 / "northstar-relay-0.1.0.zip"),
            ],
        ),
        run(
            "build v0.2.0",
            [
                "-m",
                "northstar_lab",
                "build",
                "--output",
                str(dist_v2),
                "--version",
                "0.2.0",
            ],
        ),
        run(
            "reject artifact and manifest identity mismatch",
            [
                "-m",
                "northstar_lab",
                "--state-root",
                str(state),
                "deploy",
                "--environment",
                "identity-check",
                "--manifest",
                str(dist_v1 / "release_manifest.json"),
                "--artifact",
                str(dist_v2 / "northstar-relay-0.2.0.zip"),
            ],
            expected=2,
        ),
        run(
            "deploy v0.2.0",
            [
                "-m",
                "northstar_lab",
                "--state-root",
                str(state),
                "deploy",
                "--manifest",
                str(dist_v2 / "release_manifest.json"),
                "--artifact",
                str(dist_v2 / "northstar-relay-0.2.0.zip"),
            ],
        ),
        run(
            "probe v0.2.0",
            ["-m", "northstar_lab", "--state-root", str(state), "probe"],
        ),
        run(
            "inject dependency failure",
            [
                "-m",
                "northstar_lab",
                "--state-root",
                str(state),
                "inject",
                "dependency-down",
            ],
        ),
        run(
            "failed readiness probe",
            ["-m", "northstar_lab", "--state-root", str(state), "probe"],
            expected=2,
        ),
        run(
            "rollback to v0.1.0",
            ["-m", "northstar_lab", "--state-root", str(state), "rollback"],
        ),
        run(
            "post-rollback probe",
            ["-m", "northstar_lab", "--state-root", str(state), "probe"],
        ),
        run(
            "reject unsafe AI candidate",
            [
                "-m",
                "northstar_lab",
                "ai-review",
                "ai_candidates/unsafe_ci_candidate.yml",
            ],
            expected=2,
        ),
        run(
            "reject unsafe AI container candidate",
            ["-m", "northstar_lab", "ai-review", "ai_candidates/unsafe.Dockerfile"],
            expected=2,
        ),
        run(
            "reject unsafe AI infrastructure candidate",
            [
                "-m",
                "northstar_lab",
                "ai-review",
                "ai_candidates/unsafe_infrastructure.tf",
            ],
            expected=2,
        ),
        run(
            "observe synthetic window",
            [
                "-m",
                "northstar_lab",
                "observe",
                "--requests",
                "20",
                "--fail-every",
                "10",
                "--target",
                "0.95",
            ],
        ),
        run("build incident packet", ["-m", "northstar_lab", "incident"]),
        run(
            "reject missing required synthetic secret",
            ["-m", "northstar_lab", "config", "--require-synthetic-secret"],
            expected=2,
        ),
        run(
            "accept present synthetic secret without retaining value",
            ["-m", "northstar_lab", "config", "--require-synthetic-secret"],
            env_updates={"NORTHSTAR_SYNTHETIC_DELIVERY_TOKEN": "synthetic-evidence-value"},
        ),
        run(
            "detect synthetic token fixture",
            [
                "-m",
                "northstar_lab",
                "secret-scan",
                "ai_candidates/synthetic_secret_leak.txt",
            ],
            expected=2,
        ),
        run(
            "generate supported service path",
            [
                "-m",
                "northstar_lab",
                "scaffold",
                "--output",
                str(relative / "golden-path"),
                "--service-name",
                "booking-worker",
            ],
        ),
    ]

    by_label = {str(record["label"]): record for record in records}
    final_probe = json.loads(str(by_label["post-rollback probe"]["stdout"]))
    unsafe_review = json.loads(str(by_label["reject unsafe AI candidate"]["stdout"]))
    observation = json.loads(str(by_label["observe synthetic window"]["stdout"]))
    incident = json.loads(str(by_label["build incident packet"]["stdout"]))
    secret_config = json.loads(
        str(by_label["accept present synthetic secret without retaining value"]["stdout"])
    )
    secret_scan = json.loads(str(by_label["detect synthetic token fixture"]["stdout"]))
    scaffold_result = json.loads(str(by_label["generate supported service path"]["stdout"]))
    summary = {
        "status": "PASS",
        "checks_run": len(records),
        "rollback_restored_version": final_probe["version"],
        "rollback_decision": final_probe["decision"],
        "unsafe_ai_candidate_verdict": unsafe_review["verdict"],
        "unsafe_ai_finding_count": unsafe_review["finding_count"],
        "slo_decision": observation["slo"]["decision"],
        "slo_burn_rate": observation["slo"]["burn_rate"],
        "incident_explanation": incident["most_supported_explanation"],
        "synthetic_secret_value_retained": secret_config["settings"][
            "synthetic_secret_value_retained"
        ],
        "synthetic_token_fixture_verdict": secret_scan["verdict"],
        "golden_path_files_created": scaffold_result["files_created"],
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
