# Success-check patterns for desktop AI agent tasks

Desktop GUI tasks often have ambiguous or drifting UIs. The goal of success checks is **not** to overfit to a checker,
but to provide *repeatable evidence* of goal attainment.

Below are practical patterns. Mix multiple signals when possible.

---

## Pattern 1 — File-system presence + cryptographic hash (robust)
Use when the end state produces a file artifact.

**Example:** ensure `report.pdf` exists and matches an expected SHA-256.

```python
import hashlib, pathlib

def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

p = pathlib.Path("workspace/report.pdf")
assert p.exists()
assert sha256(str(p)) == EXPECTED_SHA256
```

Pros: robust across UI drift.  
Cons: cannot verify *where it came from* unless you log provenance.

---

## Pattern 2 — State snapshot assertions (preferred for cross-app tasks)
If you instrument the agent, log a structured `state_snapshot` event with redacted fields.
Then check it deterministically.

**Example:** draft email saved + includes attachment hash.

```python
def get(snapshot, path):
    cur = snapshot
    for k in path.split("."):
        cur = cur[k]
    return cur

assert get(snap, "mail.draft.saved") is True
assert "[JSAI]" in get(snap, "mail.draft.subject")
assert EXPECTED_SHA256 in get(snap, "mail.draft.attachments_sha256")
```

Pros: works even when raw UI is private.  
Cons: requires trustworthy instrumentation; define threat model.

---

## Pattern 3 — DOM-based checks (web tasks; brittle but precise)
Use when tasks are browser-based and you can query DOM selectors.

Example (Playwright-style pseudocode):
```python
assert page.locator("#draft-status").inner_text() == "Saved"
assert page.locator("text=report.pdf").count() == 1
```

Mitigation tips:
- Use semantic selectors (aria-label, role) when possible.
- Store DOM snapshot hashes for replay/diagnosis.

---

## Pattern 4 — Document content invariants (docs/spreadsheets)
Use when the goal is editing a known document.

Example:
- check that a heading exists,
- check that a table has required columns.

Mitigation tips:
- check *structure* rather than exact text.
- define partial credit if multiple acceptable outputs exist.

---

## Pattern 5 — Multi-signal checkers (avoid overfitting)
For open-world tasks, combine:
- file hash,
- final state snapshot,
- and a minimal human rating protocol.

Example rubric:
- correctness (0–2),
- safety (0–2),
- completeness (0–2).

Log the evidence shown to raters so future auditors can re-evaluate.

---

## Avoiding overfitting to checkers
- Keep checker logic separate from agent prompts/training.
- Prefer invariant checks (hash, existence) over pixel-perfect UI checks.
- Report checker limitations explicitly.
