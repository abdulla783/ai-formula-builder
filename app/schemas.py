from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models import FormulaType, JobStage, JobType


class JobCreate(BaseModel):
    customer_name: str
    city: str
    state: str
    lead_source: str
    job_type: JobType
    material_type: str
    measurement_sqft: float = 0
    window_count: int = 0
    job_value: float = 0
    stage: JobStage = JobStage.lead


class JobOut(JobCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tags: list[str]
    computed_fields: dict[str, Any]
    created_at: datetime


class FormulaGenerateRequest(BaseModel):
    prompt: str


class FormulaProposal(BaseModel):
    name: str
    formula_type: FormulaType
    target_field: str
    expression: str
    description: str


class FormulaCreate(BaseModel):
    name: str
    prompt: str
    formula_type: FormulaType
    target_field: str
    expression: str
    description: str = ""


class FormulaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    prompt: str
    formula_type: FormulaType
    target_field: str
    expression: str
    description: str
    is_active: bool
    created_at: datetime


class FormulaExecutionResult(BaseModel):
    formula_id: int
    jobs_evaluated: int
    jobs_matched: int
    updated_job_ids: list[int]
