import os

os.environ["LLM_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///./test_formula_builder.db"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def _create_job(job_value=9000):
    payload = {
        "customer_name": "Test Customer",
        "city": "Fargo",
        "state": "ND",
        "lead_source": "Google Ads",
        "job_type": "roofing",
        "material_type": "asphalt_shingle",
        "measurement_sqft": 2000,
        "window_count": 0,
        "job_value": job_value,
        "stage": "quoted",
    }
    response = client.post("/jobs", json=payload)
    assert response.status_code == 200
    return response.json()


def test_generate_and_execute_rule_formula():
    _create_job(job_value=9000)
    _create_job(job_value=3000)

    gen = client.post(
        "/formulas/generate", json={"prompt": "if job_value is over 8000 tag as high_value"}
    )
    assert gen.status_code == 200
    proposal = gen.json()
    assert proposal["formula_type"] == "rule"

    created = client.post(
        "/formulas",
        json={
            "name": proposal["name"],
            "prompt": "if job_value is over 8000 tag as high_value",
            "formula_type": proposal["formula_type"],
            "target_field": proposal["target_field"],
            "expression": proposal["expression"],
            "description": proposal["description"],
        },
    )
    assert created.status_code == 200
    formula_id = created.json()["id"]

    executed = client.post(f"/formulas/{formula_id}/execute")
    assert executed.status_code == 200
    result = executed.json()
    assert result["jobs_evaluated"] == 2
    assert result["jobs_matched"] == 1

    jobs = client.get("/jobs").json()
    high_value_jobs = [j for j in jobs if "high_value" in j["tags"]]
    assert len(high_value_jobs) == 1
    assert high_value_jobs[0]["job_value"] == 9000


def test_generate_formula_rejects_unparseable_prompt():
    response = client.post("/formulas/generate", json={"prompt": "improve everything"})
    assert response.status_code == 422
