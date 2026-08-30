"""Seeds the database with dummy contractor CRM jobs for windows/roofing/siding leads."""

from dotenv import load_dotenv

load_dotenv()

from app.database import Base, SessionLocal, engine
from app.models import Job, JobStage, JobType

DUMMY_JOBS = [
    dict(
        customer_name="Karen Lindqvist",
        city="Fargo",
        state="ND",
        lead_source="Google Ads",
        job_type=JobType.roofing,
        material_type="asphalt_shingle",
        measurement_sqft=2200,
        job_value=13500,
        stage=JobStage.won,
    ),
    dict(
        customer_name="Mike Delgado",
        city="Sioux Falls",
        state="SD",
        lead_source="Referral",
        job_type=JobType.siding,
        material_type="vinyl_siding",
        measurement_sqft=1600,
        job_value=8900,
        stage=JobStage.quoted,
    ),
    dict(
        customer_name="Priya Chandran",
        city="Fargo",
        state="ND",
        lead_source="Home Show",
        job_type=JobType.windows,
        material_type="vinyl_windows",
        window_count=14,
        job_value=11200,
        stage=JobStage.in_progress,
    ),
    dict(
        customer_name="Tom Baird",
        city="Bismarck",
        state="ND",
        lead_source="Google Ads",
        job_type=JobType.roofing,
        material_type="metal",
        measurement_sqft=3100,
        job_value=21800,
        stage=JobStage.won,
    ),
    dict(
        customer_name="Linda Osei",
        city="Rapid City",
        state="SD",
        lead_source="Facebook Ads",
        job_type=JobType.siding,
        material_type="fiber_cement",
        measurement_sqft=1900,
        job_value=10650,
        stage=JobStage.lead,
    ),
    dict(
        customer_name="Derek Vang",
        city="Fargo",
        state="ND",
        lead_source="Referral",
        job_type=JobType.windows,
        material_type="vinyl_windows",
        window_count=8,
        job_value=6400,
        stage=JobStage.lost,
    ),
    dict(
        customer_name="Angela Ruiz",
        city="Minot",
        state="ND",
        lead_source="Google Ads",
        job_type=JobType.roofing,
        material_type="asphalt_shingle",
        measurement_sqft=1750,
        job_value=9800,
        stage=JobStage.completed,
    ),
    dict(
        customer_name="Sam Whitfield",
        city="Aberdeen",
        state="SD",
        lead_source="Home Show",
        job_type=JobType.siding,
        material_type="vinyl_siding",
        measurement_sqft=2400,
        job_value=15200,
        stage=JobStage.quoted,
    ),
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Job).count() > 0:
            print("Jobs table already has data, skipping seed.")
            return
        db.add_all(Job(**data) for data in DUMMY_JOBS)
        db.commit()
        print(f"Seeded {len(DUMMY_JOBS)} dummy jobs.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
