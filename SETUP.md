# Local Setup Guide — AI Receptionist

Complete step-by-step guide. Follow in order.

---

## Prerequisites

- Python 3.11 or 3.12
- Node.js 20+
- A phone to make test calls (Indian or US number both work)

---

## Step 1 — Get All API Keys

### 1.1 Twilio — handles Indian + US calling ($15 free trial)

1. Sign up at https://www.twilio.com/try-twilio
2. **Verify your phone number** (your Indian number +91XXXXXXXXXX works fine)
3. After login → Console Dashboard → copy **Account SID** and **Auth Token**
4. Get a US phone number:
   - Phone Numbers → Manage → Buy a Number
   - Search for a US local number (not toll-free — cheaper)
   - Click Buy (trial credit covers this)
   - Copy the number in format: `+15125550100`
5. **Webhook config** — do this AFTER you have your ngrok URL (Step 4):
   - Phone Numbers → Manage → Active Numbers → click your number
   - Voice Configuration:
     - "A call comes in" → Webhook → `https://YOUR_NGROK.ngrok-free.app/webhook/inbound`
     - "Call Status Changes" → `https://YOUR_NGROK.ngrok-free.app/webhook/status`
   - Save

**Calling from India:** Dial `+1-XXX-XXX-XXXX` from your phone.
For free testing: use Google Voice app or WhatsApp call to the US number.

**Trial account limit:** You can only call FROM your verified number. Upgrade ($20 min) to call from any number — needed so the US recruiter can also call.

---

### 1.2 Deepgram — Speech-to-Text ($200 free credit)

1. Sign up at https://console.deepgram.com (GitHub login works)
2. You get **$200 credit** automatically on signup
3. API Keys → Create a New API Key → name it `ai-receptionist`
4. Copy the key — shown only once

---

### 1.3 Cartesia — Text-to-Speech (free trial credits)

1. Sign up at https://play.cartesia.ai
2. Settings (top right) → API Keys → Create API Key
3. Copy the key (starts with `sk-`)
4. Pick a voice:
   - Go to https://play.cartesia.ai/voices
   - Preview voices → pick one that sounds professional
   - Click the voice → copy the **Voice ID** (UUID like `a0e99841-...`)
   - Default voice ID in .env: `a0e99841-438c-4a64-b679-ae501e7d6091` (Barbershop Man)

---

### 1.4 Groq — LLM (LLaMA 3)

1. Sign up at https://console.groq.com
2. API Keys → Create Key → copy it (starts with gsk_)
3. No payment required for basic usage (free tier available)

---

### 1.5 Supabase — PostgreSQL database (500MB free)

1. Sign up at https://supabase.com (GitHub login)
2. New Project → pick a region → set a strong password → **save the password**
3. Wait ~2 minutes for provisioning
4. Project Settings → Database → Connection String → URI tab
5. Copy the URI — looks like:
   ```
   postgresql://postgres:PASSWORD@db.XXXX.supabase.co:5432/postgres
   ```
6. Change `postgresql://` to `postgresql+asyncpg://` for async driver:
   ```
   postgresql+asyncpg://postgres:PASSWORD@db.XXXX.supabase.co:5432/postgres
   ```

---

## Step 2 — Install ngrok

ngrok gives your local server a public HTTPS URL that Twilio can reach.

```bash
# macOS
brew install ngrok

# Other: download from https://ngrok.com/download
```

Sign up free at https://ngrok.com, then authenticate:
```bash
ngrok config add-authtoken YOUR_NGROK_AUTH_TOKEN
```

---

## Step 3 — Backend Setup

```bash
cd AI_Receptionist/backend
```

### Create virtual environment
```bash
# macOS / Linux
python -m venv .venv
source .venv/bin/activate

# Windows
python -m venv .venv
.venv\Scripts\activate
```

### Install dependencies
```bash
pip install -r requirements.txt
```

### Fill in .env
Open `AI_Receptionist/backend/.env` and replace every placeholder:

```env
APP_ENV=development
DEBUG=true
API_KEY=my-secret-dashboard-key      ← pick any string

BASE_URL=https://PLACEHOLDER          ← update after ngrok (Step 5)

DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PASSWORD@db.YOUR_PROJECT.supabase.co:5432/postgres

TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_PHONE_NUMBER=+1XXXXXXXXXX

DEEPGRAM_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

CARTESIA_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
CARTESIA_VOICE_ID=a0e99841-438c-4a64-b679-ae501e7d6091
CARTESIA_MODEL_ID=sonic-2

GROQ_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

DEFAULT_CLINIC_NAME=Sunshine Dental
DEFAULT_CLINIC_PHONE=+10000000000     ← your Twilio number
DEFAULT_BUSINESS_HOURS=Monday-Friday 8am-6pm, Saturday 9am-2pm
DEFAULT_ADDRESS=123 Main Street, Austin TX 78701
DEFAULT_ACCEPTED_INSURANCE=Delta Dental, Cigna, Aetna, BlueCross BlueShield, MetLife
```

---

## Step 4 — Frontend Setup

```bash
cd AI_Receptionist/frontend
npm install
```

Open `AI_Receptionist/frontend/.env`:
```env
VITE_API_BASE_URL=http://localhost:8000
VITE_API_KEY=my-secret-dashboard-key   ← same as API_KEY in backend .env
```

---

## Step 5 — Start Everything

You need **3 terminals** open simultaneously:

### Terminal 1 — ngrok
```bash
ngrok http 8000
```
Copy the HTTPS forwarding URL (e.g. `https://abc123.ngrok-free.app`)

Now update `backend/.env`:
```env
BASE_URL=https://abc123.ngrok-free.app
```

### Terminal 2 — Backend
```bash
cd AI_Receptionist/backend
python -m venv .venv
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Expected output:
```
INFO  Starting AI Receptionist backend (env=development)
INFO  Default clinic seeded: Sunshine Dental
INFO  Startup complete — waiting for calls
INFO  Uvicorn running on http://0.0.0.0:8000
```

### Terminal 3 — Frontend
```bash
cd AI_Receptionist/frontend
npm run dev
```

---

## Step 6 — Configure Twilio Webhooks

Now that you have your ngrok URL, go to Twilio:
1. Phone Numbers → Manage → Active Numbers → click your number
2. Voice Configuration:
   - **A call comes in** → Webhook → `https://abc123.ngrok-free.app/webhook/inbound`
   - **Call Status Changes** → `https://abc123.ngrok-free.app/webhook/status`
3. Save

---

## Step 7 — Test It

**Verify backend is healthy:**
```bash
curl -H "X-API-Key: my-secret-dashboard-key" http://localhost:8000/api/health
# → {"status":"ok","active_calls":0}
```

**Open dashboard:** http://localhost:5173

**Make a test call:**
- US: dial your Twilio number directly
- India: dial `+1XXXXXXXXXX` (your Twilio number with country code)
- Free from India: use Google Voice app or WhatsApp call

**What you should hear:**
> "Thank you for calling Sunshine Dental. Good morning! I'm your AI receptionist. How can I help you today?"

**Try these:**
- "What are your hours?" → instant deterministic response
- "Do you accept Delta Dental?" → instant
- "I need to book an appointment" → multi-turn LLM flow
- "This is a dental emergency" → escalation

**After the call:** check http://localhost:5173/calls — transcript should appear.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| AI doesn't answer | Check ngrok is running + Twilio webhook URL matches ngrok URL |
| Hear nothing on call | Check Cartesia API key + voice ID |
| Speech not recognized | Check Deepgram API key; check logs for "Deepgram connection opened" |
| DB error on startup | Check DATABASE_URL has `+asyncpg://` prefix; check Supabase isn't paused |
| Dashboard 401 error | VITE_API_KEY must match API_KEY in backend .env |
| Supabase paused | Free projects pause after 7 days — go to Supabase dashboard → Resume |
| ngrok URL changed | Update BASE_URL in backend .env + Twilio webhook URL each time you restart ngrok |

** Important:** Free ngrok generates a new URL every restart. Update both `BASE_URL` in `.env` AND Twilio webhook config each time you restart ngrok. Use the paid ngrok plan ($8/month) for a stable URL.

---
