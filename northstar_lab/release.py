"""Deterministic release artifact construction."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any, Iterable

from .core import canonical_json


FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_files(package_root: Path) -> Iterable[Path]:
    yield from sorted(
        path
        for path in package_root.rglob("*.py")
        if "__pycache__" not in path.parts
    )


def build_release(package_root: Path, output_dir: Path, version: str) -> dict[str, Any]:
    package_root = package_root.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    records = [
        {
            "path": path.relative_to(package_root).as_posix(),
            "sha256": sha256_file(path),
        }
        for path in source_files(package_root)
    ]
    source_digest = hashlib.sha256(canonical_json(records).encode("utf-8")).hexdigest()
    source_manifest = {
        "artifact_name": "northstar-relay",
        "version": version,
        "source_digest": source_digest,
        "source_files": records,
    }
    source_manifest_bytes = (
        json.dumps(source_manifest, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")

    artifact_path = output_dir / f"northstar-relay-{version}.zip"
    with zipfile.ZipFile(artifact_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in source_files(package_root):
            relative = path.relative_to(package_root).as_posix()
            info = zipfile.ZipInfo(f"northstar_lab/{relative}", FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
        info = zipfile.ZipInfo("source_manifest.json", FIXED_ZIP_TIME)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        archive.writestr(info, source_manifest_bytes)

    artifact_digest = sha256_file(artifact_path)
    release_manifest = {
        **source_manifest,
        "artifact_file": artifact_path.name,
        "artifact_sha256": artifact_digest,
    }
    manifest_path = output_dir / "release_manifest.json"
    manifest_path.write_text(
        json.dumps(release_manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    digest_path = output_dir / f"{artifact_path.name}.sha256"
    digest_path.write_text(f"{artifact_digest}  {artifact_path.name}\n", encoding="utf-8")
    return {
        "artifact": str(artifact_path),
        "artifact_sha256": artifact_digest,
        "manifest": str(manifest_path),
        "source_digest": source_digest,
        "version": version,
    }
