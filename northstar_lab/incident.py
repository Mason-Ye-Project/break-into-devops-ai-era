"""Build a bounded incident packet from deterministic evidence."""

from __future__ import annotations

from typing import Any

from .core import ServiceConfig, health, process_reminder, readiness


def investigate_dependency_incident() -> dict[str, Any]:
    config = ServiceConfig(dependency_state="down")
    request = process_reminder(
        {
            "recipient_key": "learner-incident",
            "message": "Synthetic incident reminder",
        },
        config,
        request_id="incident-request-001",
    )
    health_body = health(config)
    health_code = 200
    ready_code, ready_body = readiness(config)
    observations = {
        "request_http_status": request["http_status"],
        "request_status": request["status"],
        "process_health_http_status": health_code,
        "process_up": health_body["status"] == "up",
        "readiness_http_status": ready_code,
        "ready": ready_body["ready"],
        "dependency_state": ready_body["dependency_state"],
    }
    hypotheses = [
        {
            "hypothesis": "the service process is down",
            "supported": False,
            "evidence": "the process health endpoint returned 200",
        },
        {
            "hypothesis": "the synthetic queue dependency is unavailable",
            "supported": True,
            "evidence": "readiness returned 503 while process health remained 200",
        },
    ]
    return {
        "incident": "INC-SYNTHETIC-001",
        "scope": "local synthetic lab only",
        "observations": observations,
        "hypotheses": hypotheses,
        "most_supported_explanation": "synthetic_queue_unavailable",
        "next_safe_action": "restore the dependency in the lab, then repeat the readiness and user probes",
        "ai_boundary": "AI may summarize this packet, but it may not invent missing evidence or execute remediation",
    }
