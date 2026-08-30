import json
import os

from openai import OpenAI

from app.llm.base import LLMProvider
from app.schemas import FormulaProposal

FORMULA_TOOL = {
    "type": "function",
    "function": {
        "name": "propose_formula",
        "description": "Propose a structured formula derived from a natural-language request.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "formula_type": {"type": "string", "enum": ["rule", "computed"]},
                "target_field": {
                    "type": "string",
                    "description": "Tag name for rule formulas, or output field name for computed formulas.",
                },
                "expression": {
                    "type": "string",
                    "description": "Python-expression-like formula using only the given schema fields, "
                    "numeric literals, + - * / % ** comparisons, and, or, and the functions "
                    "abs/round/min/max.",
                },
                "description": {"type": "string"},
            },
            "required": ["name", "formula_type", "target_field", "expression", "description"],
        },
    },
}


class OpenRouterProvider(LLMProvider):
    """Talks to OpenRouter's OpenAI-compatible chat completions endpoint."""

    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1",
        )
        self.model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

    def generate_formula(self, prompt: str, schema_fields: list[str]) -> FormulaProposal:
        system = (
            "You convert a contractor CRM user's plain-English request into a structured "
            "formula. Only use these fields in the expression: "
            f"{', '.join(schema_fields)}. Call propose_formula with the result."
        )
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            tools=[FORMULA_TOOL],
            tool_choice={"type": "function", "function": {"name": "propose_formula"}},
        )
        tool_call = response.choices[0].message.tool_calls[0]
        args = json.loads(tool_call.function.arguments)
        return FormulaProposal(**args)
