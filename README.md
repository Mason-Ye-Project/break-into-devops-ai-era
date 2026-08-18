# Northstar Relay lab

This is the deterministic companion lab for *Break Into DevOps in the AI Era*.
All service data, identifiers, failures, workflows, and incidents are synthetic.

## Quick check

```bash
python -m unittest discover -s tests -v
python -m northstar_lab doctor
python -m northstar_lab trace
```

The lab now covers a deterministic release, two local environments, failure
injection, real version rollback, health versus readiness, synthetic telemetry,
an SLO decision, bounded incident reasoning, saved AI-candidate review, local
OpenTofu drift reconciliation, and an optional Kubernetes transfer path.

GitHub Actions builds the pinned container and runs it with a read-only
filesystem, no Linux capabilities, no privilege escalation, and a non-root
user before probing health, readiness, and one synthetic request.
