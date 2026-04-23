from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Boolean, Text, DateTime,
    ForeignKey, Float, JSON, func,
)
from sqlalchemy.orm import relationship
from app.database import Base


class Clinic(Base):
    __tablename__ = "clinics"

    id = Column(String, primary_key=True)                       # UUID string
    name = Column(String(200), nullable=False)
    twilio_number = Column(String(20), nullable=False, unique=True)
    business_hours = Column(Text, nullable=False)
    address = Column(Text, nullable=False)
    accepted_insurance = Column(Text, nullable=False)
    faqs = Column(JSON, default=list)                           # [{q, a}, ...]
    escalation_number = Column(String(20), nullable=True)       # human fallback
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    patients = relationship("Patient", back_populates="clinic")
    calls = relationship("Call", back_populates="clinic")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(String, primary_key=True)
    clinic_id = Column(String, ForeignKey("clinics.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    phone = Column(String(20), nullable=False, index=True)
    dob = Column(String(20), nullable=True)                     # YYYY-MM-DD
    insurance_name = Column(String(200), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    clinic = relationship("Clinic", back_populates="patients")
    calls = relationship("Call", back_populates="patient")
    appointments = relationship("Appointment", back_populates="patient")


class Call(Base):
    __tablename__ = "calls"

    id = Column(String, primary_key=True)
    clinic_id = Column(String, ForeignKey("clinics.id"), nullable=False, index=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=True)
    twilio_call_sid = Column(String(60), nullable=False, unique=True, index=True)
    caller_number = Column(String(20), nullable=True)
    agent_type = Column(String(50), default="receptionist")
    status = Column(String(30), default="initiated")            # initiated|active|completed|failed
    duration_s = Column(Integer, nullable=True)
    transcript = Column(Text, nullable=True)
    structured_output = Column(JSON, nullable=True)             # extracted intent/data
    cost_usd = Column(Float, nullable=True)
    started_at = Column(DateTime, server_default=func.now())
    ended_at = Column(DateTime, nullable=True)

    clinic = relationship("Clinic", back_populates="calls")
    patient = relationship("Patient", back_populates="calls")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(String, primary_key=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False, index=True)
    clinic_id = Column(String, ForeignKey("clinics.id"), nullable=False)
    call_id = Column(String, ForeignKey("calls.id"), nullable=True)
    reason = Column(String(300), nullable=True)
    requested_time = Column(String(200), nullable=True)         # free-text: "Tuesday 3pm"
    status = Column(String(30), default="pending")              # pending|confirmed|cancelled
    notes = Column(Text, nullable=True)
    sms_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())

    patient = relationship("Patient", back_populates="appointments")
