# MedBuddy Deployment Guide

Recommended deployment for the challenge:

- Backend: Render Web Service or Railway service
- Frontend: Vercel static Vite app
- Mode: `ASR_MODE=mock` for the most reliable public prototype link

The deployed prototype does not need GPU or OpenAI API key to demonstrate the core workflow. Mock voice mode still exercises the full voice endpoint, transcript display, RAG answer flow, medication logging, doctor summaries, and caregiver view.

## Backend On Render

Create a new Render Web Service from the GitHub repo.

Settings:

- Root directory: repo root
- Runtime: Python
- Build command:

```bash
python -m pip install -r backend/requirements.txt
```

- Start command:

```bash
ASR_MODE=mock TTS_MODE=cascade uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port $PORT
```

Environment variables:

```env
ASR_MODE=mock
TTS_MODE=cascade
OPENAI_API_KEY=
DATABASE_URL=sqlite:///./medbuddy.db
CORS_ORIGINS=["https://YOUR-VERCEL-APP.vercel.app","http://localhost:5173","http://127.0.0.1:5173"]
```

After deploy, verify:

```text
https://YOUR-RENDER-BACKEND.onrender.com/api/health
```

Expected:

```json
{"status":"ok","asr_mode":"mock"}
```

## Frontend On Vercel

Create a new Vercel project from the same GitHub repo.

Settings:

- Framework preset: Vite
- Root directory: `frontend`
- Build command:

```bash
npm run build
```

- Output directory:

```text
dist
```

Environment variable:

```env
VITE_API_BASE_URL=https://YOUR-RENDER-BACKEND.onrender.com
```

Redeploy after setting the environment variable.

## Demo Accounts

All passwords:

```text
demo123
```

- Patient: `patient`
- Western doctor: `doctor`
- TCM doctor: `tcm`
- Caregiver: `caregiver`

## Common Issues

Backend `/` returns 404:
- This is expected. Use `/api/health`.

Frontend login fails:
- Check Vercel `VITE_API_BASE_URL`.
- Check backend `CORS_ORIGINS` includes the exact Vercel URL.
- Check backend `/api/health` is reachable.

Render free tier sleeps:
- First request may be slow. Open `/api/health` once before demo.

Voice does not use real ASR:
- Public deployment should default to `ASR_MODE=mock` for reliability.
- CUDA/Breeze ASR should be shown locally or on a GPU server, not Render/Vercel free tier.

SQLite resets:
- Render ephemeral filesystem may reset demo DB on redeploy/restart. This is acceptable for demo; backend seeds data on startup.
