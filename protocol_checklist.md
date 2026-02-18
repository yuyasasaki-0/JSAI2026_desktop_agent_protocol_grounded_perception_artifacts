# Desktop AI Agent Controlled-Study Protocol Checklist (P0–P5)

This checklist is designed for **desktop AI agents** that operate GUIs across apps (browser / mail / docs / files).
It is optimized for **controlled studies** where you want *comparability, diagnosability, and rerunnability*.

> This package focuses on protocol artifacts; it does not include empirical run datasets.

---

## P0 — Clarify the evaluation target
- [ ] What is the primary target?
  - Capability (agent architecture/model)
  - Interaction / oversight design (UI checkpoints, autonomy)
  - Safety / robustness (failure detection, recovery)
- [ ] Define what *must* be held constant vs what is manipulated.
- [ ] Decide your baseline protocol (what “typical evaluation” would log/measure) for comparison.

## P1 — Task suite as “task cards”
- [ ] Write each task as a **task card**: start state, goal state, constraints, allowed tools.
- [ ] Add **risk tags** (e.g., privacy, external communication, irreversible action).
- [ ] Add **success checks**:
  - executable when possible (file hash, DOM query, state snapshot assertion)
  - otherwise a structured human rating rubric + the evidence to be shown
- [ ] Specify partial credit (rubric) if binary success is too brittle.
- [ ] Include at least one **worked example** task card in shared artifacts.

## P2 — Environment control (manifest + reset)
- [ ] Create an **environment manifest** (OS image, app versions, locale/timezone, accounts policy).
- [ ] Specify reset procedure (snapshot id + reset script hash).
- [ ] Decide your world:
  - closed-world (stable UI, allowlist)
  - open-world (real web/apps) *after* harness validation
- [ ] Record what cannot be pinned (e.g., closed-model drift) and how you will log it (model name + date + prompt hash).

## P3 — Instrumentation (audit-supporting evidence chain)
- [ ] Use an event schema with explicit linking fields:
  - `event_id`, `parent_event_id`, `span_id`, `step_id`
  - `evidence_id` to connect perception → decision → action
- [ ] Distinguish **observation traces** from **model-generated perception claims**:
  - log screenshots/UI trees as canonical evidence (`perception` events with `evidence_id`)
  - if you log the model’s recognition text or element hypotheses, record them separately (e.g., `perception_claim` linked by `evidence_id`)
- [ ] Ensure each UI action can be traced to:
  - what was perceived (snapshot reference)
  - what decision authorized it (decision/plan step id)
- [ ] Define **traceability tiers** (T1–T4) and compute tier coverage.
- [ ] Redaction policy: what is logged as raw vs hashed/masked.
- [ ] If humans participate: consent + IRB/ethics approvals, and inform about logging.

## P4 — Computable metrics
Minimum recommended:
- [ ] Success / partial credit (from success checks)
- [ ] Interaction cost (time, UI actions, retries)
- [ ] Intervention rate (count + timing)
- [ ] Traceability tier coverage (T1–T4) + evidence-chain completion rate
- [ ] Diagnosability rate for failures (can a third party classify root cause from logs?)
Optional:
- [ ] Recovery quality (time-to-recover after failure)
- [ ] False alarm rate for monitors / warnings

## P5 — Analysis plan
- [ ] Design for learning effects (training phase + counterbalancing if humans).
- [ ] Predefine exclusions and failure handling.
- [ ] Error injection plan:
  - injection schedule (fixed vs randomized)
  - detection definition (agent self-report vs monitor vs user)
  - stop rules for high-severity conditions
- [ ] Reporting plan:
  - publish environment manifest + task cards + schema + scripts (as allowed by privacy)

---

## Deliverables for a paper
- Protocol template (P0–P5) + pitfalls table
- Formalized auditability definition + traceability tiers
- One complete worked example (task card + manifest + logs)
- A baseline comparison (even if scripted) showing improved diagnosability/measurement
