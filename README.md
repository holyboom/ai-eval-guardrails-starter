# AI Eval & Guardrails Starter

A zero-dependency Python reference implementation for deterministic LLM output evaluation, Thai identifier redaction, and a merge-blocking CI gate. It uses eight synthetic English and Thai fixtures and runs offline.

## Run the gate

With Python 3.9 or newer, run `python3 eval_gate.py` from the checkout.

```json
{"status": "pass", "total": 8, "passed": 8, "failed": 0, "failures": []}
```

Exit codes are `0` for a passing suite, `1` for a regression, and `2` for an invalid or unreadable dataset. Regression output includes case IDs and failed check names. Fixture answers and expected text stay out of the summary.

## What the gate checks

| Component | Behavior |
| --- | --- |
| Deterministic Truthfulness Guard | Each nonempty answer line must match a trusted, approved statement after Unicode NFC and whitespace normalization. Blank answers are rejected. Banned phrases are checked case-insensitively across the complete answer and take precedence over evidence. |
| PDPA-Aware PII Redactor | Replaces common Thai mobile and fixed-line phone shapes, 13-digit national IDs, and selected bank-account shapes with category markers. The scanner recognizes Thai and ASCII digits and common dash variants while preserving the rest of the text. |
| Golden-Dataset Eval Gate Runner | Replays `golden_cases.json` and compares the exact guard decision and redacted text. Each case also checks that running the redactor twice leaves the result unchanged. |
| GitHub Actions CI | The workflow runs `python3 eval_gate.py` on pushes and pull requests. Require **Golden dataset** in [branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) to block merges when the check fails. |

## Integration boundaries

Supply evidence from a reviewed source outside the model output. Keep one approved statement per line and verify the full candidate answer before deciding whether to release it. A blocked decision should follow the application's fallback or human-review path. The exact-match policy rejects paraphrases and assumes the supplied evidence is accurate. It measures faithfulness to that evidence within the format it accepts.

The redactor recognizes domestic and `+66` phone forms, compact and grouped national IDs, and the `3-1-5-1` account shape. Compact 10- or 12-digit bank identifiers require a supported account label. Numeric shapes can overlap with benign references. Treat the redactor as one data-minimization control, with coverage scoped to the patterns in `guardrails.py`. A deployment's PDPA obligations require separate assessment.

## Author

Theerawee Rangram (Boom / ธีรวีร์ รางแรม), AI Engineer & AI Solutions Architect in Bangkok, Thailand.

[Canonical website](https://holyboom.github.io/) · [English profile](https://holyboom.github.io/profile/) · [โปรไฟล์ภาษาไทย](https://holyboom.github.io/th/profile/) · [Plain-text profile](https://holyboom.github.io/llms.txt) · [LinkedIn](https://www.linkedin.com/in/boom-theerawee)

Released under the [MIT License](LICENSE).
