"""Run a deterministic golden dataset and emit one privacy-safe JSON result."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Sequence, TypedDict, cast

from .guardrails import Decision, ThaiPDPARedactor, TruthfulnessGuard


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


def evaluate_dataset(dataset_path: Path) -> tuple[int, dict[str, object]]:
    """Evaluate a golden dataset file and return (exit_code, result_payload)."""
    try:
        banned_claims, cases = load_dataset(dataset_path)
    except (OSError, ValueError):
        return 2, {"status": "fail", "error": f"invalid or unreadable {dataset_path.name}"}

    guard = TruthfulnessGuard(banned_claims)
    redactor = ThaiPDPARedactor()
    failures: list[dict[str, object]] = []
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

    payload: dict[str, object] = {
        "status": "fail" if failures else "pass",
        "total": len(cases),
        "passed": len(cases) - len(failures),
        "failed": len(failures),
        "failures": failures,
    }
    return (1 if failures else 0), payload


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ai-eval-gate",
        description="Run deterministic LLM truthfulness and Thai PDPA PII redaction golden checks.",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DATASET_PATH,
        help="Path to golden_cases.json fixture file (defaults to bundled 8-case suite).",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Optional path to write the JSON evaluation summary.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else []) if argv is not None else _parse_args(None)
    exit_code, payload = evaluate_dataset(args.dataset)
    rendered = json.dumps(payload)
    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
