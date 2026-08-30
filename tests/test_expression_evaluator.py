import pytest

from app.services.expression_evaluator import ExpressionError, SafeExpressionEvaluator

evaluator = SafeExpressionEvaluator(allowed_fields={"job_value", "measurement_sqft"})


def test_comparison():
    assert evaluator.evaluate("job_value > 5000", {"job_value": 8000, "measurement_sqft": 0}) is True
    assert evaluator.evaluate("job_value > 5000", {"job_value": 1000, "measurement_sqft": 0}) is False


def test_arithmetic():
    result = evaluator.evaluate("job_value * (10 / 100)", {"job_value": 2000, "measurement_sqft": 0})
    assert result == 200


def test_boolean_combination():
    context = {"job_value": 9000, "measurement_sqft": 2000}
    assert evaluator.evaluate("job_value > 5000 and measurement_sqft > 1000", context) is True


def test_whitelisted_functions():
    context = {"job_value": -5, "measurement_sqft": 0}
    assert evaluator.evaluate("abs(job_value)", context) == 5


def test_disallowed_field_rejected():
    with pytest.raises(ExpressionError):
        evaluator.evaluate("customer_name == 'x'", {"job_value": 0, "measurement_sqft": 0})


def test_disallowed_call_rejected():
    with pytest.raises(ExpressionError):
        evaluator.evaluate("__import__('os').system('echo hi')", {"job_value": 0, "measurement_sqft": 0})


def test_invalid_syntax_rejected():
    with pytest.raises(ExpressionError):
        evaluator.evaluate("job_value >>>> 5", {"job_value": 0, "measurement_sqft": 0})
