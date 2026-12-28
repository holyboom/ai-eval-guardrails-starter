"""Run the checked-in golden dataset (or --dataset path) and emit one JSON result."""

from __future__ import annotations

from pathlib import Path
import sys

from ai_eval_guardrails.eval_gate import (
    DATASET_PATH as _PKG_DATASET_PATH,
    GoldenCase,
    evaluate_dataset,
    load_dataset,
    main as _cli_main,
)

DATASET_PATH = Path(__file__).with_name("golden_cases.json")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--dataset" not in args and not any(a.startswith("--dataset=") for a in args):
        default_path = DATASET_PATH if DATASET_PATH.is_file() else _PKG_DATASET_PATH
        args = ["--dataset", str(default_path), *args]
    return _cli_main(args)


if __name__ == "__main__":
    raise SystemExit(main())
