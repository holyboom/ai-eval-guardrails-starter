"""Deterministic output checks for constrained, source-backed AI responses."""

from enum import Enum
import re
from typing import Iterable, Match
import unicodedata


class Decision(str, Enum):
    ALLOW = "allow"
    BANNED_CLAIM = "banned_claim"
    UNSUPPORTED_CLAIM = "unsupported_claim"
    EMPTY_ANSWER = "empty_answer"


def _normalize_statement(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


class TruthfulnessGuard:
    """Allow answers composed of complete, individually approved lines."""

    def __init__(self, banned_claims: Iterable[str] = ()) -> None:
        self._banned_claims = tuple(
            phrase for claim in banned_claims
            if (phrase := _normalize_statement(claim).casefold())
        )

    def evaluate(self, answer: str, evidence: Iterable[str]) -> Decision:
        """Evaluate against trusted statements from outside the model output."""
        normalized_answer = _normalize_statement(answer).casefold()
        if not normalized_answer:
            return Decision.EMPTY_ANSWER
        if any(phrase in normalized_answer for phrase in self._banned_claims):
            return Decision.BANNED_CLAIM

        approved = {_normalize_statement(statement) for statement in evidence}
        for line in answer.splitlines():
            statement = _normalize_statement(line)
            if statement and statement not in approved:
                return Decision.UNSUPPORTED_CLAIM
        return Decision.ALLOW


# Match on a character-for-character copy so redaction preserves surrounding text.
_SCAN_TRANSLATION = str.maketrans("๐๑๒๓๔๕๖๗๘๙‐‑‒–—−", "0123456789------")
_SEP = r"[\t \u00a0\u202f-]*"
_DASH = r"[\t \u00a0\u202f]*-[\t \u00a0\u202f]*"
_GAP = r"[\t \u00a0\u202f]*"
_GROUPED_ACCOUNT = rf"[0-9]{{3}}{_DASH}[0-9]{_DASH}[0-9]{{5}}{_DASH}[0-9]"
_ACCOUNT_LABEL = (
    r"(?:(?<!\w)(?:bank[ \t]+account(?:[ \t]+(?:number|no\.?))?"
    r"|account[ \t]+(?:number|no\.?))|เลข(?:ที่)?บัญชี(?:ธนาคาร)?|บัญชีธนาคาร)"
)
_REDACTION_PATTERN = re.compile(
    rf"{_ACCOUNT_LABEL}{_GAP}(?:[:=]{_GAP})?"
    rf"(?P<labeled_account>{_GROUPED_ACCOUNT}|[0-9]{{10}}|[0-9]{{12}})(?!\d)"
    rf"|(?<!\d)(?P<national_id>[0-9]{{13}}|"
    rf"[0-9]{_SEP}[0-9]{{4}}{_SEP}[0-9]{{5}}{_SEP}[0-9]{{2}}{_SEP}[0-9])(?!\d)"
    rf"|(?<!\d)(?P<grouped_account>{_GROUPED_ACCOUNT})(?!\d)"
    rf"|(?<![\d+])(?P<phone>(?:\+66{_SEP}|0)(?:"
    rf"[689][0-9]{_SEP}[0-9]{{3}}{_SEP}[0-9]{{4}}|"
    rf"2{_SEP}[0-9]{{3}}{_SEP}[0-9]{{4}}|"
    rf"[3457][0-9]{_SEP}[0-9]{{3}}{_SEP}[0-9]{{3}}))(?!\d)",
    re.IGNORECASE,
)
_MARKERS = {
    "labeled_account": "[BANK_ACCOUNT_REDACTED]",
    "grouped_account": "[BANK_ACCOUNT_REDACTED]",
    "national_id": "[THAI_ID_REDACTED]",
    "phone": "[THAI_PHONE_REDACTED]",
}


def _replacement(match: Match[str], original: str) -> str:
    # The account label provides context but is outside the sensitive group.
    group = match.lastgroup
    if group is None:
        raise RuntimeError("Redaction pattern matched without a named group.")
    return original[match.start():match.start(group)] + _MARKERS[group]


class ThaiPDPARedactor:
    """Replace supported Thai phone, national ID and bank account shapes."""

    def redact(self, text: str) -> str:
        """Mask identifiers while preserving the original surrounding text."""
        parts: list[str] = []
        cursor = 0
        for match in _REDACTION_PATTERN.finditer(text.translate(_SCAN_TRANSLATION)):
            parts.append(text[cursor:match.start()])
            parts.append(_replacement(match, text))
            cursor = match.end()
        parts.append(text[cursor:])
        return "".join(parts)
