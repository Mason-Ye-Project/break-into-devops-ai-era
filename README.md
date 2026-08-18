# Northstar Relay lab

The deterministic companion lab for the book **Break Into DevOps in the AI Era: An Evidence-First Career-Switch Guide to Linux, CI/CD, Containers, Infrastructure as Code, Observability, Incident Response, and AI-Assisted Operations** by Mason Ye.

This repository is the hands-on system the book builds, ships, observes, breaks, recovers, and audits. Every command in the book runs against the code here, and the source and artifact evidence the book cites is reproducible from this repository. The container image identity is a build-local result rather than a reproducible artifact reference, as noted below.

Reader path: check out the book companion release tag `v1.1.0`. The validated evidence baseline is the source snapshot recorded under `evidence/vertical_slice_v5/`.

## Safety boundary: synthetic and local-only

The practice service, called Northstar Relay, is fictional. Every identifier, message, queue, policy, threshold, incident, artifact, and token in it is synthetic and exists only to make a lesson reproducible. The lab sends no real reminders, holds no real personal data, and connects to no real customer or cloud account.

Everything the lab does happens on your own machine. The commands write only to local directories you name, open only a loopback port when you ask them to, and contact no external service. The infrastructure and Kubernetes paths, described below, are validated locally and never create a cloud resource or contact a cluster.

Two rules the book asks you to keep, and this repository is built to respect: never give an AI model standing access to a real system or the authority to approve a change on its own, and never paste real credentials, private infrastructure details, customer records, or unbounded production logs into any model. The AI exercises here use only bounded, synthetic context.

This lab promises no job, salary, production readiness, security, compliance, or a system that never fails. It offers a small system you can build and defend with evidence.

## Prerequisites

- Python 3.12 or newer (the package declares `requires-python >= 3.12`).
- A POSIX-like shell (Linux, macOS, or WSL on Windows) for the shell examples.
- Git, to clone the repository and check out the release tag.
- Optional, only for the transfer paths: OpenTofu 1.12.5 and kubeconform 0.8.0. These are not required for any core chapter.

No account, no cloud provider, no container registry, and no cluster is required for the core labs.

## Quick start: clone, set up, and run the 16 tests

```bash
git clone https://github.com/Mason-Ye-Project/break-into-devops-ai-era.git
cd break-into-devops-ai-era
git checkout v1.1.0

# Run the full deterministic test suite (16 tests)
python -m unittest discover -s tests

# Confirm your environment meets the lab's preconditions
python -m northstar_lab doctor

# Trace one synthetic request end to end
python -m northstar_lab trace
```

Check out the `v1.1.0` release tag for the reader path; that is the book companion release. The validated evidence for the digests and records below is captured under `evidence/vertical_slice_v5/`; consult it if you want to compare your runs against the recorded results.

The test suite runs 16 tests and should report `OK` with an exit code of `0`. The `doctor` command checks a new-enough Python, a recognized platform, and a writable state parent, and reports `PASS`. If either step does not match what is described here, stop and read the troubleshooting notes below before continuing.

## Command-to-learning map

The book is twenty chapters in four parts. Each part maps to a set of commands you run against this repository. Commands that make a decision set a non-zero exit code so they can gate automation.

**Part I — Seeing the system (Chapters 1–5).** Read one request through the service, review a change, and prove a pipeline can fail. Chapter 3 is a historical-forensics exercise: you inspect a past entry-point defect and its fix with `git show` and `git diff` on the recorded commits, without moving your working tree onto a broken revision, and record a small reviewable evidence note.
- `python -m northstar_lab trace` renders a bounded event trace for one synthetic request (202 accepted, or 503 held with `--dependency down`).
- `python -m northstar_lab serve` runs the standard-library HTTP server on a loopback port and exposes health, readiness, and reminder endpoints.
- `python -m northstar_lab secret-scan <file>` scans a file for the lab's synthetic token pattern; exits non-zero when the pattern is found.

**Part II — Building once, releasing deliberately (Chapters 6–10).** Turn source into an identified artifact, inspect its container, and promote and roll back.
- `python -m northstar_lab build --package-root northstar_lab --output <dir> --version <v>` packages the service into a deterministic archive containing `source_manifest.json`, writes an external `release_manifest.json` (artifact file name and `artifact_sha256`, plus artifact name, version, source digest, and source files), and writes a digest sidecar. The same source produces identical digests.
- `python -m northstar_lab deploy --environment <env> --manifest <m> --artifact <a>` verifies artifact identity against the release manifest, then records a deployment into local state (see the manifest-bound identity guarantee below).
- `python -m northstar_lab state --environment <env>` prints current and historical state.
- `python -m northstar_lab rollback --environment <env>` restores the previously deployed artifact and state.

**Part III — Declaring, observing, operating (Chapters 11–15).** Declare desired state, read signals, set an objective, and scaffold a golden path.
- `python -m northstar_lab probe --environment <env>` reports process, readiness, and user-probe state with a decision; exits 0 on `SERVE`, non-zero otherwise.
- `python -m northstar_lab inject dependency-down --environment <env>` marks the current deployment's dependency as down in local state.
- `python -m northstar_lab observe` processes a synthetic request window and evaluates it against an objective.
- `python -m northstar_lab config` reports effective non-secret configuration; `--require-synthetic-secret` exits non-zero when the required synthetic secret is absent.
- `python -m northstar_lab scaffold --output <dir>` generates a small owned-service skeleton and a platform contract.

**Part IV — AI without surrendering operations (Chapters 16–20).** Audit generated changes, triage from bounded evidence, test remediations, and assemble hiring evidence.
- `python -m northstar_lab ai-review <candidate>` reviews a saved container, infrastructure, or workflow candidate and prints findings, unknowns, and a verdict; exits non-zero on `REJECT`. It is an explainable training fixture, not a security product.
- `python -m northstar_lab incident` prints the bounded incident packet with observations, supported and unsupported hypotheses, a most-supported explanation, a next action, and its scope and AI boundary.

The full command reference, with exit codes and side effects, is Appendix B of the book.

## Manifest-bound identity guarantee

Deployment identity is enforced, not assumed. The `build` command writes an external `release_manifest.json` that records the artifact file name and its `artifact_sha256` alongside the artifact name, version, source digest, and source file list, and it writes a digest sidecar. The `deploy` command then recomputes the SHA-256 of the artifact it is handed and checks both the file name and the digest against `release_manifest.json` **before** it reads or writes any environment state.

- On a match, `deploy` records the deployment normally and exits `0`.
- On a missing identity or a mismatch, `deploy` refuses. It prints the exact rejection, exits `2`, and writes no deployment state:

```json
{"status": "REJECT", "reason": "artifact identity does not match release manifest"}
```

```
exit code: 2
```

A regression test proves this: pairing the version 0.1.0 manifest with the version 0.2.0 artifact is rejected, and no identity-check record is written. This is what makes a deployment record worth trusting: the command deploys only a pairing whose recomputed digest matches its manifest, and it fails closed, writing nothing, when they disagree.

## Evidence locations

Reproducible evidence lives under `evidence/`:
- `evidence/vertical_slice_v5/` — the current reproducible slice evidence (source and artifact digests, deployment with identity verification, probe, rollback, observe, and incident records). The slice runs 23 captured checks and passes.
- `evidence/iac_v2/` — the OpenTofu transfer-path evidence (plan, apply, drift detection, reconciliation), with zero cloud resources created.
- `evidence/kubernetes_v1/` — the kubeconform validation evidence for the rendered manifests, with no cluster contacted.

The saved AI-review candidates used in Part IV are under `ai_candidates/` (`unsafe.Dockerfile`, `unsafe_infrastructure.tf`, `unsafe_ci_candidate.yml`, and `synthetic_secret_leak.txt`).

## Reproducible identities

These identities are reproducible from the source at the reader release; a build you run from that source should match them.

- Source digest: `921ebcae97ba766614486e43f684dae7550cce41a35fbaf92d099b504fb63b05`
- v0.1.0 artifact digest: `b4b42a6de65ae684e0862fd4f675bdbd0d1445a8566cdc6e7a3dd4198e466f5f`
- v0.2.0 artifact digest: `9e8a8240b9bc39a4f38f24d11985a3b15d8d559d3f03435a9ab486f3641a03a2`

## Container identity (build-local)

The lab's `Dockerfile` builds an image that runs as user `65532` on a read-only filesystem with all Linux capabilities dropped, from a base pinned by digest. The image identity recorded by the current validated CI run is:

```
sha256:fc7bf09f61fb6ff09b5aeea28d4bcaebd8bac011bcaa808e11541d8444765d4d
```

This is a **build-local image ID**, not a published registry digest and not a multi-platform manifest digest. It identifies an image built on a clean runner during validation; it is not a claim that any image is published to a registry. Building locally on a different machine may produce a different image ID. Treat this identity as evidence of a reproducible local build, not as a distributable artifact reference.

## Optional transfer paths

These paths are enrichment, not core labs. They are validated locally and never touch a cloud account or a cluster.

**Infrastructure as code (OpenTofu 1.12.5).** The `iac/` path demonstrates the write-plan-apply workflow against a local file: format, initialize, validate, a saved plan, apply, drift detection, and reconciliation. The drift plan returns detailed exit code `2`. **Zero cloud resources are created**; the workflow manages a local file only.

**Kubernetes manifests (kubeconform 0.8.0).** The `k8s/` path renders manifests with `kubectl kustomize` and validates them with kubeconform in strict mode: 2 resources rendered (a Service and a Deployment), 2 valid, 0 invalid, 0 errors, 0 skipped. **No cluster is contacted**; this is schema validation and rendering only, not a deployment.

## AI-candidate review discipline

The book treats every AI-generated change as an untrusted candidate. The `ai-review` command encodes that discipline: it audits a saved candidate for known-dangerous patterns and returns findings, explicit unknowns, and a verdict, exiting non-zero on `REJECT` so a gate can stop a rejected candidate. The bundled candidates each carry four findings and are rejected by design.

Two honesty notes the book insists on, and this repository respects: the reviewer is an explainable training fixture, not a security product, so a clean pass means only that none of its known patterns matched, never that a candidate is safe; and you accept only the specific revisions that address every finding, never a partial cleanup. Record each material AI exercise in an assistance ledger: the bounded context you gave, what the model proposed, how you reviewed and falsified it, your verdict, and what the model did not know.

## Troubleshooting

- **`python: command not found` or an old version.** Use `python3` explicitly and confirm `python3 --version` reports 3.12 or newer; the package requires Python 3.12+.
- **`doctor` reports a failure.** It checks Python version, platform, and a writable state parent. Run from a directory you can write to, and prefer a disposable working directory.
- **`deploy` prints a `REJECT` and exits 2.** The artifact you passed does not match the release manifest you paired it with. Confirm you are pairing each artifact with its own `release_manifest.json`; the rejection is the identity check working as intended, and no state was written.
- **A `probe` exits non-zero with `not_deployed`.** Nothing is deployed in that environment yet; run `build` then `deploy` first, or point `--state-root` at the state directory you deployed into.
- **`ai-review` exits non-zero.** That is expected for the bundled unsafe candidates; a non-zero exit on `REJECT` is the stopping signal, not an error in your setup.
- **A `git checkout` reports a detached HEAD.** That is normal when checking out a tag or a specific commit; checking out `v1.1.0` leaves you at the release, and you can run the labs from there.
- **The optional transfer paths fail to run.** They need OpenTofu 1.12.5 and kubeconform 0.8.0 installed; they are not required for any core chapter, so you can skip them.

## Version and release note

The book companion release is tagged `v1.1.0`. The validated evidence for the digests and records in this document is captured under `evidence/vertical_slice_v5/`, which runs 23 checks and passes, with a 16-test unit suite, and is validated alongside OpenTofu 1.12.5 and kubeconform 0.8.0. Tool versions and platform behavior are dated observations; confirm any specific behavior against the current official documentation for the version you run.

The `v1.1.0` tag marks the book companion release. It does not imply that any container image or artifact is published to a registry, and no registry image or cloud deployment is claimed here.

## License

See the `LICENSE` file in this repository.
