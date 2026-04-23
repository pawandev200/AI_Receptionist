"""
Deepgram streaming STT service.

Root cause of '_socket' errors:
  deepgram-sdk starts a background thread that connects the WebSocket.
  start() returns immediately — before the thread has set _socket.
  Sending audio during that window causes the '_socket' AttributeError.

Fix:
  Register an Open event handler that sets a threading.Event.
  In start(), block up to 5s waiting for that event.
  In send(), guard on _ready.is_set() so no audio is forwarded until
  the connection is confirmed open.
"""
import asyncio
import logging
import threading
from typing import Callable

from deepgram import (
    DeepgramClient,
    LiveTranscriptionEvents,
    LiveOptions,
)

from app.config import settings

logger = logging.getLogger(__name__)


class DeepgramStream:
    """One instance per active call."""

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        on_transcript: Callable[[str], None],
        on_speech_started: Callable[[], None] | None = None,
    ):
        self._loop = loop
        self._on_transcript = on_transcript
        self._on_speech_started = on_speech_started
        self._client = DeepgramClient(settings.DEEPGRAM_API_KEY)
        self._connection = None
        # Set when Deepgram fires the Open event — guards send()
        self._ready = threading.Event()

    def start(self) -> bool:
        """Open connection to Deepgram. Blocks until Open event or timeout."""
        try:
            self._connection = self._client.listen.live.v("1")

            # Register Open FIRST so we never miss it
            self._connection.on(
                LiveTranscriptionEvents.Open, self._handle_open
            )
            self._connection.on(
                LiveTranscriptionEvents.Transcript, self._handle_transcript
            )
            self._connection.on(
                LiveTranscriptionEvents.SpeechStarted, self._handle_speech_started
            )
            self._connection.on(
                LiveTranscriptionEvents.Error, self._handle_error
            )
            self._connection.on(
                LiveTranscriptionEvents.Close, self._handle_close
            )

            options = LiveOptions(
                model="nova-2",
                language="en-US",
                encoding="mulaw",       # Twilio sends µ-law 8kHz — no transcoding
                sample_rate=8000,
                channels=1,
                endpointing=400,        # ms of silence → fires is_final
                interim_results=True,
                utterance_end_ms="1000",
                vad_events=True,        # fires SpeechStarted for barge-in
                smart_format=True,
            )

            started = self._connection.start(options)
            if not started:
                logger.error("Deepgram connection failed to start (start() returned False)")
                return False

            # Wait up to 5 seconds for the Open event
            if not self._ready.wait(timeout=5.0):
                logger.error("Deepgram connection timed out waiting for Open event")
                return False

            logger.info("Deepgram connection ready (Open event received)")
            return True

        except Exception as exc:
            logger.exception("Failed to start Deepgram: %s", exc)
            return False

    def send(self, audio_bytes: bytes) -> None:
        """Forward raw µ-law bytes from Twilio to Deepgram."""
        if not self._ready.is_set():
            return  # Drop audio until connection is confirmed open
        if self._connection:
            try:
                self._connection.send(audio_bytes)
            except Exception as exc:
                logger.debug("Deepgram send error: %s", exc)

    def finish(self) -> None:
        """Gracefully close the Deepgram connection."""
        if self._connection:
            try:
                self._connection.finish()
            except Exception:
                pass
            self._connection = None
        self._ready.clear()

    # ─── Deepgram callbacks (run in Deepgram's thread) ────────────────────────

    def _handle_open(self, _connection, open_event, **_kwargs):
        logger.info("Deepgram WebSocket opened: %s", open_event)
        self._ready.set()

    def _handle_transcript(self, _connection, result, **_kwargs):
        try:
            alt = result.channel.alternatives[0]
            transcript = alt.transcript.strip()
            if transcript and result.is_final:
                logger.debug("Final transcript: %r", transcript)
                self._loop.call_soon_threadsafe(self._on_transcript, transcript)
        except Exception as exc:
            logger.debug("Transcript parse error: %s", exc)

    def _handle_speech_started(self, _connection, speech_started, **_kwargs):
        if self._on_speech_started:
            logger.debug("Speech started (barge-in trigger)")
            self._loop.call_soon_threadsafe(self._on_speech_started)

    def _handle_close(self, _connection, close_event, **_kwargs):
        logger.info("Deepgram connection closed: %s", close_event)
        self._ready.clear()

    def _handle_error(self, _connection, error, **_kwargs):
        logger.warning("Deepgram error: %s", error)
