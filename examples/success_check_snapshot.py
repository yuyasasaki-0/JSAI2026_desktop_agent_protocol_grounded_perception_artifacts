#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Example success check for desktop-agent run logs.

Usage:
  python3 success_check_snapshot.py path/to/RUN.jsonl
"""

import json
import sys
from typing import Any, Dict, Optional


def get_path(obj: Dict[str, Any], path: str) -> Any:
    cur: Any = obj
    for k in path.split("."):
        cur = cur[k]
    return cur


def find_snapshot(path: str) -> Optional[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            if e.get("type") == "state_snapshot":
                return e.get("snapshot")
    return None


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 success_check_snapshot.py RUN.jsonl")
    run_path = sys.argv[1]
    snap = find_snapshot(run_path)
    if snap is None:
        print("FAIL: no state_snapshot found")
        raise SystemExit(1)

    ok = True
    ok &= (get_path(snap, "mail.draft.saved") is True)
    ok &= ("[JSAI]" in get_path(snap, "mail.draft.subject"))
    ok &= ("sha256_report_pdf" in get_path(snap, "mail.draft.attachments_sha256"))

    print("PASS" if ok else "FAIL")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
