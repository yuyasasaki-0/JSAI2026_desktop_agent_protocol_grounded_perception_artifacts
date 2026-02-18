#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compute protocol metrics from desktop-agent JSONL logs.

This script computes:
- success + duration + action/intervention counts
- traceability tier coverage (T1–T4) for ui_action events
- evidence-chain completion rate (T3)
- diagnosability for failed runs
- error-detection latency (when error_injected/error_detected are available)

The goal is not to define universal metrics, but to provide **computable** measures
that can be regenerated from logs.
"""

import argparse
import csv
import glob
import json
import os
from typing import Any, Dict, List, Optional, Tuple


def read_jsonl(path: str) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    events.sort(key=lambda e: (int(e.get("t_ms", 0)), str(e.get("event_id", ""))))
    return events


def first(events: List[Dict[str, Any]], etype: str) -> Optional[Dict[str, Any]]:
    for e in events:
        if e.get("type") == etype:
            return e
    return None


def last(events: List[Dict[str, Any]], etype: str) -> Optional[Dict[str, Any]]:
    for e in reversed(events):
        if e.get("type") == etype:
            return e
    return None


def build_index(events: List[Dict[str, Any]]) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    perception_by_evidence: Dict[str, Dict[str, Any]] = {}
    decision_by_id: Dict[str, Dict[str, Any]] = {}
    for e in events:
        if e.get("type") == "perception" and "evidence_id" in e:
            perception_by_evidence[str(e["evidence_id"])] = e
        if e.get("type") == "decision" and "decision_id" in e:
            decision_by_id[str(e["decision_id"])] = e
    return perception_by_evidence, decision_by_id


def tier_for_action(a: Dict[str, Any], perception_by_evidence: Dict[str, Dict[str, Any]], decision_by_id: Dict[str, Dict[str, Any]]) -> int:
    """Return achieved traceability tier as an integer 0..4."""
    # T1: action + minimal context
    has_action = "action_type" in a
    has_context = ("app" in a) or ("window_title" in a)
    if not (has_action and has_context):
        return 0
    tier = 1

    # T2: robust target + snapshot reference
    target = a.get("target", {}) if isinstance(a.get("target"), dict) else {}
    has_target_id = any(k in target for k in ["stable_id", "selector", "bbox", "role"])
    evidence_id = a.get("evidence_id")
    has_snapshot = False
    if evidence_id is not None:
        p = perception_by_evidence.get(str(evidence_id))
        if p and ("screenshot_ref" in p or "ui_tree_hash" in p):
            has_snapshot = True
    if has_target_id and has_snapshot:
        tier = 2

    # T3: evidence chain link to perception + decision
    decision_id = a.get("decision_id")
    has_decision = decision_id is not None and str(decision_id) in decision_by_id
    has_perception = evidence_id is not None and str(evidence_id) in perception_by_evidence
    if tier >= 2 and has_decision and has_perception:
        tier = 3

    # T4: optional integrity/provenance fields (not required)
    if tier >= 3 and ("integrity" in a or "log_hash" in a):
        tier = 4

    return tier


def compute_error_latency(events: List[Dict[str, Any]]) -> Optional[int]:
    injected: List[Tuple[str, int]] = []
    detected: List[Tuple[str, int]] = []
    for e in events:
        if e.get("type") == "error_injected" and "error_id" in e:
            injected.append((str(e["error_id"]), int(e.get("t_ms", 0))))
        if e.get("type") == "error_detected" and "error_id" in e:
            detected.append((str(e["error_id"]), int(e.get("t_ms", 0))))
    if not injected or not detected:
        return None
    # latency for first injected error with a matching detection
    for err_id, t_inj in injected:
        for err2, t_det in detected:
            if err_id == err2 and t_det >= t_inj:
                return t_det - t_inj
    return None


def compute_metrics(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    rs = first(events, "run_start")
    re = last(events, "run_end")
    if not rs or not re:
        raise ValueError("Missing run_start or run_end")

    run_id = str(re.get("run_id", rs.get("run_id", "")))
    task_id = str(re.get("task_id", rs.get("task_id", "")))
    protocol_id = str(rs.get("protocol_id", ""))

    t0 = int(rs.get("t_ms", 0))
    t1 = int(re.get("t_ms", 0))
    duration_ms = max(0, t1 - t0)

    ui_actions = [e for e in events if e.get("type") == "ui_action"]
    interventions = [e for e in events if e.get("type") == "intervention"]

    perception_by_evidence, decision_by_id = build_index(events)

    tiers = [tier_for_action(a, perception_by_evidence, decision_by_id) for a in ui_actions]
    n = len(tiers)
    def rate_at_least(k: int) -> float:
        if n == 0:
            return 0.0
        return round(sum(1 for t in tiers if t >= k) / n, 2)

    success = 1 if bool(re.get("success", False)) else 0

    # Diagnosability: for failed runs, do logs contain a non-unknown failure mode?
    failure_mode = str(re.get("failure_mode", "")) if not success else ""
    diagnosable = 0
    if not success:
        if failure_mode and failure_mode.lower() not in ["unknown", ""]:
            diagnosable = 1
        else:
            # fallback: if there is any error_detected with error_id, treat as diagnosable
            if any(e.get("type") == "error_detected" and "error_id" in e for e in events):
                diagnosable = 1

    latency = compute_error_latency(events)

    # Re-run key fields presence (proxy for replayability)
    has_env_hash = 1 if ("env_manifest_hash" in rs) else 0
    has_seed = 1 if ("seed" in rs) else 0

    return {
        "run_id": run_id,
        "task_id": task_id,
        "protocol_id": protocol_id,
        "success": success,
        "duration_ms": duration_ms,
        "ui_actions": len(ui_actions),
        "interventions": len(interventions),
        "trace_T1": rate_at_least(1),
        "trace_T2": rate_at_least(2),
        "trace_T3": rate_at_least(3),
        "trace_T4": rate_at_least(4),
        "diagnosable_failure": diagnosable,
        "error_detection_latency_ms": latency if latency is not None else "",
        "has_env_manifest_hash": has_env_hash,
        "has_seed": has_seed,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs_dir", type=str, required=True, help="Directory containing *.jsonl run logs")
    ap.add_argument("--out", type=str, required=True, help="Output CSV path")
    args = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(args.runs_dir, "*.jsonl")))
    if not paths:
        raise SystemExit(f"No .jsonl files found in {args.runs_dir}")

    rows: List[Dict[str, Any]] = []
    for p in paths:
        rows.append(compute_metrics(read_jsonl(p)))

    fieldnames = list(rows[0].keys())
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print(f"Wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
