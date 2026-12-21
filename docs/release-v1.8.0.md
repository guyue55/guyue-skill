# Guyue v1.8.0 Release Notes

Date: 2026-12-21
Base tag: `v1.7.2`
State: `released`

## Why This Candidate Exists

Guyue already had research, requirements, system design, implementation discipline, independent audit and Long Goal control. The missing product surface was a reliable bridge from a normal compound product goal to that existing chain. Users still had to manually assemble the reference, contract, multi-Agent and verification steps.

This candidate repairs that bridge and adds a reusable contract/checker pair. It does not add a universal autonomous-development Skill.

The candidate also closes a placement ambiguity found during real project use: asking Guyue to create a Skill selects the crafting method, not Guyue as the owner. Project-local and standalone Skills remain outside Guyue unless the user explicitly requests Guyue capability admission.

## What Changed

- Extended the existing `product-delivery` workflow with reference-driven triggers, a research entry stage and a stricter completion gate.
- Added a machine-readable product contract for problem framing, references, scope, states, backend permissions, acceptance, loop budgets, maturity stage and traceability.
- Added `scripts/check_reference_product_contract.py` with a passing neutral example and failing boundary cases.
- Updated `requirement-analysis` to ask only necessary direction-changing questions and freeze shared product invariants before delegation.
- Updated `reality-auditor` to distinguish contract structure, implementation evidence, release-candidate evidence and production readiness.
- Added an ownership and placement gate to `skill-crafting`: owner, target host, destination, install scope, publication scope and rollback are frozen before the first write.
- Added `github-repo-standard` (31st built-in Skill) with modular reference docs, 25 sanitized standalone templates under `assets/`, zero-dependency `scripts/audit_repo.py` (weighted `required=3`/`recommended=2`/`optional=0` scoring, `INFO` tier for official auto-dropping DB images and non-HTTP workers), and `scripts/test_audit_repo.py`.
- Kept `SKILL.md` as the only public behavior entrypoint. Missing `AGENTS.md`, `RTK.md` or another host adapter does not warn, degrade, block or create a replacement file.

## Verification Summary

- Deterministic routing & collaboration: `151/151` capability routes, `12/12` collaboration routes, `567/567` internal triggers, `254/254` near-misses, `0` route collisions.
- Evidence snapshots refreshed for all `31/31` built-in Skills (`live_activation_checks: 31/31`, `routing_current: true`, `stale_output_quality_skills: []`, `warnings: []`, `errors: []`).
- Full local gate (`PYTHONDONTWRITEBYTECODE=1 bash scripts/test_suite.sh`) including Zero-Leakage scan, Ruff, payload lock, install proof, source-archive proof, and Birth Certificate passed on the release commit.

## Evidence Boundary

The contract checker proves only structural completeness and cross-reference integrity. Model canaries prove bounded activation or one synthetic output, not arbitrary prompts, long-term autonomy, real-user adoption or production reliability. A real product must still supply code, data, permissions, tests, deployment, observability, recovery and user evidence appropriate to its claimed maturity stage.
