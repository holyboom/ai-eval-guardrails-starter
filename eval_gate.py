"""Run the checked-in golden dataset and emit one JSON result."""

import json
from pathlib import Path
import re
from typing import TypedDict, cast

from guardrails import Decision, ThaiPDPARedactor, TruthfulnessGuard


DATASET_PATH = Path(__file__).with_name("golden_cases.json")
_CASE_ID = re.compile(r"[a-z][a-z-]{0,63}")


class GoldenCase(TypedDict):
    id: str
    evidence: list[str]
    answer: str
    expected_decision: str
    expected_redacted: str


def _is_statement_list(value: object) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, str) and item.strip() for item in value
    )


def load_dataset(path: Path) -> tuple[list[str], list[GoldenCase]]:
    """Reject malformed or empty suites before running any checks."""
    dataset = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(dataset, dict) or set(dataset) != {"banned_claims", "cases"}:
        raise ValueError("Expected a dataset with banned_claims and cases.")
    banned_claims = dataset["banned_claims"]
    cases = dataset["cases"]
    if not _is_statement_list(banned_claims) or not banned_claims:
        raise ValueError("Expected a nonempty banned_claims list.")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Expected a nonempty cases list.")

    seen_ids: set[str] = set()
    expected_fields = set(GoldenCase.__annotations__)
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict) or set(case) != expected_fields:
            raise ValueError(f"Case {index} has invalid fields.")
        if not _is_statement_list(case["evidence"]) or any(
            not isinstance(case[field], str) for field in expected_fields - {"evidence"}
        ):
            raise ValueError(f"Case {index} has invalid field types.")
        case_id = case["id"]
        if not _CASE_ID.fullmatch(case_id) or case_id in seen_ids:
            raise ValueError(f"Case {index} has an invalid or duplicate ID.")
        seen_ids.add(case_id)
        try:
            Decision(case["expected_decision"])
        except ValueError:
            raise ValueError(f"Case {index} has an invalid expected decision.") from None

    return banned_claims, cast(list[GoldenCase], cases)


def main() -> int:
    try:
        banned_claims, cases = load_dataset(DATASET_PATH)
    except (OSError, ValueError):
        print(json.dumps({"status": "fail", "error": "invalid or unreadable golden_cases.json"}))
        return 2

    guard = TruthfulnessGuard(banned_claims)
    redactor = ThaiPDPARedactor()
    failures = []
    for case in cases:
        decision = guard.evaluate(case["answer"], case["evidence"])
        redacted = redactor.redact(case["answer"])
        checks = {
            "guard_decision": decision.value == case["expected_decision"],
            "redaction": redacted == case["expected_redacted"],
            "redaction_idempotence": redactor.redact(redacted) == redacted,
        }
        failed_checks = [name for name, passed in checks.items() if not passed]
        if failed_checks:
            failures.append({"case": case["id"], "checks": failed_checks})

    print(json.dumps({
        "status": "fail" if failures else "pass",
        "total": len(cases),
        "passed": len(cases) - len(failures),
        "failed": len(failures),
        "failures": failures,
    }))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
