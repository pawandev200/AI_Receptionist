"""
Cartesia TTS service.

Returns full PCM bytes in one call, converts to µ-law.
No streaming iterator — Cartesia.tts.bytes() returns bytes directly.
"""
import asyncio
import audioop
import logging

from cartesia import Cartesia
from app.config import settings

logger = logging.getLogger(__name__)

_OUTPUT_FORMAT = {
    "container": "raw",
    "encoding": "pcm_s16le",
    "sample_rate": 8000,
}

_client = Cartesia(api_key=settings.CARTESIA_API_KEY)


async def text_to_mulaw(text: str) -> bytes:
    """text → µ-law bytes. Runs Cartesia in thread pool (sync SDK)."""

    def _call() -> bytes:
        data = _client.tts.bytes(
            model_id=settings.CARTESIA_MODEL_ID,
            transcript=text,
            voice_id=settings.CARTESIA_VOICE_ID,
            output_format=_OUTPUT_FORMAT,
        )
        return data if isinstance(data, bytes) else b"".join(
            c for c in data if isinstance(c, bytes)
        )

    try:
        pcm = await asyncio.to_thread(_call)
        if not pcm:
            logger.warning("Empty PCM from Cartesia for: %r", text[:40])
            return b""

        mulaw = audioop.lin2ulaw(pcm, 2)
        logger.debug("TTS: %d PCM → %d µ-law bytes", len(pcm), len(mulaw))
        return mulaw

    except Exception as exc:
        logger.exception("Cartesia failed: %s", exc)
        return b""