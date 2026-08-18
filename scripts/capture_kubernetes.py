"""Render and schema-check the optional Kubernetes transfer path locally."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kubectl", default="kubectl")
    parser.add_argument("--kubeconform", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise SystemExit(f"refusing to overwrite existing evidence directory: {output}")
    output.mkdir(parents=True)

    render = subprocess.run(
        [args.kubectl, "kustomize", "k8s"],
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
    )
    if render.returncode != 0:
        raise RuntimeError(render.stderr)
    rendered = render.stdout
    required_fragments = [
        "kind: Deployment",
        "kind: Service",
        "livenessProbe:",
        "readinessProbe:",
        "automountServiceAccountToken: false",
        "readOnlyRootFilesystem: true",
        "runAsNonRoot: true",
        "@sha256:",
    ]
    missing = [fragment for fragment in required_fragments if fragment not in rendered]
    if missing:
        raise RuntimeError(f"rendered manifest is missing required fragments: {missing}")

    schema = subprocess.run(
        [str(args.kubeconform.resolve()), "-strict", "-summary"],
        cwd=ROOT,
        input=rendered,
        capture_output=True,
        check=False,
        text=True,
    )
    if schema.returncode != 0:
        raise RuntimeError(schema.stdout + schema.stderr)

    (output / "rendered.yaml").write_text(rendered, encoding="utf-8")
    summary = {
        "status": "PASS",
        "resources": 2,
        "schema_validator": "kubeconform v0.8.0",
        "schema_summary": (schema.stdout + schema.stderr).strip(),
        "cluster_contacted": False,
        "cloud_resources_created": 0,
        "required_fragments_present": len(required_fragments),
    }
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
