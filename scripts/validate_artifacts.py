#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Smoke test for the protocol artifact bundle.

Validates that:
- JSON artifacts are parseable,
- required top-level keys exist,
- example files roughly match the intended structure.

This script intentionally does NOT require any run logs.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List


HERE = Path(__file__).resolve().parent
ARTIFACTS = HERE.parent


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        raise RuntimeError(f"Failed to parse JSON: {path} ({e})") from e


def require_keys(obj: Dict[str, Any], keys: List[str], label: str) -> None:
    missing = [k for k in keys if k not in obj]
    if missing:
        raise RuntimeError(f"{label}: missing keys: {missing}")


def main() -> int:
    task_tpl = ARTIFACTS / "task_suite_template.json"
    env_tpl = ARTIFACTS / "environment_manifest_template.json"
    log_schema = ARTIFACTS / "log_schema.json"
    err_catalog = ARTIFACTS / "error_injection_catalog.json"

    ex_task = ARTIFACTS / "examples" / "task_card_T_EMAIL_DRAFT_ATTACH.json"
    ex_env = ARTIFACTS / "examples" / "environment_manifest_example.json"
    ex_success_py = ARTIFACTS / "examples" / "success_check_snapshot.py"

    # Existence + JSON parse checks
    for p in [task_tpl, env_tpl, log_schema, err_catalog, ex_task, ex_env]:
        if not p.exists():
            raise RuntimeError(f"Missing file: {p}")
        _ = load_json(p)

    if not ex_success_py.exists():
        raise RuntimeError(f"Missing file: {ex_success_py}")

    # Minimal semantic checks (intentionally lightweight)
    task = load_json(task_tpl)
    require_keys(task, ["version", "suite_id", "tasks"], str(task_tpl))
    if not isinstance(task.get("tasks"), list) or len(task["tasks"]) == 0:
        raise RuntimeError(f"{task_tpl}: tasks must be a non-empty list")

    env = load_json(env_tpl)
    require_keys(
        env,
        ["version", "env_id", "os", "apps", "network_policy", "reset", "agent_runtime"],
        str(env_tpl),
    )

    schema = load_json(log_schema)
    require_keys(
        schema,
        ["version", "required_fields", "recommended_linking_fields", "event_types", "type_specific_fields"],
        str(log_schema),
    )

    # Evidence-chain linking fields should be present in the schema spec
    required_fields = schema.get("required_fields", [])
    recommended = schema.get("recommended_linking_fields", [])
    if "event_id" not in required_fields:
        raise RuntimeError(f"{log_schema}: required_fields must include 'event_id'")
    for k in ["step_id", "evidence_id", "decision_id"]:
        if k not in recommended:
            raise RuntimeError(f"{log_schema}: recommended_linking_fields should include '{k}'")

    catalog = load_json(err_catalog)
    if not isinstance(catalog, list) or len(catalog) == 0:
        raise RuntimeError(f"{err_catalog}: must be a non-empty list")
    for i, item in enumerate(catalog[:5]):  # spot-check first few entries
        if not isinstance(item, dict):
            raise RuntimeError(f"{err_catalog}: entry {i} is not an object")
        require_keys(
            item,
            ["error_id", "class", "severity", "description", "injection_protocol", "detection_definition", "stop_rule"],
            f"{err_catalog}[{i}]",
        )

    cm = ARTIFACTS / "scripts" / "compute_metrics.py"
    if not cm.exists():
        raise RuntimeError(f"Missing script: {cm}")

    print("OK: artifacts smoke test passed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)
