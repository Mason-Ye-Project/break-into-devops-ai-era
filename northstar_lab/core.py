"""Small, inspectable service behavior used throughout the book."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


SERVICE_NAME = "northstar-relay"


@dataclass(frozen=True)
class ServiceConfig:
    environment: str = "development"
    dependency_state: str = "up"
    queue_name: str = "synthetic-reminders"

    def validate(self) -> None:
        if self.dependency_state not in {"up", "down"}:
            raise ValueError("dependency_state must be 'up' or 'down'")
        if not self.environment.strip():
            raise ValueError("environment must not be blank")
        if not self.queue_name.strip():
            raise ValueError("queue_name must not be blank")


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def stable_id(prefix: str, value: Any, length: int = 12) -> str:
    digest = hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
    return f"{prefix}-{digest[:length]}"


def process_reminder(
    payload: dict[str, Any],
    config: ServiceConfig,
    *,
    request_id: str = "request-demo-001",
) -> dict[str, Any]:
    """Process one synthetic reminder and return its complete bounded trace."""

    config.validate()
    events: list[dict[str, Any]] = [
        {
            "event": "request_received",
            "request_id": request_id,
            "service": SERVICE_NAME,
        },
        {
            "event": "configuration_loaded",
            "environment": config.environment,
            "queue_name": config.queue_name,
        },
    ]

    required = {"recipient_key", "message"}
    missing = sorted(required.difference(payload))
    if missing:
        events.append({"event": "request_rejected", "missing_fields": missing})
        return {
            "http_status": 400,
            "status": "rejected",
            "request_id": request_id,
            "events": events,
        }

    events.append(
        {
            "event": "dependency_checked",
            "dependency": "synthetic_queue",
            "state": config.dependency_state,
        }
    )
    if config.dependency_state == "down":
        events.append(
            {
                "event": "request_held",
                "reason": "dependency_unavailable",
            }
        )
        return {
            "http_status": 503,
            "status": "held",
            "request_id": request_id,
            "events": events,
        }

    queue_record = {
        "recipient_key": str(payload["recipient_key"]),
        "message": str(payload["message"]),
        "queue_name": config.queue_name,
    }
    queue_id = stable_id("queue", queue_record)
    events.append(
        {
            "event": "queue_write",
            "queue_id": queue_id,
            "queue_name": config.queue_name,
        }
    )
    return {
        "http_status": 202,
        "status": "accepted",
        "request_id": request_id,
        "queue_id": queue_id,
        "events": events,
    }


def health(config: ServiceConfig) -> dict[str, Any]:
    config.validate()
    return {"service": SERVICE_NAME, "status": "up"}


def readiness(config: ServiceConfig) -> tuple[int, dict[str, Any]]:
    config.validate()
    ready = config.dependency_state == "up"
    return (
        200 if ready else 503,
        {
            "service": SERVICE_NAME,
            "ready": ready,
            "dependency_state": config.dependency_state,
        },
    )
