"""
Dashboard REST API.

All routes are protected by a static API key header:
  X-API-Key: <DASHBOARD_API_KEY from .env>

This is intentionally simple for demo — no JWT, no user model.
In production: replace with proper auth (Supabase Auth, etc.).
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import APIKeyHeader
from sqlalchemy import select, desc, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.call_controller import call_controller
from app.database import get_db
from app.models.db_models import Call, Clinic, Appointment
from app.schemas.schemas import CallListOut, CallOut, ClinicOut, ClinicUpdate, LiveCallStatus

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(key: str = Depends(_api_key_header)):
    if key != settings.API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return key


# ─── Calls ────────────────────────────────────────────────────────────────────

@router.get("/calls", response_model=CallListOut, dependencies=[Depends(verify_api_key)])
async def list_calls(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    offset = (page - 1) * limit
    query = select(Call).order_by(desc(Call.started_at))
    count_query = select(func.count()).select_from(Call)

    if status:
        query = query.where(Call.status == status)
        count_query = count_query.where(Call.status == status)

    total = (await db.execute(count_query)).scalar_one()
    calls = (await db.execute(query.offset(offset).limit(limit))).scalars().all()

    return CallListOut(calls=[CallOut.model_validate(c) for c in calls], total=total)


@router.get("/calls/{call_id}", response_model=CallOut, dependencies=[Depends(verify_api_key)])
async def get_call(call_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Call).where(Call.id == call_id))
    call = result.scalar_one_or_none()
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    return CallOut.model_validate(call)


# ─── Live Monitor ─────────────────────────────────────────────────────────────

@router.get("/calls/live/active", dependencies=[Depends(verify_api_key)])
async def live_calls():
    """Returns currently active calls from in-memory session registry."""
    return {
        "active_count": call_controller.active_count(),
        "calls": call_controller.list_active(),
    }


# ─── Clinic Config ────────────────────────────────────────────────────────────

@router.get("/clinic", response_model=ClinicOut, dependencies=[Depends(verify_api_key)])
async def get_clinic(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Clinic).where(Clinic.is_active == True).limit(1))  # noqa: E712
    clinic = result.scalar_one_or_none()
    if not clinic:
        raise HTTPException(status_code=404, detail="No active clinic found")
    return ClinicOut.model_validate(clinic)


@router.patch("/clinic", response_model=ClinicOut, dependencies=[Depends(verify_api_key)])
async def update_clinic(payload: ClinicUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Clinic).where(Clinic.is_active == True).limit(1))  # noqa: E712
    clinic = result.scalar_one_or_none()
    if not clinic:
        raise HTTPException(status_code=404, detail="No active clinic found")

    update_data = payload.model_dump(exclude_none=True)
    for key, value in update_data.items():
        setattr(clinic, key, value)

    await db.commit()
    await db.refresh(clinic)
    return ClinicOut.model_validate(clinic)


# ─── Stats / Health ───────────────────────────────────────────────────────────

@router.get("/stats", dependencies=[Depends(verify_api_key)])
async def stats(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count()).select_from(Call))).scalar_one()
    completed = (await db.execute(
        select(func.count()).select_from(Call).where(Call.status == "completed")
    )).scalar_one()
    appts = (await db.execute(select(func.count()).select_from(Appointment))).scalar_one()

    return {
        "total_calls": total,
        "completed_calls": completed,
        "total_appointments": appts,
        "active_calls": call_controller.active_count(),
    }


@router.get("/health")
async def health():
    return {"status": "ok", "active_calls": call_controller.active_count()}
