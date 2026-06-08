# MedBuddy TDD

## Architecture

MedBuddy is a FastAPI + SQLite + React/Vite prototype.

Backend:
- FastAPI for API routes.
- SQLAlchemy + SQLite for demo persistence.
- Pydantic schemas for request/response contracts.
- Service modules for auth policy, patient agent logic, RAG retrieval, ASR, TTS, and doctor summary generation.

Frontend:
- React/Vite single-page app.
- Role-based UI for patient, doctor, and caregiver accounts.
- Browser `MediaRecorder` for voice capture.
- Browser speech synthesis fallback when backend TTS is unavailable.

Core files:
- `backend/app/main.py`: API routes and orchestration.
- `backend/app/models.py`: SQLite data model.
- `backend/app/services/agent.py`: patient chat agent, guardrails, RAG answer assembly.
- `backend/app/services/rag.py`: doctor-order and health-education retrieval.
- `backend/app/services/asr.py`: STT provider selection and cascade.
- `backend/app/services/tts.py`: TTS provider selection and fallback.
- `backend/app/services/summary.py`: doctor-ready summary generation.
- `frontend/src/main.jsx`: patient, doctor, and caregiver UI.

## Model And System Choices

Patient conversation:
- OpenAI chat is used when an API key is present.
- Local deterministic fallback is used for demo reliability.
- Answers are constrained to retrieved context for medical/care questions.

RAG:
- Sources are doctor orders from visit records and a small trusted health education sample inspired by Huatuo encyclopedia QA.
- Retrieval scores doctor orders and health snippets against the patient's question.
- The UI shows source chips so the reviewer can see why a response was given.

Voice:
- Mandarin mode defaults to OpenAI STT first, then Breeze, then mock fallback.
- Taigi mode defaults to Breeze/faster-whisper first using `shooding/taiwan-breeze-asr-26`, then OpenAI, then mock fallback.
- Breeze uses CTranslate2/faster-whisper and can run on CUDA with float16.
- TTS uses OpenAI TTS if available and browser speech synthesis fallback otherwise.

Safety:
- Questions involving drug interactions, diagnosis, or new medical advice are refused.
- The system is a prototype and explicitly not a medical device.
- Real drug interaction checking is represented by a conservative refusal guardrail rather than a clinical checker.

## Data Flow

Patient chat:
1. Frontend sends `POST /api/patient/chat`.
2. Backend checks patient access policy.
3. Guardrail checks run first.
4. If care-related, RAG retrieves relevant doctor orders and health education snippets.
5. Agent returns a grounded answer and source list.
6. Backend stores an interaction log.
7. Frontend renders the answer with source chips.

Patient voice:
1. Frontend records audio with `MediaRecorder`.
2. User selects Mandarin or Taigi mode.
3. Frontend sends `POST /api/patient/voice` with audio, `asr_profile`, and optional demo timestamp.
4. Backend transcribes with ASR cascade.
5. Transcript flows into the same patient agent.
6. Backend stores a voice interaction log, optionally using the demo timestamp.
7. TTS cascade produces backend audio or browser fallback.
8. Frontend displays transcript, source chips, and STT/TTS provider status.

Medication logging:
1. Patient checks in on a reminder with status and note.
2. Backend writes `medication_check_ins`.
3. Backend mirrors the event into `interaction_logs`.
4. Doctor and caregiver views can see structured medication status.

Doctor summary:
1. Doctor requests `GET /api/doctor/summary/{patient_id}`.
2. Access policy verifies doctor-patient link.
3. Summary generator collects visits and recent logs.
4. Summary separates primary scope for the requesting doctor from secondary context from other doctors.

Caregiver dashboard:
1. Caregiver requests dashboard by account.
2. Backend returns adherence, follow-up, flagged issues, doctors, orders, reminders, and check-ins.
3. Full raw chat transcript is intentionally excluded.

## Evaluation

Prototype evaluation focuses on:
- Can the patient understand medication purpose/timing/logging?
- Can patient questions be answered from visible sources?
- Are unsafe medical questions refused?
- Can voice input produce structured logs?
- Can doctors review multi-day logs and generate summaries?
- Can caregivers see useful status without raw private chat?

Implemented checks:
- Backend tests cover login/dashboard, access control, medication check-ins, guardrail refusal, chat logging, mock voice mode, scoped summaries, and doctor-only interaction deletion.
- Manual demo checklist covers RAG, Mandarin/Taigi voice modes, demo timestamps, doctor summary, caregiver privacy boundary, and source chips.

Known local test caveat:
- In the Codex sandbox environment, FastAPI `TestClient` hung during full test execution, so endpoint logic was also verified through direct service/endpoint calls. On the development server, the app runs through Uvicorn and browser testing.

## Failure Modes

ASR failure:
- Breeze may fail if CUDA, faster-whisper, ffmpeg, model download, or Hugging Face access is missing.
- Cascade falls back to OpenAI or mock transcript.
- UI displays STT source so the failure is observable.

TTS failure:
- OpenAI TTS may fail if API key or network is unavailable.
- Browser speech synthesis fallback keeps the demo usable.

RAG failure:
- Small sample corpus may miss some questions.
- Fallback response states that MedBuddy can only answer from doctor orders and trusted content.
- Source chips make grounding inspectable.

Medical safety:
- Guardrail currently uses keyword/rule-based refusal.
- It is intentionally conservative but not a validated clinical safety system.

Data/auth:
- Demo auth uses plaintext passwords and `account_id`-based access checks.
- Production would require hashed passwords, sessions/JWT, audit logs, CSRF/CORS hardening, and real RBAC.

## What Would Change With More Time

- Add production auth, audit logs, and migrations.
- Normalize medications into a first-class table instead of JSON in visit records.
- Integrate a validated drug-interaction database rather than only refusing these questions.
- Add clinician-reviewed content ingestion and vector retrieval.
- Add Playwright visual smoke tests and audio pipeline tests.
- Add exportable summary PDFs and caregiver task workflows.
- Add evaluation sets for RAG relevance, refusal correctness, and ASR quality for Mandarin/Taigi elderly speech.
