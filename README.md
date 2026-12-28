<div align="center">

# AI Eval & Guardrails Starter

**Deterministic LLM truthfulness checks, PDPA-aware Thai PII redaction (`0–9` & `๐–๙`), and a merge-blocking GitHub Action & PyPI CLI gate — in zero-dependency Python.**

[![Eval gate](https://github.com/holyboom/ai-eval-guardrails-starter/actions/workflows/eval-gate.yml/badge.svg)](https://github.com/holyboom/ai-eval-guardrails-starter/actions/workflows/eval-gate.yml)
[![PyPI](https://img.shields.io/pypi/v/ai-eval-guardrails-starter?color=3776AB&logo=pypi&logoColor=white)](https://pypi.org/project/ai-eval-guardrails-starter/)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-2ea44f)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

</div>

---

## Overview

`ai-eval-guardrails-starter` is a lightweight, offline-first reference package and GitHub Marketplace Action showing how to enforce **deterministic output safety** before an LLM response reaches users or merges into `main`.

- **Architecture Specification for This Package (EN):** [https://holyboom.github.io/work/ai-eval-guardrails/](https://holyboom.github.io/work/ai-eval-guardrails/) · **[สถาปัตยกรรมภาษาไทย (TH)](https://holyboom.github.io/th/work/ai-eval-guardrails/)**
- **Pillar 01 — Bounded Multi-Agent Autonomy (`E0–E3`):** [https://holyboom.github.io/work/verified-autonomous-agents/](https://holyboom.github.io/work/verified-autonomous-agents/) · **[ฉบับภาษาไทย (TH)](https://holyboom.github.io/th/work/verified-autonomous-agents/)**
- **Pillar 02 — PostgreSQL `FORCE RLS` & FastAPI Capability Scopes:** [https://holyboom.github.io/work/enterprise-ai-rls-architecture/](https://holyboom.github.io/work/enterprise-ai-rls-architecture/) · **[ฉบับภาษาไทย (TH)](https://holyboom.github.io/th/work/enterprise-ai-rls-architecture/)**
- **Holyboom AI Forecast Scorecard #01 — Waymo CPUC Q3 2026 & 2027 Brier Forecasts:** [https://holyboom.github.io/work/waymo-forecast/](https://holyboom.github.io/work/waymo-forecast/) · **[ฉบับภาษาไทย (TH)](https://holyboom.github.io/th/work/waymo-forecast/)**
- **All 16 Enterprise AI Specifications & Case Studies Hub:** [English Directory (`/work/`)](https://holyboom.github.io/work/) · **[สารบัญภาษาไทย (`/th/work/`)](https://holyboom.github.io/th/work/)**

```mermaid
flowchart LR
  A["Candidate LLM Answer"] --> B["TruthfulnessGuard"]
  E["Approved Evidence + Banned Claims"] --> B
  B -->|"allow"| C["ThaiPDPARedactor"]
  B -->|"banned_claim / unsupported_claim / empty_answer"| F["Policy Fallback / Exception Hard Gate"]
  C --> D["Safe, Redacted Output"]
  G["golden_cases.json (8 fixtures)"] --> H["ai-eval-gate / GitHub Action"]
  H -->|"exit 0: pass"| I["Merge Allowed"]
  H -->|"exit 1: fail / exit 2: invalid"| J["CI Blocks Merge"]
```

---

## Quick Start

Requires **Python 3.9+** and **zero** third-party runtime dependencies.

### Option A — Install from PyPI

```bash
pip install ai-eval-guardrails-starter

# Run the bundled 8-case EN/TH verification gate
ai-eval-gate

# Evaluate your own project's golden fixture file
ai-eval-gate --dataset path/to/golden_cases.json
```

### Option B — Use directly in GitHub Actions (Marketplace Composite Action)

```yaml
name: LLM Eval & Thai PDPA Gate
on: [push, pull_request]

permissions:
  contents: read

jobs:
  guardrails:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run Deterministic LLM Truthfulness & Thai PDPA Gate
        uses: holyboom/ai-eval-guardrails-starter@v0.2.0
        with:
          dataset-path: golden_cases.json # omit to run bundled 8-case self-test
          python-version: "3.13"
```

### Option C — Run from a clean repository clone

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

## Core Python API (`ai_eval_guardrails`)

### 1. `TruthfulnessGuard` — Deterministic Evidence Gate

Validates that every non-empty line in a candidate answer matches an approved statement after Unicode `NFC` and whitespace normalization. Banned claims are checked case-insensitively across the full answer and take precedence over evidence.

```python
from ai_eval_guardrails import Decision, TruthfulnessGuard

guard = TruthfulnessGuard(banned_claims=["guaranteed return", "รับประกันผลตอบแทน"])
decision = guard.evaluate(
    answer="Policy coverage begins after 30 days.",
    evidence=["Policy coverage begins after 30 days."],
)
assert decision == Decision.ALLOW
```

### 2. `ThaiPDPARedactor` — PDPA-Aware PII Masking

Masks common Thai personal identifiers while preserving surrounding text, formatting, and account labels. Recognizes **Thai digits (`๐–๙`)**, **ASCII digits (`0–9`)**, and common Unicode dash/hyphen variants (`‐ ‑ ‒ – — −`).

```python
from ai_eval_guardrails import ThaiPDPARedactor

redactor = ThaiPDPARedactor()
redactor.redact("ติดต่อ ๐๘๑-๒๓๔-๕๖๗๘ หรือเลขที่บัญชี 123-4-56789-0")
# -> 'ติดต่อ [THAI_PHONE_REDACTED] หรือเลขที่บัญชี [BANK_ACCOUNT_REDACTED]'
```

---

## Author & License

**Theerawee Rangram (Boom / ธีรวีร์ รางแรม)** — AI Solutions Architect & AI Experience Engineer in Bangkok, Thailand.

[Canonical Website](https://holyboom.github.io/) · [Engineering Specs Hub (`/work/`)](https://holyboom.github.io/work/) · [Specification (`ai-eval-guardrails`)](https://holyboom.github.io/work/ai-eval-guardrails/) · [PostgreSQL `FORCE RLS`](https://holyboom.github.io/work/enterprise-ai-rls-architecture/) · [Bounded Autonomy (`E0–E3`)](https://holyboom.github.io/work/verified-autonomous-agents/) · [Waymo Scorecard #01](https://holyboom.github.io/work/waymo-forecast/) · [English Profile](https://holyboom.github.io/profile/) · [โปรไฟล์ภาษาไทย](https://holyboom.github.io/th/profile/) · [`llms.txt`](https://holyboom.github.io/llms.txt) · [`llms-full.txt`](https://holyboom.github.io/llms-full.txt) · [LinkedIn](https://www.linkedin.com/in/boom-theerawee) · [DEV Community](https://dev.to/holyboom_81)

Released under the [MIT License](LICENSE).

## Author & Enterprise AI Architecture Context

Created by **Theerawee Rangram (Boom · ธีรวีร์ รางแรม)** — AI Solutions Architect, AI Experience Engineer, and AI Engineer in Bangkok, Thailand ([Profile](https://holyboom.github.io/profile/) · [Engineering Specs Hub](https://holyboom.github.io/work/)).

> *"I make complex AI systems feel simple to use and easier for enterprises to trust."*
