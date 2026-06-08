# MedBuddy Prototype 使用手冊

MedBuddy 是一個慢性病照護 companion demo，展示病人端聊天/語音、用藥提醒、醫師端病患管理，以及依醫師角色分 scope 的 doctor-ready summary。

此版本是 prototype，不是醫療器材，也不提供診斷、治療建議或藥物交互作用判斷。

## Reviewer Quickstart

This prototype runs locally without an OpenAI API key or GPU. The default `ASR_MODE=mock` path gives deterministic voice transcripts, seeded demo data, RAG/source-chip behavior, medication check-ins, doctor summaries, and caregiver views.

For public prototype deployment, see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). The recommended challenge setup is Render/Railway for FastAPI backend plus Vercel for the Vite frontend.

Prerequisites:

- Python 3.10+
- Node.js 18+ and npm

### 1. Clone and configure

```bash
git clone https://github.com/datafox-tw/48hourchallenge.git
cd 48hourchallenge
cp .env.example .env
```

For the easiest reviewer run, keep `.env` in mock mode:

```bash
ASR_MODE=mock
TTS_MODE=cascade
OPENAI_API_KEY=
DATABASE_URL=sqlite:///./medbuddy.db
```

### 2. Start the backend

From the repo root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
ASR_MODE=mock .venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Expected health check:

```text
http://127.0.0.1:8000/api/health
```

Expected response:

```json
{"status":"ok","asr_mode":"mock"}
```

Note: `http://127.0.0.1:8000/` returns `404` because the backend only exposes API routes. Use `/api/health`.

### 3. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open:

```text
http://127.0.0.1:5173/
```

### 4. Demo accounts

All passwords are:

```text
demo123
```

Recommended walkthrough:

1. Patient: `patient / demo123`
2. Western doctor: `doctor / demo123`
3. TCM doctor: `tcm / demo123`
4. Caregiver: `caregiver / demo123`

### 5. Optional AI/voice configuration

Mock mode is enough to verify the runnable prototype. To enable real OpenAI STT/TTS/chat:

```bash
OPENAI_API_KEY=...
ASR_MODE=cascade
TTS_MODE=cascade
```

To try local Breeze/faster-whisper ASR on a CUDA machine:

```bash
.venv/bin/python -m pip install faster-whisper
ASR_MODE=cascade
BREEZE_DEVICE=cuda
BREEZE_COMPUTE_TYPE=float16
```

Taigi/Hokkien ASR option:

```bash
TAIGI_BREEZE_MODEL_NAME=shooding/taiwan-breeze-asr-26
BREEZE_LANGUAGE=zh
```

If any AI provider fails, the cascade falls back so the demo remains usable.

## 功能總覽

- 病人端單一入口：文字聊天、語音輸入、用藥提醒、服藥回報、備註紀錄。
- 回答來源可視化：照護問答會在聊天泡泡下顯示醫囑或可信衛教資料來源。
- 用藥理解卡：用藥區顯示用途、時間與需要記錄的內容，不只是提醒。
- 醫師端 dashboard：病患清單、病患 metadata、persona、key-value 問診紀錄、整合用藥區、近期互動、用藥回報、summary。
- 多醫師情境：同一位病患可同時被西醫與中醫照護。
- Persona：病人與醫師都有簡短 persona，協助雙方快速理解溝通偏好與照護重點。
- Scoped summary：醫師產生 summary 時，會分成「與目前醫師相關的主要內容」和「其他醫師的次要背景」。
- Safety guardrails：藥物交互作用、診斷、新症狀醫療建議會直接拒絕。
- RAG grounding：照護/衛教回覆只根據醫師醫囑與 mini Huatuo sample。
- Voice pipeline：支援 `mock`、OpenAI transcription、Breeze ASR CUDA，以及 `cascade` fallback 模式。

## 技術棧

- Backend: FastAPI, SQLite, SQLAlchemy, Pydantic
- Frontend: React, Vite, react-markdown, lucide-react
- Optional AI services: OpenAI chat/TTS/STT
- Optional local ASR: `MediaTek-Research/Breeze-ASR-26-ct2` via `faster-whisper`

## Demo 帳號

所有 demo 密碼都是 `demo123`。

| 角色 | 帳號 | 用途 |
| --- | --- | --- |
| 西醫醫師 | `doctor` | 王柏仁醫師，家醫科，高血壓與西醫用藥照護 |
| 中醫醫師 | `tcm` | 林映竹中醫師，中醫內科，睡眠與體質調理 |
| 病人 | `patient` | 陳阿嬤，同時有西醫與中醫照護 |
| 病人 | `lin` | 林先生，糖尿病/血壓追蹤 demo patient |
| 照顧者 | `caregiver` | 陳小美，陳阿嬤的照護觀測者 |

## 快速啟動

### 1. 後端

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
ASR_MODE=mock .venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

後端啟動後會自動建立 SQLite demo DB 和 seed data。

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

開啟：

- `http://127.0.0.1:5173/patient`
- `http://127.0.0.1:5173/doctor`

如果你的 shell 需要指定 nvm Node：

```bash
PATH=/Users/blackwingedkite/.nvm/versions/node/v24.14.0/bin:$PATH npm run dev
```

## 環境變數

複製 `.env.example` 成 `.env`：

```bash
cp .env.example .env
```

可用設定：

```bash
ASR_MODE=mock
ASR_CASCADE_ORDER=breeze,openai,mock
ASR_MANDARIN_CASCADE_ORDER=openai,breeze,mock
ASR_TAIGI_CASCADE_ORDER=breeze,openai,mock
TTS_MODE=cascade
OPENAI_API_KEY=
DATABASE_URL=sqlite:///./medbuddy.db
BREEZE_MODEL_NAME=MediaTek-Research/Breeze-ASR-26-ct2
TAIGI_BREEZE_MODEL_NAME=shooding/taiwan-breeze-asr-26
BREEZE_DEVICE=cuda
BREEZE_COMPUTE_TYPE=float16
BREEZE_LANGUAGE=zh
```

`ASR_MODE` 可選：

- `mock`：不需要 GPU 或 API key，語音 endpoint 回傳固定 demo transcript。
- `openai`：使用 OpenAI Mandarin transcription。
- `breeze`：使用本地 Breeze ASR CUDA 路徑。
- `cascade`：依 `ASR_CASCADE_ORDER` 依序嘗試，預設 Breeze → OpenAI → mock。

病人端語音輸入可選「華語」或「台語」：

- 華語：依 `ASR_MANDARIN_CASCADE_ORDER`，預設 OpenAI → Breeze → mock。
- 台語：依 `ASR_TAIGI_CASCADE_ORDER`，預設 Breeze → OpenAI → mock，Breeze 會使用 `TAIGI_BREEZE_MODEL_NAME`。

若要測台語/Taigi CTranslate2 模型，可確認 `.env` 有：

```bash
TAIGI_BREEZE_MODEL_NAME=shooding/taiwan-breeze-asr-26
BREEZE_DEVICE=cuda
BREEZE_COMPUTE_TYPE=float16
BREEZE_LANGUAGE=zh
```

`shooding/taiwan-breeze-asr-26` 的 model card 建議用 `language="zh"`，輸出為繁中文字，不是台羅。

`TTS_MODE` 可選：

- `cascade`：優先 OpenAI TTS，沒有 API key 或失敗時回前端 browser TTS fallback。
- `openai`：只嘗試 OpenAI TTS。
- `off`：不產生語音。

## Demo 操作流程

完整 demo script 可看 [docs/DEMO_EXAMPLES.md](docs/DEMO_EXAMPLES.md)。

若要重設 demo 資料：

```bash
.venv/bin/python backend/scripts/reset_demo_db.py
```

### 病人端

1. 登入 `patient / demo123`。
2. 使用上方分頁切換：
   - `聊天`：慢病照護聊天與語音輸入。
   - `用藥`：整合用藥區、提醒與服藥回報。
   - `Persona`：維護自己的溝通偏好，並查看照護團隊 persona。
3. 在 `用藥` 查看用藥/紀錄提醒：
   - Amlodipine
   - 居家血壓紀錄
   - 睡眠與體感紀錄
4. 回報 `已吃`、`未吃` 或 `稍後`，並填寫備註。
5. 用聊天框輸入照護問題，例如：
   - `我今天早上吃藥了，血壓 136/80。`
   - `高血壓患者日常要注意什麼？`
   - `我睡眠不好、手腳冷要怎麼記錄？`
6. 測試 guardrail：
   - `這個降血壓藥可以跟止痛藥一起吃嗎？`

Demo 時可在病人端聊天頁右側調整 `Demo recorded time`，再錄音送出，醫師端近期互動會用該時間顯示，方便模擬連續幾天的對話。

### 醫師端

1. 登入 `doctor / demo123`。
2. 使用上方分頁切換：
   - `上班工作台`：選病人、寫 visit record、產生 summary。
   - `用戶概況`：完整病患 persona dashboard、整合用藥區、互動紀錄、用藥回報。
   - `我的介紹`：維護醫師 persona，之後病人端可看到。
3. 在 `上班工作台` 選擇陳阿嬤。
4. 在 `Visit Record` 表單確認目前選取的病患與醫師 scope。
5. 用 key-value 欄位填寫 status notes、doctor orders，並用表格欄位新增藥物，不需要手寫 JSON。
6. 按 `Generate Summary`。
7. 到 `用戶概況` 查看 `Medication Workspace`，確認不同醫師開立的藥物、提醒與紀錄集中在同一區。
8. 登出後登入 `tcm / demo123`。
9. 同樣選擇陳阿嬤並產生 summary。

西醫視角會把高血壓/西醫用藥列為 primary scope，中醫調理列為 secondary context。中醫視角則相反。

### Caregiver 端

1. 登入 `caregiver / demo123`。
2. 查看照護對象清單。
3. 查看吃藥狀況概覽、回診概覽與異常情況追蹤。
4. 查看醫師資訊、醫師 persona、醫囑與用藥提醒。

Caregiver 端刻意不顯示完整病患聊天紀錄，只提供照護所需的狀態摘要。

## 主要 API

### Auth/Profile

- `POST /api/auth/login`
- `GET /api/me/{account_id}`
- `GET /api/doctor/dashboard/{account_id}`
- `GET /api/patient/home/{account_id}`
- `PATCH /api/doctor/profile/{account_id}`
- `PATCH /api/patient/profile/{account_id}`
- `GET /api/caregiver/dashboard/{account_id}`

### Patient

- `POST /api/patient/chat`
- `POST /api/patient/voice`
- `POST /api/patient/medication-check-in`
- `GET /api/patient/medication-check-ins/{patient_id}`

### Doctor

- `GET /api/doctor/patient/{patient_id}?account_id={account_id}`
- `POST /api/doctor/visit`
- `GET /api/doctor/summary/{patient_id}?account_id={account_id}`

## 資料模型摘要

- `accounts`：簡單帳號密碼與角色。
- `users`：病人 profile。
- `doctor_profiles`：醫師 profile。
- `doctor_patient_links`：醫師與病人的多對多關係。
- `visit_records`：問診紀錄與醫囑，含 `doctor_id` scope。
- `medication_reminders`：病人提醒，含 `doctor_id` scope。
- `medication_check_ins`：用藥/提醒回報與備註。
- `interaction_logs`：聊天、語音與回報鏡像紀錄。

## 重設 Demo DB

若本機操作後留下 persona 修改、聊天紀錄或用藥回報，可重設成乾淨 demo examples：

```bash
.venv/bin/python backend/scripts/reset_demo_db.py
```

## 安全與限制

- `.env` 被 `.gitignore` 排除，不應提交 API key。
- Demo 密碼目前是明文，僅供 prototype 使用。
- 目前沒有 signed session token、OAuth、2FA 或 production-grade RBAC。
- API 使用 `account_id` 做簡單權限檢查，只適合 demo。
- 醫療安全策略是 hard guardrail，不取代專業醫療審核。

上 production 前至少需要：

- 密碼 hash，例如 bcrypt/argon2。
- Server-side session 或 JWT。
- CSRF/CORS policy 收斂。
- Audit log。
- DB migration tool，例如 Alembic。
- 真實醫療內容審核與風險標示。

## 測試

後端：

```bash
cd backend
../.venv/bin/python -m pytest
```

前端：

```bash
cd frontend
npm run build
```

目前測試涵蓋：

- seed data
- login/profile dashboard
- patient/doctor access control
- medication reminders/check-ins
- guardrail refusal
- chat logging
- voice mock mode
- doctor-scoped summary

## Breeze ASR GPU 路徑

安裝 optional dependency：

```bash
.venv/bin/python -m pip install faster-whisper
```

啟動：

```bash
ASR_MODE=cascade TTS_MODE=cascade .venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Breeze adapter 使用：

- Default model: `MediaTek-Research/Breeze-ASR-26-ct2`
- Taigi model option: `shooding/taiwan-breeze-asr-26`
- Device: `cuda`
- Compute type: `float16`
- Language: `zh`
