<div align="center">

# AI Eval & Guardrails Starter

**Deterministic LLM truthfulness checks, PDPA-aware Thai PII redaction, and a merge-blocking CI gate — in zero-dependency Python.**

[![Eval gate](https://github.com/holyboom/ai-eval-guardrails-starter/actions/workflows/eval-gate.yml/badge.svg)](https://github.com/holyboom/ai-eval-guardrails-starter/actions/workflows/eval-gate.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-2ea44f)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

</div>

---

## Overview

`ai-eval-guardrails-starter` is a lightweight, offline-first reference implementation showing how to enforce **deterministic output safety** before an LLM response reaches users or merges into `main`.

```mermaid
flowchart LR
    A["Candidate LLM Answer"] --> B["TruthfulnessGuard"]
    E["Approved Evidence + Banned Claims"] --> B
    B -->|"allow"| C["ThaiPDPARedactor"]
    B -->|"banned_claim / unsupported_claim / empty_answer"| F["Fallback / Human Review"]
    C --> D["Safe, Redacted Output"]
    G["golden_cases.json (8 fixtures)"] --> H["eval_gate.py"]
    H -->|"exit 0: pass"| I["Merge Allowed"]
    H -->|"exit 1: fail / exit 2: invalid"| J["CI Blocks Merge"]
```

---

## Quick Start

Requires **Python 3.9+** and no third-party packages.

```bash
git clone https://github.com/holyboom/ai-eval-guardrails-starter.git
cd ai-eval-guardrails-starter
python3 eval_gate.py
```

**Expected output:**

```json
{"status": "pass", "total": 8, "passed": 8, "failed": 0, "failures": []}
```

### Exit Codes

| Code | Meaning | Details |
| :---: | --- | --- |
| `0` | **Pass** | All golden cases match expected guard decisions, redactions, and idempotence checks. |
| `1` | **Regression** | One or more cases failed; JSON output lists `case` IDs and failed `checks` (without leaking fixture text). |
| `2` | **Invalid Dataset** | `golden_cases.json` is missing, unreadable, or fails schema validation. |

---

## Core Components

### 1. `TruthfulnessGuard` — Deterministic Evidence Gate

Validates that every non-empty line in a candidate answer matches an approved statement after Unicode `NFC` and whitespace normalization. Banned claims are checked case-insensitively across the full answer and take precedence over evidence.

```python
from guardrails import Decision, TruthfulnessGuard

guard = TruthfulnessGuard(banned_claims=["guaranteed return"])
decision = guard.evaluate(
    answer="Policy coverage begins after 30 days.",
    evidence=["Policy coverage begins after 30 days."],
)
assert decision == Decision.ALLOW
```

| `Decision` | Trigger Condition |
| --- | --- |
| `allow` | Non-empty answer, no banned phrases, and every non-empty line matches approved evidence. |
| `banned_claim` | Any configured banned phrase appears in the normalized answer (case-insensitive). |
| `unsupported_claim` | One or more non-empty lines do not match any approved evidence statement. |
| `empty_answer` | The answer is empty or contains only whitespace. |

### 2. `ThaiPDPARedactor` — PDPA-Aware PII Masking

Masks common Thai personal identifiers while preserving surrounding text, formatting, and account labels. Recognizes **Thai digits (`๐–๙`)**, **ASCII digits (`0–9`)**, and common Unicode dash/hyphen variants (`‐ ‑ ‒ – — −`).

```python
from guardrails import ThaiPDPARedactor

redactor = ThaiPDPARedactor()
redactor.redact("ติดต่อ 081-234-5678 หรือเลขที่บัญชี 123-4-56789-0")
# -> 'ติดต่อ [THAI_PHONE_REDACTED] หรือเลขที่บัญชี [BANK_ACCOUNT_REDACTED]'
```

| Identifier Type | Supported Shapes | Replacement Marker |
| --- | --- | --- |
| **Thai Phone** | Domestic (`06x`, `08x`, `09x`, `02`, `03x/04x/05x/07x`) & `+66` | `[THAI_PHONE_REDACTED]` |
| **National ID** | 13-digit compact or `1-4-5-2-1` grouped | `[THAI_ID_REDACTED]` |
| **Bank Account** | `3-1-5-1` grouped, or 10-/12-digit with Thai/English account label | `[BANK_ACCOUNT_REDACTED]` |

> **Idempotence Guarantee:** `eval_gate.py` verifies on every golden case that `redactor.redact(redactor.redact(text)) == redactor.redact(text)`.

---

## Merge-Blocking CI Gate

The included GitHub Actions workflow ([`.github/workflows/eval-gate.yml`](.github/workflows/eval-gate.yml)) runs `python3 eval_gate.py` on every `push` and `pull_request` using Python `3.13` with read-only permissions.

To enforce it as a merge blocker:
1. Go to **Settings → Branches → Branch protection rules** on GitHub.
2. Enable **Require status checks to pass before merging**.
3. Select **`Golden dataset`** as a required check.

---

## Integration Boundaries

- **Evidence-bound by design:** Supply `evidence` from a reviewed source outside model output, one approved statement per line. Exact-line matching intentionally rejects paraphrases to guarantee strict faithfulness.
- **Fallback handling:** Route any non-`allow` decision (`banned_claim`, `unsupported_claim`, `empty_answer`) to a safe fallback response or human review.
- **PDPA scope:** `ThaiPDPARedactor` is a pattern-based data-minimization control scoped to the patterns in `guardrails.py`. Numeric shapes can overlap with benign reference numbers, and full PDPA compliance requires a separate deployment assessment.

---

## Repository Structure

```text
.
├── .github/workflows/eval-gate.yml   # GitHub Actions CI ("Golden dataset" check)
├── eval_gate.py                      # Offline golden-dataset runner & schema validator
├── golden_cases.json                 # 8 synthetic English & Thai evaluation fixtures
├── guardrails.py                     # TruthfulnessGuard & ThaiPDPARedactor
├── LICENSE                           # MIT License
└── README.md
```

---

## Author & License

**Theerawee Rangram (Boom / ธีรวีร์ รางแรม)** — AI Engineer & AI Solutions Architect in Bangkok, Thailand.

[Canonical Website](https://holyboom.github.io/) · [English Profile](https://holyboom.github.io/profile/) · [โปรไฟล์ภาษาไทย](https://holyboom.github.io/th/profile/) · [Plain-Text Profile (`llms.txt`)](https://holyboom.github.io/llms.txt) · [LinkedIn](https://www.linkedin.com/in/boom-theerawee)

Released under the [MIT License](LICENSE).
