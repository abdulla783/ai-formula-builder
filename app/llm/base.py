from abc import ABC, abstractmethod

from app.schemas import FormulaProposal


class LLMProvider(ABC):
    @abstractmethod
    def generate_formula(self, prompt: str, schema_fields: list[str]) -> FormulaProposal:
        """Turn a natural-language prompt into a structured formula proposal."""
