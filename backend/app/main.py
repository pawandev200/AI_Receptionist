"""
FastAPI application entry point.

Startup sequence:
  1. Create all DB tables (idempotent via SQLAlchemy create_all)
  2. Seed default clinic if none exists
  3. Register routes: webhooks + dashboard API
  4. Configure CORS for React frontend dev server

CORS is open in dev (allow_origins=["*"]). Tighten to your
Vercel domain before any real deployment.
"""
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api import dashboard, webhooks
from app.config import settings
from app.database import AsyncSessionLocal, init_db
from app.models.db_models import Clinic

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting AI Receptionist backend (env=%s)", settings.APP_ENV)

    await init_db()
    await _seed_clinic()

    logger.info("Startup complete — waiting for calls")
    yield
    logger.info("Shutdown complete")


app = FastAPI(
    title="AI Receptionist",
    description="Voice AI platform for dental clinics",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # tighten to ["http://localhost:5173", "https://your.vercel.app"] in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhooks.router, tags=["Twilio"])
app.include_router(dashboard.router, tags=["Dashboard"])


# ─── Clinic seed ──────────────────────────────────────────────────────────────

async def _seed_clinic() -> None:
    """Insert default clinic on first run if table is empty."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Clinic).limit(1))
        if result.scalar_one_or_none():
            logger.info("Clinic already seeded")
            return

        clinic = Clinic(
            id=str(uuid.uuid4()),
            name=settings.DEFAULT_CLINIC_NAME,
            twilio_number=settings.DEFAULT_CLINIC_PHONE,
            business_hours=settings.DEFAULT_BUSINESS_HOURS,
            address=settings.DEFAULT_ADDRESS,
            accepted_insurance=settings.DEFAULT_ACCEPTED_INSURANCE,
            faqs=[
                {"q": "Do you accept walk-ins?", "a": "We do accept walk-ins, but appointments are preferred to minimise wait times."},
                {"q": "Do you offer payment plans?", "a": "Yes, we offer flexible payment plans. Please ask our staff for details."},
                {"q": "How do I request X-rays?", "a": "X-rays are taken at your first visit and then as needed. Just let us know when you book."},
            ],
        )
        db.add(clinic)
        await db.commit()
        logger.info("Default clinic seeded: %s", settings.DEFAULT_CLINIC_NAME)
