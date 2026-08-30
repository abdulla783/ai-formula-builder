import enum
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JobType(str, enum.Enum):
    roofing = "roofing"
    siding = "siding"
    windows = "windows"
    gutters = "gutters"


class JobStage(str, enum.Enum):
    lead = "lead"
    quoted = "quoted"
    won = "won"
    lost = "lost"
    in_progress = "in_progress"
    completed = "completed"


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_name: Mapped[str] = mapped_column(String, nullable=False)
    city: Mapped[str] = mapped_column(String, nullable=False)
    state: Mapped[str] = mapped_column(String, nullable=False)
    lead_source: Mapped[str] = mapped_column(String, nullable=False)
    job_type: Mapped[JobType] = mapped_column(Enum(JobType), nullable=False)
    material_type: Mapped[str] = mapped_column(String, nullable=False)
    measurement_sqft: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    window_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    job_value: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    stage: Mapped[JobStage] = mapped_column(Enum(JobStage), nullable=False, default=JobStage.lead)
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    computed_fields: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


class FormulaType(str, enum.Enum):
    rule = "rule"
    computed = "computed"


class Formula(Base):
    __tablename__ = "formulas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    prompt: Mapped[str] = mapped_column(String, nullable=False)
    formula_type: Mapped[FormulaType] = mapped_column(Enum(FormulaType), nullable=False)
    target_field: Mapped[str] = mapped_column(String, nullable=False)
    expression: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
