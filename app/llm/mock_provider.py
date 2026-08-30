"""
Deterministic stand-in for a real LLM call.

Real usage (LLM_PROVIDER=openai) sends the prompt + schema to GPT with a
function-calling schema that forces the same FormulaProposal shape this mock
returns, so callers never know which provider answered. This lets the app be
demoed and tested without spending on API calls, and keeps the parsing logic
here honest about exactly what shape a "generate a formula" call needs to
produce.
"""

import re

from app.llm.base import LLMProvider
from app.schemas import FormulaProposal
from app.models import FormulaType

COMPARISON_PATTERNS = [
    (r"\b(?:over|above|more than|greater than)\b", ">"),
    (r"\b(?:at least|minimum of|no less than)\b", ">="),
    (r"\b(?:under|below|less than|fewer than)\b", "<"),
    (r"\b(?:at most|maximum of|no more than)\b", "<="),
    (r"\b(?:exactly|equal to)\b", "=="),
]

NUMBER_RE = re.compile(r"(\d+(?:\.\d+)?)")
TAG_RE = re.compile(r"(?:tag|flag|mark)(?:\s+(?:it|them|as))*\s+as\s+([a-z0-9_\- ]+)")
PERCENT_OF_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*of\s+([a-z_ ]+)")
PLUS_FLAT_RE = re.compile(r"plus\s+(\d+(?:\.\d+)?)")
TARGET_NAME_RE = re.compile(r"^(commission|bonus|discount|payout|margin)\b")


def _normalize_field(text: str, schema_fields: list[str]) -> str | None:
    text_lower = text.strip().lower()
    text_with_spaces = text_lower.replace("_", " ")
    for field in schema_fields:
        field_spaced = field.replace("_", " ")
        if field in text_lower or field_spaced in text_with_spaces:
            return field
    return None


class MockLLMProvider(LLMProvider):
    def generate_formula(self, prompt: str, schema_fields: list[str]) -> FormulaProposal:
        lower = prompt.lower()

        percent_match = PERCENT_OF_RE.search(lower)
        if percent_match:
            return self._build_computed(prompt, lower, percent_match, schema_fields)

        for pattern, op in COMPARISON_PATTERNS:
            if re.search(pattern, lower):
                proposal = self._build_rule(prompt, lower, op, schema_fields)
                if proposal:
                    return proposal

        raise ValueError(
            "Could not derive a formula from this prompt. Try phrasing like "
            "'if job_value is over 8000 tag as high_value' or "
            "'commission is 10% of job_value plus 50'."
        )

    def _build_rule(self, prompt, lower, op, schema_fields) -> FormulaProposal | None:
        field = _normalize_field(lower, schema_fields)
        numbers = NUMBER_RE.findall(lower)
        if not field or not numbers:
            return None
        threshold = numbers[0]

        tag_match = TAG_RE.search(lower)
        tag = tag_match.group(1).strip().replace(" ", "_") if tag_match else "flagged"

        expression = f"{field} {op} {threshold}"
        description = f"Tags a job as '{tag}' when {field} is {self._op_english(op)} {threshold}."
        return FormulaProposal(
            name=f"Auto rule: {tag}",
            formula_type=FormulaType.rule,
            target_field=tag,
            expression=expression,
            description=description,
        )

    def _build_computed(self, prompt, lower, percent_match, schema_fields) -> FormulaProposal:
        percent = percent_match.group(1)
        field_text = percent_match.group(2)
        field = _normalize_field(field_text, schema_fields) or field_text.strip().replace(" ", "_")

        expression = f"{field} * ({percent} / 100)"
        flat_match = PLUS_FLAT_RE.search(lower)
        if flat_match:
            expression = f"({expression}) + {flat_match.group(1)}"

        target_match = TARGET_NAME_RE.search(lower)
        target_field = target_match.group(1) if target_match else "computed_value"

        description = f"Computes '{target_field}' as {percent}% of {field}"
        if flat_match:
            description += f" plus a flat {flat_match.group(1)}"
        description += "."

        return FormulaProposal(
            name=f"Auto computed: {target_field}",
            formula_type=FormulaType.computed,
            target_field=target_field,
            expression=expression,
            description=description,
        )

    @staticmethod
    def _op_english(op: str) -> str:
        return {
            ">": "greater than",
            ">=": "at least",
            "<": "less than",
            "<=": "at most",
            "==": "equal to",
        }[op]
