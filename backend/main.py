from __future__ import annotations

import logging
import os
import random
import time

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from faker import Faker
from sqlalchemy import Column, Date, Integer, Numeric, String, create_engine, func
from sqlalchemy.engine import URL
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from etl import build_campaign_datamart

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Marketing Analytics API", version="1.1.0")
fake = Faker()

required_env = ("DB_USER", "DB_PASS", "DB_HOST", "DB_NAME")
missing_env = [key for key in required_env if not os.getenv(key)]
if missing_env:
    raise RuntimeError(f"Missing required environment variables: {', '.join(missing_env)}")

database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASS"],
    host=os.environ["DB_HOST"],
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.environ["DB_NAME"],
)
engine = create_engine(
    database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 5},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class MarketingMetrics(Base):
    __tablename__ = "marketing_metrics"

    id = Column(Integer, primary_key=True, index=True)
    campaign_name = Column(String(100), nullable=False)
    date = Column(Date, nullable=False)
    impressions = Column(Integer, nullable=False, default=0)
    clicks = Column(Integer, nullable=False, default=0)
    conversions = Column(Integer, nullable=False, default=0)
    spend = Column(Numeric(10, 2), nullable=False, default=0)
    revenue = Column(Numeric(10, 2), nullable=False, default=0)


max_retries = 5
for attempt in range(1, max_retries + 1):
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Connected to PostgreSQL; source table is ready.")
        break
    except OperationalError:
        logger.exception("Database connection attempt %s/%s failed", attempt, max_retries)
        if attempt == max_retries:
            raise
        time.sleep(5)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/load_data")
def load_data(db: Session = Depends(get_db)):
    campaigns = [
        "Google Search Ads",
        "Meta Retargeting",
        "LinkedIn B2B",
        "Email Promo Q3",
        "TikTok Influencers",
    ]
    new_records = []
    records_count = random.randint(30, 150)

    try:
        for _ in range(records_count):
            campaign = random.choice(campaigns)
            impressions = random.randint(10_000, 200_000)
            clicks = int(impressions * random.uniform(0.01, 0.08))
            conversions = int(clicks * random.uniform(0.01, 0.10))
            spend = round(impressions * random.uniform(0.02, 0.08), 2)
            revenue = round(conversions * random.uniform(30, 150), 2)
            event_date = fake.date_between(start_date="-6M", end_date="today")
            new_records.append(
                MarketingMetrics(
                    campaign_name=campaign,
                    date=event_date,
                    impressions=impressions,
                    clicks=clicks,
                    conversions=conversions,
                    spend=spend,
                    revenue=revenue,
                )
            )

        db.add_all(new_records)
        db.commit()
        return {
            "status": "success",
            "message": f"Generated and stored {len(new_records)} synthetic records.",
            "records_added": len(new_records),
        }
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to generate synthetic metrics")
        raise HTTPException(status_code=500, detail="Failed to generate synthetic metrics") from exc


@app.post("/build_datamart")
def build_datamart():
    try:
        raw = pd.read_sql("SELECT * FROM marketing_metrics", engine)
        if raw.empty:
            return {
                "status": "warning",
                "message": "No source data is available. Generate metrics first.",
            }

        datamart = build_campaign_datamart(raw)
        # PostgreSQL supports transactional DDL, so the replacement is committed atomically.
        with engine.begin() as connection:
            datamart.to_sql(
                "campaign_roi_mart",
                connection,
                if_exists="replace",
                index=False,
                method="multi",
            )

        return {
            "status": "success",
            "message": "Campaign data mart was recalculated.",
            "campaigns_processed": int(len(datamart)),
        }
    except Exception as exc:
        logger.exception("ETL data mart refresh failed")
        raise HTTPException(status_code=500, detail="Data mart refresh failed") from exc


@app.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    try:
        count = db.query(func.count(MarketingMetrics.id)).scalar()
        return {"total_records": int(count or 0)}
    except Exception as exc:
        logger.exception("Failed to read source table statistics")
        raise HTTPException(status_code=500, detail="Failed to read source statistics") from exc
