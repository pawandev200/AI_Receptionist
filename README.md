# AI Receptionist — Voice AI Platform for Dental Clinics

> Real-time Voice AI system that answers dental clinic phone calls 24/7. Handles appointment booking, FAQs, emergencies, and patient intake through natural phone conversation — under 500ms response latency.

---

## What It Does
 
A patient calls the clinic's Twilio phone number. The AI answers, greets them, understands what they need, and responds — all through real speech, not IVR menus. Works for both US callers and Indian callers (via international dial to the US number).
 
**Handled automatically:**
- Appointment booking (collects name, preferred time, reason)
- Business hours, address, insurance questions
- Emergency detection and staff escalation
- Post-call SMS confirmation to the patient
- All call data saved to dashboard with full transcript

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          TELEPHONY LAYER                            │
│   +91 India / +1 US ──► Twilio PSTN ──► Media Streams WebSocket     │
└──────────────────────────┬──────────────────────────────────────────┘
                           │  µ-law 8kHz audio chunks (bidirectional)
┌──────────────────────────▼──────────────────────────────────────────┐
│                    FastAPI WebSocket Handler                        │
│   /ws/media/{call_sid}  ──  One isolated async context per call     │
└──────┬───────────────────────────────────────────────┬──────────────┘
       │ raw audio bytes                               │ TTS audio bytes
┌──────▼────────────┐                    ┌─────────────▼──────────────┐
│  Deepgram Nova-2  │                    │    Cartesia Sonic-2 TTS    │
│  Streaming STT    │                    │    PCM → µ-law → Twilio    │
│  ~130ms latency   │                    │    ~40–90ms latency        │
└──────┬────────────┘                    └─────────────▲──────────────┘
       │ transcript text                               │ response text
┌──────▼────────────────────────────────────────────────────────────┐
│                        CALL CONTROLLER                            │
│   In-memory session registry │ Per-call isolated state            │
│                                                                   │
│   ┌──────────────────┐    ┌────────────────────────────────────┐  │
│   │  Intent Router   │    │      Receptionist Agent            │  │
│   │  (deterministic) │    │  Groq LLM · 80 token cap           │  │
│   │  0ms / 0 cost    │    │  8-turn history · ~200ms           │  │
│   └──────────────────┘    └────────────────────────────────────┘  │
└───────────────────────────────────┬───────────────────────────────┘
                                    │
┌───────────────────────────────────▼───────────────────────────────┐
│     PostgreSQL (Supabase) + BackgroundTasks (SMS via Twilio)      │
│        calls · patients · appointments · clinics                  │
└───────────────────────────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼───────────────────────────────┐
│              React + TypeScript + Material UI Dashboard           │
│         Overview · Call History · Live Monitor · Clinic Config    │
└───────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology | Cost |
|---|---|---|
| Backend | Python / FastAPI (async) | Free |
| Telephony | Twilio | $15 trial |
| STT | Deepgram Nova-2 | $200 free credit |
| LLM | Groq llama-3.1-8b-instant | Free tier |
| TTS | Cartesia Sonic-2 | Free trial |
| Database | PostgreSQL via Supabase | Free (500MB) |
| Frontend | React + TypeScript + MUI | Free |

---

## Key Design Decisions
 
**1. Gated LLM** — Keyword intent router fires first. ~60% of calls (hours, location, insurance) never touch the LLM. Zero latency, zero cost for deterministic intents.
 
**2. Isolated async sessions** — Each call gets its own `CallSession` in-memory. No shared state between concurrent calls. 20 concurrent calls = 20 isolated contexts on one thread.
 
**3. `asyncio.to_thread()` for blocking SDK calls** — Deepgram `start()` and Cartesia TTS are synchronous. Running them directly blocks the event loop → Twilio hangs up. `to_thread()` fixes this.
 
**4. Full audio in one WebSocket message** — Twilio Media Streams buffers audio internally. Sending µ-law in small chunks with sleep delays causes audible breaks. One message = clean audio.
 
**5. `threading.Event` for Deepgram ready-gate** — Deepgram's SDK fires `_socket` in a background thread. Sending audio before the socket is ready causes `AttributeError`. A `threading.Event` blocks `start()` until `Open` event fires.
 
**6. NullPool for Supabase session pooler** — pgbouncer manages its own connection pool. SQLAlchemy must not pool on top of it. `NullPool` + `statement_cache_size=0` prevents "prepared statement already exists" errors.

---

## Tradeoffs Documented
 
| Decision | Tradeoff |
|---|---|
| In-process session state | Fast / simple, but single-worker only. Production: Redis |
| BackgroundTasks not Celery | Zero infra overhead. Production: Celery for retry durability |
| Keyword intent router | Cheap/fast but misses paraphrases. Production: embedding classifier |
| 80-token LLM cap | Forces brevity. Trades off complex multi-step answers |
| Polling dashboard (3s) | Simple over SSE/WebSocket. Acceptable 3s lag for demo |
 
---

## Project Structure

```
AI_Receptionist/
├── backend/
│   ├── .env                      ← fill in your API keys
│   ├── .env.example              ← template
│   ├── requirements.txt
│   └── app/
│       ├── main.py               ← FastAPI app + lifespan + DB seeder
│       ├── config.py             ← All settings (pydantic-settings)
│       ├── database.py           ← Async SQLAlchemy engine
│       ├── models/db_models.py   ← ORM: Clinic, Patient, Call, Appointment
│       ├── schemas/schemas.py    ← Pydantic response models
│       ├── core/
│       │   ├── voice_pipeline.py ← STT→LLM→TTS loop + barge-in
│       │   ├── call_controller.py← In-memory session registry
│       │   └── intent_router.py  ← Deterministic keyword classifier
│       ├── agents/
│       │   └── receptionist.py   ← AI agent + system prompt, data extraction
│       ├── services/
│       │   ├── deepgram_svc.py   ← Streaming STT + thread→asyncio bridge
│       │   ├── cartesia_svc.py   ← TTS → PCM → µ-law
│       │   ├── llm_svc.py        ← Groq async completions, 80-token cap
│       │   └── twilio_svc.py     ← TwiML + SMS (US + India aware)
│       └── api/
│           ├── webhooks.py       ← Twilio WebSocket + inbound webhook
│           └── dashboard.py      ← REST API for dashboard
│
└── frontend/
    ├── .env                      ← fill in API URL + key
    ├── .env.example              ← template
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx               ← Router + MUI ThemeProvider
        ├── components/Layout.tsx ← Responsive sidebar navigation
        ├── hooks/useData.ts      ← Data fetching hooks
        ├── lib/api.ts            ← Axios client
        ├── types/index.ts        ← TypeScript interfaces
        └── pages/
            ├── Overview.tsx      ← Stats + active calls
            ├── CallHistory.tsx   ← Table + transcript drawer
            ├── LiveMonitor.tsx   ← Polling active calls
            └── ClinicConfig.tsx  ← Edit clinic data + FAQs
```

---

## Running Locally
 
```bash
# Terminal 1 — expose local server
ngrok http 8000
# Copy HTTPS URL → set BASE_URL in backend/.env
# Set this URL in Twilio → Phone Numbers → webhook
 
# Terminal 2 — backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
 
# Terminal 3 — frontend
cd frontend
npm install && npm run dev
```
 
Dashboard: http://localhost:5173 | API docs: http://localhost:8000/docs

See **SETUP.md** for the complete step-by-step guide with API key acquisition.

---

## Environment Variables
 
```env
BASE_URL=https://your-ngrok-url.ngrok-free.app
DATABASE_URL=postgresql+asyncpg://postgres:pass@db.xxx.supabase.co:5432/postgres
TWILIO_ACCOUNT_SID=ACxxx
TWILIO_AUTH_TOKEN=xxx
TWILIO_PHONE_NUMBER=+1XXXXXXXXXX
DEEPGRAM_API_KEY=xxx
CARTESIA_API_KEY=sk-xxx
CARTESIA_VOICE_ID=a0e99841-438c-4a64-b679-ae501e7d6091
CARTESIA_MODEL_ID=sonic-2
GROQ_API_KEY=gsk_xxx
LLM_MODEL=llama-3.1-8b-instant
API_KEY=your-dashboard-key
```
---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/webhook/inbound` | Twilio inbound call webhook |
| WS | `/ws/media/{call_sid}` | Bidirectional audio stream |
| POST | `/webhook/status` | Call status updates |
| GET | `/api/calls` | List calls (paginated) |
| GET | `/api/calls/{id}` | Single call + transcript |
| GET | `/api/calls/live/active` | Active calls (live) |
| GET | `/api/clinic` | Get clinic config |
| PATCH | `/api/clinic` | Update clinic config |
| GET | `/api/stats` | Dashboard stats |
| GET | `/api/health` | Health check |

All `/api/*` routes require header: `X-API-Key: <your API_KEY>`
