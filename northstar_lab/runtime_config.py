"""Load runtime configuration without retaining the synthetic secret value."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .core import ServiceConfig


@dataclass(frozen=True)
class RuntimeSettings:
    config: ServiceConfig
    synthetic_secret_loaded: bool


def load_runtime_settings(
    environ: Mapping[str, str], *, require_synthetic_secret: bool = False
) -> RuntimeSettings:
    config = ServiceConfig(
        environment=environ.get("NORTHSTAR_ENVIRONMENT", "development"),
        dependency_state=environ.get("NORTHSTAR_DEPENDENCY_STATE", "up"),
        queue_name=environ.get("NORTHSTAR_QUEUE_NAME", "synthetic-reminders"),
    )
    config.validate()
    secret = environ.get("NORTHSTAR_SYNTHETIC_DELIVERY_TOKEN", "")
    secret_loaded = bool(secret)
    if require_synthetic_secret and not secret_loaded:
        raise ValueError("NORTHSTAR_SYNTHETIC_DELIVERY_TOKEN is required")
    return RuntimeSettings(config=config, synthetic_secret_loaded=secret_loaded)


def safe_settings_summary(settings: RuntimeSettings) -> dict[str, object]:
    return {
        "environment": settings.config.environment,
        "dependency_state": settings.config.dependency_state,
        "queue_name": settings.config.queue_name,
        "synthetic_secret_loaded": settings.synthetic_secret_loaded,
        "synthetic_secret_value_retained": False,
    }
