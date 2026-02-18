# Artifacts (Protocol Templates / Schemas)

This directory contains **methods artifacts** referenced by the manuscript.
The goal is to provide reusable scaffolds for designing controlled evaluations of **desktop AI agents**.

**Important:** This package does **not** ship empirical run logs nor synthesized "experiment results." Apply the templates and scripts to your own runs.

## Contents

### Core protocol artifacts
- `protocol_checklist.md`
  - Step-by-step checklist (P0–P5) for designing controlled studies.

- `task_suite_template.json`
  - Task-suite / task-card template (start/goal state, constraints, risk tags, success checks, partial credit).

- `success_check_patterns.md`
  - Practical patterns and cautions for executable success checks (file hash, snapshots, invariants, partial credit).

- `environment_manifest_template.json`
  - Template for environment pinning and reset documentation (OS/apps/locale/timezone/network/reset).

- `log_schema.json`
  - Audit-supporting event schema designed to capture an **evidence chain** (perception → decision → action)
    via explicit linking fields (`event_id`, `parent_event_id`, `span_id`, `step_id`, `evidence_id`, `decision_id`).
  - Perception is grounded to **observation traces** (screenshots / UI trees). If you log model-generated recognition,
    record it separately as an optional `perception_claim` event linked by `evidence_id` (do not treat probabilistic text as the observation itself).

- `error_injection_catalog.json`
  - Error-injection catalog with comparability rules, detection definitions, and stop rules.

### Examples (format examples, not results)
- `examples/task_card_T_EMAIL_DRAFT_ATTACH.json`
- `examples/environment_manifest_example.json`
- `examples/success_check_snapshot.py`

These are format examples to show how to fill the templates. They are not associated with any empirical study.

## Scripts
- `scripts/compute_metrics.py`
  - Reference implementation to compute **computable metrics** from JSONL run logs, including traceability tier coverage (T1–T4).
  - Provide your own `runs_dir` containing `*.jsonl` files.

- `scripts/validate_artifacts.py`
  - Smoke test that validates:
    - JSON artifacts are parseable,
    - required top-level keys exist,
    - and example files conform to the intended structure.

## Smoke test
From this directory:
```bash
python3 scripts/validate_artifacts.py
```

## Metric computation (when you have run logs)
```bash
python3 scripts/compute_metrics.py --runs_dir /path/to/runs --out metrics.csv
```
