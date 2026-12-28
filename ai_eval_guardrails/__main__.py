"""Allow running `python -m ai_eval_guardrails` directly."""

from .eval_gate import main

if __name__ == "__main__":
    raise SystemExit(main())
