"""Command line used by the book and captured evidence."""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

from .ai_review import review_candidate
from .core import ServiceConfig, process_reminder
from .environment import (
    deploy,
    export_state,
    inject_dependency_failure,
    probe,
    rollback,
)
from .incident import investigate_dependency_incident
from .golden_path import scaffold
from .observability import evaluate_slo, synthetic_window
from .release import build_release
from .runtime_config import load_runtime_settings, safe_settings_summary
from .security import scan_file
from .server import make_server


def emit(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="northstar-lab")
    root.add_argument("--state-root", type=Path, default=Path(".lab"))
    sub = root.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor")

    trace = sub.add_parser("trace")
    trace.add_argument("--dependency", choices=("up", "down"), default="up")

    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8080)
    serve.add_argument("--environment", default="development")
    serve.add_argument("--dependency", choices=("up", "down"), default="up")

    build = sub.add_parser("build")
    build.add_argument("--package-root", type=Path, default=Path("northstar_lab"))
    build.add_argument("--output", type=Path, default=Path("dist"))
    build.add_argument("--version", default="0.1.0")

    deploy_cmd = sub.add_parser("deploy")
    deploy_cmd.add_argument("--environment", default="development")
    deploy_cmd.add_argument("--manifest", type=Path, required=True)
    deploy_cmd.add_argument("--artifact", type=Path, required=True)

    probe_cmd = sub.add_parser("probe")
    probe_cmd.add_argument("--environment", default="development")

    inject = sub.add_parser("inject")
    inject.add_argument("failure", choices=("dependency-down",))
    inject.add_argument("--environment", default="development")

    rollback_cmd = sub.add_parser("rollback")
    rollback_cmd.add_argument("--environment", default="development")

    state = sub.add_parser("state")
    state.add_argument("--environment", default="development")

    ai = sub.add_parser("ai-review")
    ai.add_argument("candidate", type=Path)
    observe = sub.add_parser("observe")
    observe.add_argument("--requests", type=int, default=20)
    observe.add_argument("--fail-every", type=int, default=10)
    observe.add_argument("--target", type=float, default=0.95)
    sub.add_parser("incident")
    config = sub.add_parser("config")
    config.add_argument("--require-synthetic-secret", action="store_true")
    secret_scan = sub.add_parser("secret-scan")
    secret_scan.add_argument("candidate", type=Path)
    scaffold_cmd = sub.add_parser("scaffold")
    scaffold_cmd.add_argument("--output", type=Path, required=True)
    scaffold_cmd.add_argument("--service-name", required=True)
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "doctor":
        checks = {
            "python_3_12_or_newer": sys.version_info >= (3, 12),
            "supported_platform": platform.system() in {"Darwin", "Linux", "Windows"},
            "state_root_parent_exists": args.state_root.parent.exists(),
        }
        emit({"checks": checks, "status": "PASS" if all(checks.values()) else "FAIL"})
        return 0 if all(checks.values()) else 2
    if args.command == "trace":
        emit(
            process_reminder(
                {"recipient_key": "learner-001", "message": "Synthetic reminder"},
                ServiceConfig(dependency_state=args.dependency),
            )
        )
        return 0
    if args.command == "serve":
        server = make_server(
            args.host,
            args.port,
            ServiceConfig(environment=args.environment, dependency_state=args.dependency),
        )
        print(f"northstar-relay listening on http://{args.host}:{args.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0
    if args.command == "build":
        emit(build_release(args.package_root, args.output, args.version))
        return 0
    if args.command == "deploy":
        try:
            result = deploy(
                args.state_root,
                args.environment,
                args.manifest,
                args.artifact,
            )
        except ValueError as error:
            emit({"status": "REJECT", "reason": str(error)})
            return 2
        emit(result)
        return 0
    if args.command == "probe":
        result = probe(args.state_root, args.environment)
        emit(result)
        return 0 if result["decision"] == "SERVE" else 2
    if args.command == "inject":
        emit(inject_dependency_failure(args.state_root, args.environment))
        return 0
    if args.command == "rollback":
        emit(rollback(args.state_root, args.environment))
        return 0
    if args.command == "state":
        emit(export_state(args.state_root, args.environment))
        return 0
    if args.command == "ai-review":
        result = review_candidate(args.candidate)
        emit(result)
        return 2 if result["verdict"] == "REJECT" else 0
    if args.command == "observe":
        window = synthetic_window(args.requests, args.fail_every)
        emit({"window": window, "slo": evaluate_slo(window, args.target)})
        return 0
    if args.command == "incident":
        emit(investigate_dependency_incident())
        return 0
    if args.command == "config":
        try:
            settings = load_runtime_settings(
                os.environ,
                require_synthetic_secret=args.require_synthetic_secret,
            )
        except ValueError as error:
            emit({"status": "REJECT", "reason": str(error)})
            return 2
        emit({"status": "PASS", "settings": safe_settings_summary(settings)})
        return 0
    if args.command == "secret-scan":
        result = scan_file(args.candidate)
        emit(result)
        return 2 if result["verdict"] == "REJECT" else 0
    if args.command == "scaffold":
        emit(scaffold(args.output, args.service_name))
        return 0
    raise AssertionError(f"unhandled command: {args.command}")
