# MedBuddy Backend

## Run

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
ASR_MODE=mock .venv/bin/uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Set `OPENAI_API_KEY` to enable OpenAI chat, Mandarin STT fallback, and TTS.

## ASR modes

- `ASR_MODE=mock`: no GPU/API needed; returns a deterministic medication check-in transcript.
- `ASR_MODE=openai`: uses OpenAI transcription with `language="zh"`.
- `ASR_MODE=breeze`: uses `MediaTek-Research/Breeze-ASR-26-ct2` via `faster-whisper`, `device="cuda"`, `compute_type="float16"`.
