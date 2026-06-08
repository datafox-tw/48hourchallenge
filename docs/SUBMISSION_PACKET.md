# MedBuddy Submission Packet

## Final Email Draft To Mike

Hi Mike,

Thanks again for sharing the MedBuddy build challenge. Below are my submission links, access notes, and a short implementation summary.

Demo video (2-5 min, core workflow):
TODO: paste Loom / Google Drive / video link here

PRD:
TODO: paste Google Docs link or attach/export `docs/PRD.md`

TDD:
TODO: paste Google Docs link or attach/export `docs/TDD.md`

Prototype:
TODO: paste deployed prototype link here

Source code:
TODO: paste GitHub repo link here

Access notes / credentials:
All demo passwords are `demo123`.

- Patient: `patient / demo123`
- Western doctor: `doctor / demo123`
- TCM doctor: `tcm / demo123`
- Caregiver: `caregiver / demo123`
- Second demo patient: `lin / demo123`

Recommended reviewer flow:

1. Log in as `patient` to see medication comprehension cards, chat, voice input, Mandarin/Taigi voice mode selection, RAG source chips, medication check-ins, and safety guardrails.
2. Log in as `doctor` to see patient logs, medication check-ins, medication workspace, and doctor-ready scoped summaries.
3. Log in as `tcm` to see the same patient from a different clinician scope, where sleep/body-state context becomes primary and western medication context becomes secondary.
4. Log in as `caregiver` to see adherence, follow-up, flagged issue summaries, doctor orders, and medication reminders without exposing the full private patient chat transcript.

Local run instructions:

```bash
git clone https://github.com/datafox-tw/48hourchallenge.git
cd 48hourchallenge
cp .env.example .env
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
ASR_MODE=mock .venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

```text
http://127.0.0.1:5173/
```

Backend health check:

```text
http://127.0.0.1:8000/api/health
```

The default local reviewer setup does not require an OpenAI API key or GPU. `ASR_MODE=mock` keeps the voice workflow deterministic while still exercising the voice endpoint, transcript display, RAG response flow, medication logging, summaries, and caregiver view.

What I personally built:

- A working FastAPI + React prototype for MedBuddy, focused on conversational medication management for older adults.
- A patient-facing experience with chat, voice recording, Mandarin/Taigi input selection, medication reminders, medication check-ins, demo timestamp logging, and medication comprehension cards.
- Medication comprehension cards that show purpose, timing, and what to log, so the product is more than a reminder app.
- A voice pipeline with Mandarin/Taigi-oriented STT/TTS cascade:
  - Mandarin profile: OpenAI STT -> Breeze/faster-whisper -> mock fallback.
  - Taigi profile: Breeze/faster-whisper using `shooding/taiwan-breeze-asr-26` -> OpenAI STT -> mock fallback.
  - TTS: OpenAI TTS -> browser speech synthesis fallback.
- RAG-grounded patient answers from doctor orders and a trusted health education sample, with visible source chips in the UI.
- A conservative medication-safety guardrail: drug interaction, diagnosis, and new-medical-advice questions are refused instead of hallucinated.
- Structured logging through chat, voice, and medication check-ins.
- A doctor dashboard with patient list, visit record entry, medication workspace, recent interaction logs, medication check-ins, and doctor-ready summaries.
- Doctor-ready summaries that separate primary scope for the requesting doctor from secondary context from other doctors.
- A multi-doctor demo path: one western/family medicine doctor and one TCM doctor caring for the same patient.
- A caregiver dashboard with adherence overview, follow-up overview, flagged issue overview, doctor orders, medication reminders, and check-ins, while intentionally excluding raw private patient chat logs.
- Demo/rehearsal utilities: manual voice timestamp control to simulate multi-day conversations and a doctor-side test delete action for individual interaction logs.
- Access-policy improvements for patient/doctor/caregiver routes and doctor visit creation.
- PRD, TDD, demo examples, deployment guide, and reviewer quickstart documentation.

What I reused:

- FastAPI, SQLAlchemy, SQLite, Pydantic, React, Vite, lucide-react, and react-markdown.
- OpenAI APIs for optional chat, Mandarin transcription, and TTS.
- faster-whisper/CTranslate2 interface for Breeze ASR.
- `MediaTek-Research/Breeze-ASR-26-ct2` as the default Breeze ASR model option.
- `shooding/taiwan-breeze-asr-26` as the Taigi/Hokkien CTranslate2/faster-whisper ASR option.
- A small local trusted health education sample inspired by `FreedomIntelligence/huatuo_encyclopedia_qa` for RAG demonstration.
- AI coding assistance for implementation iteration, debugging, and documentation drafting.

What broke and how I debugged it:

- SSH tunneling: my local ports `8000` and `5173` were already used by the local development app, so I used local tunnel ports `18000` and `15173` to reach server ports `8000` and `5173`.
- Backend root route: opening `/` returned 404 because the FastAPI app only exposes API routes; I confirmed backend health through `/api/health`.
- Python version mismatch: initial code used `datetime.UTC`, which is Python 3.11+. The server used Python 3.10, so I changed it to `timezone.utc`.
- Test environment: the Codex sandbox lacked `npm`, so frontend build had to be run on the SSH server. Python dependencies were installed into `.venv`.
- FastAPI `TestClient` hung inside the Codex sandbox after dependency installation. I verified critical endpoint behavior through direct endpoint/service calls and browser/Uvicorn manual testing.
- ASR provider fallback: Breeze can fail due to CUDA/model/download setup. I made STT provider source visible in the UI and implemented cascade fallback to OpenAI or mock so the demo remains usable.
- RAG quality: initial retrieval only used latest doctor orders and did not clearly demonstrate source grounding. I expanded retrieval across all visit records, added scoring, limited top sources, expanded health education samples, and rendered source chips.
- Demo data cleanup: repeated visit entry created duplicate Amlodipine/medicine rows, so I cleaned the local DB and added frontend medication deduplication for display.
- Deployment readiness: the frontend originally assumed same-origin `/api` routes via Vite proxy. I added `VITE_API_BASE_URL` support and a deployment guide for Vercel frontend + Render/Railway backend.

Best,
Yu-Chi

## Link Checklist

Before sending, replace these TODOs:

- TODO: Demo video link
- TODO: PRD link
- TODO: TDD link
- TODO: Prototype link
- TODO: Source code link

Recommended source code link:

```text
https://github.com/datafox-tw/48hourchallenge
```

Recommended docs to upload/share:

- `docs/PRD.md`
- `docs/TDD.md`
- `docs/DEPLOYMENT.md`
- `README.md`
