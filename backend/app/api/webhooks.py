"""
Twilio webhook and Media Stream WebSocket routes.

Critical fix: session.deepgram.start() is a synchronous blocking call
(it waits up to 5s for Deepgram's Open event via threading.Event.wait).
Calling it directly from an async handler freezes the asyncio event loop,
which stops Twilio's WebSocket from receiving heartbeats → Twilio hangs up.

Fix: await asyncio.to_thread(session.deepgram.start)
This runs the blocking call in a thread pool executor without blocking
the event loop. All other coroutines continue running normally.
"""
import asyncio
import base64
import json
import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Request, Response, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.config import settings
from app.core.call_controller import call_controller
from app.core import voice_pipeline
from app.database import AsyncSessionLocal
from app.models.db_models import Call, Clinic
from app.services.twilio_svc import build_stream_twiml, send_sms

logger = logging.getLogger(__name__)
router = APIRouter()

_FALLBACK_CLINIC = {
    "id": "default",
    "name": settings.DEFAULT_CLINIC_NAME,
    "business_hours": settings.DEFAULT_BUSINESS_HOURS,
    "address": settings.DEFAULT_ADDRESS,
    "accepted_insurance": settings.DEFAULT_ACCEPTED_INSURANCE,
    "faqs": [],
}


# ─── Inbound call webhook ─────────────────────────────────────────────────────

@router.post("/webhook/inbound")
async def inbound_call(request: Request):
    """
    Twilio hits this on incoming call.
    Returns TwiML to open a bidirectional Media Stream WebSocket.
    """
    form = await request.form()
    call_sid = form.get("CallSid", "")
    caller   = form.get("From", "unknown")
    called   = form.get("To", "")

    logger.info("Inbound call: sid=%s from=%s to=%s", call_sid, caller, called)

    if not call_sid:
        return Response(content="<Response><Hangup/></Response>", media_type="text/xml")

    asyncio.create_task(_create_call_record(call_sid, caller, called))

    twiml = build_stream_twiml(call_sid)
    return Response(content=twiml, media_type="text/xml")


# ─── Twilio Media Streams WebSocket ───────────────────────────────────────────

@router.websocket("/ws/media/{call_sid}")
async def media_stream(websocket: WebSocket, call_sid: str):
    """
    Bidirectional WebSocket with Twilio.

    Key concurrency note:
      deepgram.start() is sync+blocking (waits for Open event).
      It MUST run via asyncio.to_thread() to avoid freezing the event loop.
      Freezing the loop = Twilio sees no heartbeat = call dropped.
    """
    await websocket.accept()
    logger.info("WS connected: call_sid=%s", call_sid)

    loop = asyncio.get_running_loop()

    clinic_data = await _load_clinic_by_call(call_sid) or _FALLBACK_CLINIC

    session = call_controller.create(
        call_sid=call_sid,
        clinic_id=clinic_data["id"],
        caller_number="",
        clinic_data=clinic_data,
        loop=loop,
    )

    # Start the pipeline as a concurrent task.
    # voice_pipeline.run() waits for stream_sid before sending greeting.
    pipeline_task = asyncio.create_task(
        voice_pipeline.run(websocket, session)
    )

    try:
        async for raw in websocket.iter_text():
            msg   = json.loads(raw)
            event = msg.get("event")

            if event == "connected":
                logger.debug("WS stream connected for %s", call_sid)

            elif event == "start":
                session.stream_sid     = msg["start"]["streamSid"]
                session.caller_number  = (
                    msg["start"]
                    .get("customParameters", {})
                    .get("from", "unknown")
                ) or "unknown"

                logger.info(
                    "Stream started: call_sid=%s stream_sid=%s caller=%s",
                    call_sid, session.stream_sid, session.caller_number
                )

                # ─── CRITICAL FIX ────────────────────────────────────────────
                # deepgram.start() blocks (threading.Event.wait up to 5s).
                # Run it in a thread executor so the event loop stays alive.
                # The pipeline task is already running and will send the
                # greeting only after stream_sid is set (which happened above).
                started = await asyncio.to_thread(session.deepgram.start)
                if not started:
                    logger.error(
                        "Deepgram failed to connect for call %s — aborting", call_sid
                    )
                    break
                # ─────────────────────────────────────────────────────────────

                asyncio.create_task(
                    _update_call_status(call_sid, "active", session.caller_number)
                )

            elif event == "media":
                # Forward µ-law bytes to Deepgram — zero transcoding needed
                audio = base64.b64decode(msg["media"]["payload"])
                session.deepgram.send(audio)

            elif event == "stop":
                logger.info("Stream stopped: call_sid=%s", call_sid)
                break

    except WebSocketDisconnect:
        logger.info("WS disconnected: call_sid=%s", call_sid)
    except Exception as exc:
        logger.exception("WS error on %s: %s", call_sid, exc)
    finally:
        pipeline_task.cancel()

        if session.deepgram:
            # finish() is also sync — run in thread to be safe
            await asyncio.to_thread(session.deepgram.finish)

        asyncio.create_task(_finalise_call(session))
        call_controller.remove(call_sid)
        logger.info("WS cleanup complete: call_sid=%s", call_sid)


# ─── Call status webhook ──────────────────────────────────────────────────────

@router.post("/webhook/status")
async def call_status(request: Request):
    form     = await request.form()
    call_sid = form.get("CallSid", "")
    status   = form.get("CallStatus", "")
    duration = form.get("CallDuration", "0")

    logger.info(
        "Call status: sid=%s status=%s duration=%s", call_sid, status, duration
    )

    if status in ("completed", "failed", "busy", "no-answer", "canceled"):
        asyncio.create_task(
            _update_call_status(call_sid, status, duration_s=int(duration or 0))
        )

    return Response(content="", status_code=204)


# ─── DB helpers ───────────────────────────────────────────────────────────────

async def _create_call_record(call_sid: str, caller: str, called: str) -> None:
    try:
        async with AsyncSessionLocal() as db:
            call = Call(
                id=str(uuid.uuid4()),
                twilio_call_sid=call_sid,
                clinic_id="default",
                caller_number=caller,
                status="initiated",
                agent_type="receptionist",
            )
            db.add(call)
            await db.commit()
            logger.debug("Call record created: %s", call_sid)
    except Exception as exc:
        logger.exception("Failed to create call record for %s: %s", call_sid, exc)


async def _update_call_status(
    call_sid: str,
    status: str,
    caller_number: str | None = None,
    duration_s: int | None = None,
) -> None:
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Call).where(Call.twilio_call_sid == call_sid)
            )
            call = result.scalar_one_or_none()
            if call:
                call.status = status
                if caller_number:
                    call.caller_number = caller_number
                if duration_s is not None:
                    call.duration_s = duration_s
                await db.commit()
    except Exception as exc:
        logger.exception("Failed to update call status for %s: %s", call_sid, exc)


async def _finalise_call(session) -> None:
    """Write transcript + structured output to DB after call ends."""
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Call).where(Call.twilio_call_sid == session.call_sid)
            )
            call = result.scalar_one_or_none()
            if call:
                call.status     = "completed"
                call.ended_at   = datetime.utcnow()
                call.duration_s = session.duration_s
                call.transcript = "\n".join(session.full_transcript)
                if session.agent:
                    call.structured_output = session.agent.get_structured_output()
                await db.commit()
                logger.info("Call finalised: %s (%ds)", session.call_sid, session.duration_s)

        # Send SMS if appointment was captured
        if session.agent:
            output = session.agent.get_structured_output()
            if output.get("preferred_time") and session.caller_number not in ("unknown", ""):
                _send_appointment_sms(
                    session.caller_number, output, session.clinic_id
                )
    except Exception as exc:
        logger.exception("Failed to finalise call %s: %s", session.call_sid, exc)


def _send_appointment_sms(phone: str, output: dict, clinic_name: str) -> None:
    name  = output.get("patient_name") or "there"
    time_ = output.get("preferred_time", "your requested time")
    msg   = (
        f"Hi {name}! This is {clinic_name}. "
        f"We've received your appointment request for {time_}. "
        "Our team will confirm shortly. Reply STOP to opt out."
    )
    send_sms(phone, msg)


async def _load_clinic_by_call(call_sid: str) -> dict | None:
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Clinic).where(Clinic.is_active == True).limit(1)  # noqa: E712
            )
            clinic = result.scalar_one_or_none()
            if clinic:
                return {
                    "id":                 clinic.id,
                    "name":               clinic.name,
                    "business_hours":     clinic.business_hours,
                    "address":            clinic.address,
                    "accepted_insurance": clinic.accepted_insurance,
                    "faqs":               clinic.faqs or [],
                }
    except Exception as exc:
        logger.warning("Clinic lookup failed: %s", exc)
    return None