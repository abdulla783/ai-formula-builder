from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app import models
from app.database import Base, engine, get_db
from app.schemas import (
    FormulaCreate,
    FormulaExecutionResult,
    FormulaGenerateRequest,
    FormulaOut,
    FormulaProposal,
    JobCreate,
    JobOut,
)
from app.services import formula_service

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Formula Builder", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/jobs", response_model=JobOut)
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    job = models.Job(**payload.model_dump())
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@app.get("/jobs", response_model=list[JobOut])
def list_jobs(db: Session = Depends(get_db)):
    return db.query(models.Job).all()


@app.post("/formulas/generate", response_model=FormulaProposal)
def generate_formula(payload: FormulaGenerateRequest):
    try:
        return formula_service.generate_proposal(payload.prompt)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/formulas", response_model=FormulaOut)
def create_formula(payload: FormulaCreate, db: Session = Depends(get_db)):
    return formula_service.save_formula(db, payload)


@app.get("/formulas", response_model=list[FormulaOut])
def list_formulas(db: Session = Depends(get_db)):
    return db.query(models.Formula).all()


@app.post("/formulas/{formula_id}/execute", response_model=FormulaExecutionResult)
def execute_formula(formula_id: int, db: Session = Depends(get_db)):
    formula = db.get(models.Formula, formula_id)
    if formula is None:
        raise HTTPException(status_code=404, detail="Formula not found")
    return formula_service.execute_formula(db, formula)
