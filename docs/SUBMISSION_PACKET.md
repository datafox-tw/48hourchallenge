# MedBuddy Submission Packet

## Reply Template

Demo video (2-5 min, core workflow):
TODO: paste Loom/Drive link here.

PRD:
TODO: paste Google Doc link or attach/export `docs/PRD.md`.

TDD:
TODO: paste Google Doc link or attach/export `docs/TDD.md`.

Prototype:
TODO: paste deployed app link or note local/SSH instructions.

Source code:
TODO: paste GitHub repo link or attach zip snapshot.

Access notes / credentials:
Demo password for all accounts: `demo123`

- Patient: `patient / demo123`
- Western doctor: `doctor / demo123`
- TCM doctor: `tcm / demo123`
- Caregiver: `caregiver / demo123`
- Second demo patient: `lin / demo123`

Local run:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cp .env.example .env
.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Health check:

```text
http://127.0.0.1:8000/api/health
```

What I personally built:
- Full working FastAPI + React prototype for MedBuddy.
- Patient experience with chat, voice recording, Mandarin/Taigi input mode, medication reminders, medication check-ins, demo timestamp logging, and medication comprehension cards.
- Voice pipeline with low-latency Mandarin/Taigi-oriented STT/TTS cascade:
  - Mandarin profile: OpenAI STT -> Breeze/faster-whisper -> mock fallback.
  - Taigi profile: Breeze/faster-whisper using `shooding/taiwan-breeze-asr-26` -> OpenAI STT -> mock fallback.
  - OpenAI TTS -> browser speech synthesis fallback.
- RAG-grounded patient answers from doctor orders and trusted health education sample, with visible source chips in the UI.
- Conservative medication-safety guardrail: drug interaction, diagnosis, and new-medical-advice questions are refused rather than hallucinated.
- Medication comprehension workflow: each medication/care task shows purpose, timing, and what to log.
- Doctor dashboard with patient list, visit record entry, medication workspace, recent interaction logs, medication check-ins, and doctor-ready summaries.
- Scoped summaries for multi-doctor care: western doctor and TCM doctor see different primary/secondary context.
- Caregiver dashboard with adherence, follow-up, flagged issue overview, doctor orders, medication reminders, and check-ins, without exposing raw patient chat logs.
- Demo utilities for rehearsal: manual voice timestamp control and doctor-side test deletion for single interaction logs.
- Access policy improvements for patient/doctor/caregiver routes and doctor visit creation.

What I reused:
- FastAPI, SQLAlchemy, SQLite, Pydantic, React, Vite, lucide-react, react-markdown.
- OpenAI APIs for optional chat, Mandarin STT, and TTS.
- faster-whisper/CTranslate2 interface for Breeze ASR.
- `MediaTek-Research/Breeze-ASR-26-ct2` as the default Breeze ASR model option.
- `shooding/taiwan-breeze-asr-26` as the Taigi/Hokkien CTranslate2/faster-whisper ASR option.
- A small local trusted health education sample inspired by `FreedomIntelligence/huatuo_encyclopedia_qa` for RAG demonstration.
- AI coding assistance for implementation iteration, debugging, and documentation drafting.

What broke and how I debugged it:
- SSH tunneling: local ports `8000` and `5173` were already used by the local development app, so I used local tunnel ports `18000` and `15173` to reach server ports `8000` and `5173`.
- Backend root route: opening `/` returned 404 because the FastAPI app only exposes API routes; confirmed health through `/api/health`.
- Test environment: the Codex sandbox lacked `npm`, so frontend build had to be run on the SSH server. Python dependencies were installed into `.venv`.
- FastAPI `TestClient` hung inside the Codex sandbox after dependency installation. I verified critical endpoint behavior through direct endpoint/service calls and browser/Uvicorn manual testing.
- Python version mismatch: initial code used `datetime.UTC`, which is Python 3.11+. The server environment used Python 3.10, so I changed it to `timezone.utc`.
- ASR provider fallback: Breeze can fail due to CUDA/model/download setup. I made STT provider source visible in the UI and implemented cascade fallback to OpenAI or mock so the demo remains usable.
- RAG quality: initial retrieval only used latest doctor orders and did not clearly demonstrate source grounding. I expanded retrieval across all visit records, added scoring, limited top sources, expanded health education samples, and rendered source chips.
- Demo data cleanup: repeated visit entry created duplicate Amlodipine/medicine rows, so I cleaned the local DB and added frontend medication deduplication for display.

## Suggested Email Text

Hi,

Thanks again for the MedBuddy build challenge. Below are my submission links and access notes.

Demo video:
TODO

PRD:
TODO

TDD:
TODO

Prototype:
TODO

Source code:
TODO

Access notes:
All demo passwords are `demo123`.

- Patient: `patient`
- Western doctor: `doctor`
- TCM doctor: `tcm`
- Caregiver: `caregiver`

Briefly, MedBuddy is a working FastAPI/React prototype for conversational medication management. It includes medication comprehension cards, Mandarin/Taigi voice input, RAG-grounded answers with visible sources, conservative medication safety refusal, doctor-ready scoped summaries, and a caregiver view that intentionally excludes raw private chat transcripts.

Best,
Yu-Chi
