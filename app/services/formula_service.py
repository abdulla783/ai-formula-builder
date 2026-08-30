from sqlalchemy.orm import Session

from app.llm import get_llm_provider
from app.models import Formula, FormulaType, Job
from app.schemas import FormulaCreate, FormulaExecutionResult, FormulaProposal
from app.services.expression_evaluator import ExpressionError, SafeExpressionEvaluator

NUMERIC_SCHEMA_FIELDS = ["job_value", "measurement_sqft", "window_count"]

_evaluator = SafeExpressionEvaluator(allowed_fields=set(NUMERIC_SCHEMA_FIELDS))


def generate_proposal(prompt: str) -> FormulaProposal:
    provider = get_llm_provider()
    proposal = provider.generate_formula(prompt, NUMERIC_SCHEMA_FIELDS)

    # Validate before it's ever shown to the user for confirmation.
    dummy_context = {field: 0 for field in NUMERIC_SCHEMA_FIELDS}
    _evaluator.evaluate(proposal.expression, dummy_context)

    return proposal


def save_formula(db: Session, data: FormulaCreate) -> Formula:
    formula = Formula(**data.model_dump())
    db.add(formula)
    db.commit()
    db.refresh(formula)
    return formula


def execute_formula(db: Session, formula: Formula) -> FormulaExecutionResult:
    jobs = db.query(Job).all()
    updated_ids: list[int] = []

    for job in jobs:
        context = {field: getattr(job, field) for field in NUMERIC_SCHEMA_FIELDS}
        try:
            result = _evaluator.evaluate(formula.expression, context)
        except ExpressionError:
            continue

        if formula.formula_type == FormulaType.rule:
            if result and formula.target_field not in job.tags:
                job.tags = [*job.tags, formula.target_field]
                updated_ids.append(job.id)
        else:
            job.computed_fields = {**job.computed_fields, formula.target_field: result}
            updated_ids.append(job.id)

    formula.is_active = True
    db.commit()

    return FormulaExecutionResult(
        formula_id=formula.id,
        jobs_evaluated=len(jobs),
        jobs_matched=len(updated_ids),
        updated_job_ids=updated_ids,
    )
