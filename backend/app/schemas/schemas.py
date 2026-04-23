from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel


# ─── Clinic ───────────────────────────────────────────────────────────────────

class ClinicUpdate(BaseModel):
    name: Optional[str] = None
    business_hours: Optional[str] = None
    address: Optional[str] = None
    accepted_insurance: Optional[str] = None
    escalation_number: Optional[str] = None
    faqs: Optional[list[dict]] = None


class ClinicOut(BaseModel):
    id: str
    name: str
    twilio_number: str
    business_hours: str
    address: str
    accepted_insurance: str
    escalation_number: Optional[str]
    faqs: list[dict]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Call ─────────────────────────────────────────────────────────────────────

class CallOut(BaseModel):
    id: str
    clinic_id: str
    patient_id: Optional[str]
    twilio_call_sid: str
    caller_number: Optional[str]
    agent_type: str
    status: str
    duration_s: Optional[int]
    transcript: Optional[str]
    structured_output: Optional[dict[str, Any]]
    started_at: datetime
    ended_at: Optional[datetime]

    class Config:
        from_attributes = True


class CallListOut(BaseModel):
    calls: list[CallOut]
    total: int


# ─── Patient ──────────────────────────────────────────────────────────────────

class PatientOut(BaseModel):
    id: str
    clinic_id: str
    name: str
    phone: str
    dob: Optional[str]
    insurance_name: Optional[str]

    class Config:
        from_attributes = True


# ─── Appointment ──────────────────────────────────────────────────────────────

class AppointmentOut(BaseModel):
    id: str
    patient_id: str
    clinic_id: str
    reason: Optional[str]
    requested_time: Optional[str]
    status: str
    sms_sent: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Live Status ──────────────────────────────────────────────────────────────

class LiveCallStatus(BaseModel):
    call_sid: str
    clinic_id: str
    caller_number: str
    status: str
    duration_s: int
    partial_transcript: str
    agent_state: str
