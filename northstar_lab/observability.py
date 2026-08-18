"""Deterministic telemetry and an intentionally small SLO exercise."""

from __future__ import annotations

from typing import Any

from .core import ServiceConfig, process_reminder


def synthetic_window(total: int = 20, fail_every: int = 10) -> dict[str, Any]:
    if total <= 0 or fail_every <= 0:
        raise ValueError("total and fail_every must be positive")
    traces = []
    good = 0
    for index in range(1, total + 1):
        dependency = "down" if index % fail_every == 0 else "up"
        result = process_reminder(
            {
                "recipient_key": f"learner-{index:03d}",
                "message": "Synthetic reminder",
            },
            ServiceConfig(dependency_state=dependency),
            request_id=f"window-request-{index:03d}",
        )
        accepted = result["http_status"] == 202
        good += int(accepted)
        traces.append(
            {
                "request_id": result["request_id"],
                "http_status": result["http_status"],
                "accepted": accepted,
                "events": [event["event"] for event in result["events"]],
            }
        )
    bad = total - good
    return {
        "metrics": {
            "requests_total": total,
            "requests_good": good,
            "requests_bad": bad,
            "availability": round(good / total, 4),
        },
        "traces": traces,
    }


def evaluate_slo(window: dict[str, Any], target: float = 0.95) -> dict[str, Any]:
    if not 0 < target < 1:
        raise ValueError("target must be between zero and one")
    metrics = window["metrics"]
    error_rate = metrics["requests_bad"] / metrics["requests_total"]
    allowed_error_rate = 1 - target
    burn_rate = round(error_rate / allowed_error_rate, 2)
    return {
        "target": target,
        "observed_availability": metrics["availability"],
        "error_rate": round(error_rate, 4),
        "allowed_error_rate": round(allowed_error_rate, 4),
        "burn_rate": burn_rate,
        "decision": "INVESTIGATE" if burn_rate >= 2 else "OBSERVE",
        "teaching_boundary": "single-window synthetic example; not a production paging policy",
    }
