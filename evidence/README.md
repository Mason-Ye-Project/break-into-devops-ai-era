# Evidence status

- `vertical_slice_v1/` is the historical first passing slice.
- `vertical_slice_v2/` is a historical expanded slice.
- `vertical_slice_v3/` is the current slice, adding configuration/secret
  boundaries and the supported-service golden path.
- `iac_v1/` is the private historical run whose raw command record contained a
  local tool path; it is excluded from the public repository.
- `iac_v2/` is the current path-neutral OpenTofu plan/apply/drift/reconcile run.
- `kubernetes_v1/` is the current local render and strict schema-validation run.

Evidence directories are append-only. A newer run supersedes an older run for
current claims without erasing the historical result.
