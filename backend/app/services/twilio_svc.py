"""
Twilio helper service.

International calling note:
  The system uses a US Twilio number (+1). Both US callers and Indian
  callers (+91) can reach it:
  - US callers:     dial normally (local call)
  - Indian callers: dial +1-XXX-XXX-XXXX (international call)
                    or use apps like Google Phone / WhatsApp to avoid
                    international charges from the caller's side.
  Twilio's From number in webhook payloads will be +91XXXXXXXXXX for
  Indian callers — all downstream code handles this transparently.
"""
import logging

from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Connect, Stream

from app.config import settings

logger = logging.getLogger(__name__)

_client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


def build_stream_twiml(call_sid: str) -> str:
    """
    Return TwiML that opens a bidirectional Media Stream WebSocket.
    Works identically for US (+1) and Indian (+91) callers — Twilio
    handles the international leg transparently.
    """
    response = VoiceResponse()
    connect  = Connect()
    stream   = Stream(
        url=f"{settings.BASE_URL.replace('http', 'ws')}/ws/media/{call_sid}"
    )
    stream.parameter(name="clinicId", value="default")
    connect.append(stream)
    response.append(connect)
    return str(response)


def send_sms(to: str, body: str) -> bool:
    """
    Send SMS. Works to US (+1) numbers.
    Note: Twilio trial accounts cannot send SMS to Indian (+91) numbers
    without upgrading. For demo: the SMS will attempt and log any failure.
    """
    try:
        msg = _client.messages.create(
            to=to,
            from_=settings.TWILIO_PHONE_NUMBER,
            body=body,
        )
        logger.info("SMS sent to %s: SID=%s", to, msg.sid)
        return True
    except Exception as exc:
        logger.warning(
            "SMS to %s failed (Indian numbers need upgraded Twilio account): %s",
            to, exc
        )
        return False


def get_call_duration(call_sid: str) -> int | None:
    try:
        call = _client.calls(call_sid).fetch()
        return int(call.duration or 0)
    except Exception:
        return None
