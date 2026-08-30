from app.llm.mock_provider import MockLLMProvider
from app.models import FormulaType

provider = MockLLMProvider()
FIELDS = ["job_value", "measurement_sqft", "window_count"]


def test_rule_prompt():
    proposal = provider.generate_formula(
        "if job_value is over 8000 tag as high_value", FIELDS
    )
    assert proposal.formula_type == FormulaType.rule
    assert proposal.target_field == "high_value"
    assert "job_value > 8000" == proposal.expression


def test_computed_prompt():
    proposal = provider.generate_formula(
        "commission is 10% of job_value plus 50", FIELDS
    )
    assert proposal.formula_type == FormulaType.computed
    assert proposal.target_field == "commission"
    assert proposal.expression == "(job_value * (10 / 100)) + 50"


def test_unparseable_prompt_raises():
    import pytest

    with pytest.raises(ValueError):
        provider.generate_formula("make the CRM better somehow", FIELDS)
