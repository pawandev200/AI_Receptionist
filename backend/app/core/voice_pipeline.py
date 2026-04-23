"""
Voice Pipeline — STT → LLM → TTS loop.

"""
import asyncio
import base64
import json
import logging

from fastapi import WebSocket

from app.core.call_controller import CallSession
from app.services import cartesia_svc

logger = logging.getLogger(__name__)

_SPEECH_STARTED = "__SPEECH_STARTED__"


async def run(websocket: WebSocket, session: CallSession) -> None:
    """Main pipeline loop. One instance per active call."""

    # Wait for Twilio <start> event to populate stream_sid
    waited = 0
    while not session.stream_sid and waited < 50:
        await asyncio.sleep(0.1)
        waited += 1

    if not session.stream_sid:
        logger.error("stream_sid never set for %s — aborting", session.call_sid)
        return

    logger.info("Pipeline ready: call=%s stream=%s", session.call_sid, session.stream_sid)

    # Send greeting
    await _send_response(websocket, session, session.agent.get_greeting())

    while True:
        try:
            transcript = await asyncio.wait_for(
                session.transcript_queue.get(), timeout=60.0
            )
        except asyncio.TimeoutError:
            await _send_response(websocket, session, "Are you still there?")
            continue

        # Barge-in sentinel — currently just skipped (barge-in disabled for stability)
        if transcript == _SPEECH_STARTED:
            continue

        # Drop if still processing previous turn
        if session.is_processing:
            logger.debug("Dropping transcript (processing): %r", transcript)
            continue

        session.is_processing = True
        try:
            response_text = await session.agent.process_turn(transcript)
            session.full_transcript.append(f"Agent: {response_text}")
            await _send_response(websocket, session, response_text)

            if session.agent.state.needs_human:
                await asyncio.sleep(0.8)
                await _send_response(websocket, session, "Please hold while I connect you.")
                break

        except Exception as exc:
            logger.exception("Pipeline error on %s: %s", session.call_sid, exc)
            await _send_response(websocket, session, "One moment, let me connect you with staff.")
        finally:
            session.is_processing = False


async def _send_response(websocket: WebSocket, session: CallSession, text: str) -> None:
    """
    Convert text → µ-law → send as a SINGLE WebSocket message to Twilio.

    Key: do NOT chunk with sleep delays. Twilio buffers and plays the
    full audio smoothly. Chunking with asyncio.sleep introduces gaps
    that cause audible breaks and distortion.
    """
    if not text.strip() or not session.stream_sid:
        return

    logger.info("TTS [%s]: %r", session.call_sid, text[:80])
    session.is_speaking = True

    try:
        mulaw_bytes = await cartesia_svc.text_to_mulaw(text)
        if not mulaw_bytes:
            logger.warning("Empty TTS audio for: %r", text[:40])
            return

        # Send the entire audio as one message — Twilio handles buffering
        payload = base64.b64encode(mulaw_bytes).decode("utf-8")
        await websocket.send_text(json.dumps({
            "event": "media",
            "streamSid": session.stream_sid,
            "media": {"payload": payload},
        }))

        # CHUNK_SIZE = 160  # 20ms for 8kHz µ-law
        # for i in range(0, len(mulaw_bytes), CHUNK_SIZE):
        #     chunk = mulaw_bytes[i:i + CHUNK_SIZE]
        #     payload = base64.b64encode(chunk).decode("utf-8")

        #     await websocket.send_text(json.dumps({
        #         "event": "media",
        #         "streamSid": session.stream_sid,
        #         "media": {"payload": payload},
        #     }))
        #     await asyncio.sleep(0.02)  # sent µ-law in 160-byte chunks with asyncio.sleep(0.02) between each chunk.

        logger.debug("Sent %d µ-law bytes for call %s", len(mulaw_bytes), session.call_sid)

    except Exception as exc:
        logger.exception("TTS send failed for %s: %s", session.call_sid, exc)
    finally:
        session.is_speaking = False