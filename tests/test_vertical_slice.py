from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from northstar_lab.ai_review import review_candidate
from northstar_lab.core import ServiceConfig, process_reminder, readiness
from northstar_lab.environment import (
    deploy,
    inject_dependency_failure,
    probe,
    rollback,
)
from northstar_lab.incident import investigate_dependency_incident
from northstar_lab.golden_path import scaffold
from northstar_lab.observability import evaluate_slo, synthetic_window
from northstar_lab.release import build_release
from northstar_lab.runtime_config import load_runtime_settings, safe_settings_summary
from northstar_lab.security import scan_file


ROOT = Path(__file__).resolve().parents[1]


class RequestTraceTests(unittest.TestCase):
    def test_module_entry_point_runs_doctor(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "northstar_lab", "doctor"],
            cwd=ROOT,
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["status"], "PASS")

    def test_accepted_request_has_bounded_trace(self) -> None:
        result = process_reminder(
            {"recipient_key": "learner-001", "message": "Synthetic reminder"},
            ServiceConfig(),
        )
        self.assertEqual(result["http_status"], 202)
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(
            [event["event"] for event in result["events"]],
            [
                "request_received",
                "configuration_loaded",
                "dependency_checked",
                "queue_write",
            ],
        )

    def test_dependency_failure_holds_request(self) -> None:
        result = process_reminder(
            {"recipient_key": "learner-001", "message": "Synthetic reminder"},
            ServiceConfig(dependency_state="down"),
        )
        self.assertEqual(result["http_status"], 503)
        self.assertEqual(result["status"], "held")
        self.assertNotIn("queue_id", result)

    def test_health_and_readiness_are_distinct(self) -> None:
        code, body = readiness(ServiceConfig(dependency_state="down"))
        self.assertEqual(code, 503)
        self.assertFalse(body["ready"])


class ReleaseAndRecoveryTests(unittest.TestCase):
    def test_build_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one = build_release(ROOT / "northstar_lab", Path(first), "0.1.0")
            two = build_release(ROOT / "northstar_lab", Path(second), "0.1.0")
            self.assertEqual(one["source_digest"], two["source_digest"])
            self.assertEqual(one["artifact_sha256"], two["artifact_sha256"])

    def test_failure_and_rollback_restore_readiness(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            first = build_release(ROOT / "northstar_lab", temp_path / "dist-v1", "0.1.0")
            second = build_release(ROOT / "northstar_lab", temp_path / "dist-v2", "0.2.0")
            state_root = temp_path / "state"
            deploy(
                state_root,
                "development",
                Path(first["manifest"]),
                Path(first["artifact"]),
            )
            deploy(
                state_root,
                "development",
                Path(second["manifest"]),
                Path(second["artifact"]),
            )
            self.assertEqual(probe(state_root, "development")["decision"], "SERVE")
            self.assertEqual(probe(state_root, "development")["version"], "0.2.0")
            inject_dependency_failure(state_root, "development")
            failed = probe(state_root, "development")
            self.assertEqual(failed["decision"], "RECOVER")
            self.assertTrue(failed["process_up"])
            self.assertFalse(failed["ready"])
            rollback(state_root, "development")
            recovered = probe(state_root, "development")
            self.assertEqual(recovered["decision"], "SERVE")
            self.assertTrue(recovered["ready"])
            self.assertEqual(recovered["version"], "0.1.0")

    def test_deploy_rejects_artifact_manifest_identity_mismatch_without_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            first = build_release(ROOT / "northstar_lab", temp_path / "dist-v1", "0.1.0")
            second = build_release(ROOT / "northstar_lab", temp_path / "dist-v2", "0.2.0")
            state_root = temp_path / "state"

            with self.assertRaisesRegex(ValueError, "artifact identity does not match"):
                deploy(
                    state_root,
                    "identity-check",
                    Path(first["manifest"]),
                    Path(second["artifact"]),
                )

            self.assertFalse((state_root / "environments" / "identity-check.json").exists())


class AICandidateTests(unittest.TestCase):
    def test_saved_candidate_is_rejected_with_four_findings(self) -> None:
        result = review_candidate(ROOT / "ai_candidates" / "unsafe_ci_candidate.yml")
        self.assertEqual(result["verdict"], "REJECT")
        self.assertEqual(result["finding_count"], 4)

    def test_saved_container_candidate_is_rejected(self) -> None:
        result = review_candidate(ROOT / "ai_candidates" / "unsafe.Dockerfile")
        self.assertEqual(result["verdict"], "REJECT")
        self.assertEqual(result["candidate_type"], "container")
        self.assertEqual(result["finding_count"], 4)

    def test_saved_infrastructure_candidate_is_rejected(self) -> None:
        result = review_candidate(ROOT / "ai_candidates" / "unsafe_infrastructure.tf")
        self.assertEqual(result["verdict"], "REJECT")
        self.assertEqual(result["candidate_type"], "infrastructure")
        self.assertEqual(result["finding_count"], 4)


class ObservabilityAndIncidentTests(unittest.TestCase):
    def test_synthetic_window_connects_traces_metrics_and_slo(self) -> None:
        window = synthetic_window(total=20, fail_every=10)
        self.assertEqual(window["metrics"]["requests_bad"], 2)
        self.assertEqual(len(window["traces"]), 20)
        slo = evaluate_slo(window, target=0.95)
        self.assertEqual(slo["burn_rate"], 2.0)
        self.assertEqual(slo["decision"], "INVESTIGATE")

    def test_incident_packet_rejects_process_down_hypothesis(self) -> None:
        packet = investigate_dependency_incident()
        self.assertTrue(packet["observations"]["process_up"])
        self.assertFalse(packet["observations"]["ready"])
        self.assertEqual(
            packet["most_supported_explanation"], "synthetic_queue_unavailable"
        )


class ConfigurationSecurityAndPlatformTests(unittest.TestCase):
    def test_required_synthetic_secret_is_not_retained(self) -> None:
        settings = load_runtime_settings(
            {"NORTHSTAR_SYNTHETIC_DELIVERY_TOKEN": "synthetic-value"},
            require_synthetic_secret=True,
        )
        summary = safe_settings_summary(settings)
        self.assertTrue(summary["synthetic_secret_loaded"])
        self.assertFalse(summary["synthetic_secret_value_retained"])
        self.assertNotIn("synthetic-value", json.dumps(summary))

    def test_missing_required_synthetic_secret_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            load_runtime_settings({}, require_synthetic_secret=True)

    def test_synthetic_secret_fixture_is_detected_without_disclosure(self) -> None:
        result = scan_file(ROOT / "ai_candidates" / "synthetic_secret_leak.txt")
        self.assertEqual(result["verdict"], "REJECT")
        self.assertEqual(result["finding_count"], 1)
        self.assertFalse(result["findings"][0]["value_disclosed"])

    def test_golden_path_generates_owned_runnable_python(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "generated-service"
            result = scaffold(output, "booking-worker")
            self.assertEqual(result["files_created"], 5)
            compile((output / "service.py").read_text(encoding="utf-8"), "service.py", "exec")
            self.assertTrue((output / "OWNERS").exists())
            self.assertIn("escape_hatch", result["contract"])


if __name__ == "__main__":
    unittest.main()
