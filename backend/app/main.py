from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, get_db, init_db, reset_db_if_schema_incomplete
from datetime import datetime, timezone

from app.models import (
    Account,
    CaregiverPatientLink,
    DoctorPatientLink,
    DoctorProfile,
    InteractionLog,
    MedicationCheckIn,
    MedicationReminder,
    User,
    VisitRecord,
)
from app.schemas import (
    ChatRequest,
    ChatResponse,
    CaregiverDashboard,
    CaregiverPatientOverview,
    DoctorDashboard,
    DoctorPatientListItem,
    LoginRequest,
    LoginResponse,
    MedicationCheckInCreate,
    MedicationCheckInRead,
    PatientDashboard,
    PatientHome,
    PersonaUpdate,
    SummaryResponse,
    VisitRecordCreate,
    VisitRecordRead,
    VoiceJsonResponse,
)
from app.seed import seed_demo_data
from app.services.agent import chat_and_log
from app.services.asr import asr_service
from app.services.auth import authenticate, can_access_patient, can_create_doctor_visit, resolve_visit_doctor_id
from app.services.summary import generate_doctor_summary
from app.services.tts import synthesize_reply_data_url


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    reset_db_if_schema_incomplete(
        {
            "accounts",
            "caregiver_patient_links",
            "doctor_profiles",
            "doctor_patient_links",
            "medication_reminders",
            "medication_check_ins",
        },
        {
            "visit_records": {"doctor_id"},
            "medication_reminders": {"doctor_id"},
            "users": {"persona_summary"},
            "doctor_profiles": {"persona_summary"},
        },
    )
    with SessionLocal() as db:
        seed_demo_data(db)
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "asr_mode": settings.asr_mode}


def _account_or_none(db: Session, account_id: int | None) -> Account | None:
    return db.get(Account, account_id) if account_id else None


def _latest_visit_for(db: Session, patient_id: int) -> VisitRecord | None:
    return db.scalar(
        select(VisitRecord)
        .where(VisitRecord.patient_id == patient_id)
        .order_by(VisitRecord.visit_date.desc(), VisitRecord.id.desc())
    )


def _doctors_for_patient(db: Session, patient_id: int) -> list[DoctorProfile]:
    return list(
        db.scalars(
            select(DoctorProfile)
            .join(DoctorPatientLink)
            .where(DoctorPatientLink.patient_id == patient_id, DoctorPatientLink.active.is_(True))
            .order_by(DoctorProfile.name)
        )
    )


def _reminders_for_patient(db: Session, patient_id: int) -> list[MedicationReminder]:
    return list(
        db.scalars(
            select(MedicationReminder)
            .where(MedicationReminder.patient_id == patient_id, MedicationReminder.active.is_(True))
            .order_by(MedicationReminder.scheduled_time)
        )
    )


def _recent_check_ins_for_patient(db: Session, patient_id: int, limit: int = 20) -> list[MedicationCheckIn]:
    return list(
        db.scalars(
            select(MedicationCheckIn)
            .where(MedicationCheckIn.patient_id == patient_id)
            .order_by(MedicationCheckIn.created_at.desc(), MedicationCheckIn.id.desc())
            .limit(limit)
        )
    )


def _today_adherence_status(db: Session, patient_id: int) -> str | None:
    today = datetime.now(timezone.utc).date()
    check_ins = list(
        db.scalars(
            select(MedicationCheckIn)
            .where(MedicationCheckIn.patient_id == patient_id, MedicationCheckIn.taken_date == today)
            .order_by(MedicationCheckIn.created_at.desc())
        )
    )
    if not check_ins:
        return None
    if any(item.status == "missed" for item in check_ins):
        return "missed"
    if any(item.status == "later" for item in check_ins):
        return "later"
    if any(item.status == "taken" for item in check_ins):
        return "taken"
    return None


@app.post("/api/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    account = authenticate(db, payload.username, payload.password)
    if not account:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return LoginResponse(
        account=account,
        default_route="/doctor" if account.role == "doctor" else "/caregiver" if account.role == "caregiver" else "/patient",
    )


@app.get("/api/me/{account_id}")
def me(account_id: int, db: Session = Depends(get_db)):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if account.role == "doctor":
        return doctor_dashboard(account.id, db)
    if account.role == "caregiver":
        return caregiver_dashboard(account.id, db)
    return patient_home(account.id, db)


def _caregiver_adherence_overview(check_ins: list[MedicationCheckIn]) -> str:
    if not check_ins:
        return "尚無用藥回報。"
    today = datetime.now(timezone.utc).date()
    today_items = [item for item in check_ins if item.taken_date == today]
    taken = sum(1 for item in today_items if item.status == "taken")
    missed = sum(1 for item in today_items if item.status == "missed")
    later = sum(1 for item in today_items if item.status == "later")
    return f"今日回報：已完成 {taken}、未完成 {missed}、稍後 {later}。最近共有 {len(check_ins)} 筆回報。"


def _caregiver_follow_up_overview(visits: list[VisitRecord]) -> str:
    if not visits:
        return "尚無回診紀錄。"
    latest = visits[0]
    doctor_name = latest.doctor.name if latest.doctor else "未指定醫師"
    return f"最近回診：{latest.visit_date}，{doctor_name}。照顧者可依醫囑協助追蹤。"


def _caregiver_flagged_issue_overview(check_ins: list[MedicationCheckIn]) -> str:
    flagged = [
        item
        for item in check_ins
        if item.status in {"missed", "later"} or any(keyword in item.note for keyword in ["頭暈", "胸悶", "不舒服", "忘記", "異常"])
    ]
    if not flagged:
        return "目前沒有明顯異常回報。"
    return f"需追蹤 {len(flagged)} 筆：包含未完成/稍後回報或備註提到不適。"


@app.get("/api/caregiver/dashboard/{account_id}", response_model=CaregiverDashboard)
def caregiver_dashboard(account_id: int, db: Session = Depends(get_db)) -> CaregiverDashboard:
    account = db.get(Account, account_id)
    if not account or account.role != "caregiver":
        raise HTTPException(status_code=403, detail="Caregiver account required")

    links = list(
        db.scalars(
            select(CaregiverPatientLink)
            .where(CaregiverPatientLink.caregiver_account_id == account_id, CaregiverPatientLink.active.is_(True))
            .order_by(CaregiverPatientLink.patient_id)
        )
    )
    patients = []
    for link in links:
        visits = list(
            db.scalars(
                select(VisitRecord)
                .where(VisitRecord.patient_id == link.patient_id)
                .order_by(VisitRecord.visit_date.desc(), VisitRecord.id.desc())
                .limit(5)
            )
        )
        check_ins = _recent_check_ins_for_patient(db, link.patient_id, limit=20)
        patients.append(
            CaregiverPatientOverview(
                patient=link.patient,
                relationship_label=link.relationship_label,
                doctors=_doctors_for_patient(db, link.patient_id),
                latest_visits=visits,
                medication_reminders=_reminders_for_patient(db, link.patient_id),
                medication_check_ins=check_ins,
                adherence_overview=_caregiver_adherence_overview(check_ins),
                follow_up_overview=_caregiver_follow_up_overview(visits),
                flagged_issue_overview=_caregiver_flagged_issue_overview(check_ins),
            )
        )
    return CaregiverDashboard(account=account, patients=patients)


@app.get("/api/doctor/dashboard/{account_id}", response_model=DoctorDashboard)
def doctor_dashboard(account_id: int, db: Session = Depends(get_db)) -> DoctorDashboard:
    account = db.get(Account, account_id)
    if not account or account.role != "doctor" or not account.doctor_id:
        raise HTTPException(status_code=403, detail="Doctor account required")
    doctor = db.get(DoctorProfile, account.doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor profile not found")

    links = list(
        db.scalars(
            select(DoctorPatientLink)
            .where(DoctorPatientLink.doctor_id == doctor.id, DoctorPatientLink.active.is_(True))
            .order_by(DoctorPatientLink.patient_id)
        )
    )
    patients = []
    for link in links:
        last_interaction_at = db.scalar(
            select(InteractionLog.timestamp)
            .where(InteractionLog.patient_id == link.patient_id)
            .order_by(InteractionLog.timestamp.desc())
            .limit(1)
        )
        patients.append(
            DoctorPatientListItem(
                patient=link.patient,
                relationship_label=link.relationship_label,
                latest_visit=_latest_visit_for(db, link.patient_id),
                last_interaction_at=last_interaction_at,
                today_adherence_status=_today_adherence_status(db, link.patient_id),
            )
        )
    return DoctorDashboard(account=account, doctor=doctor, patients=patients)


@app.get("/api/patient/home/{account_id}", response_model=PatientHome)
def patient_home(account_id: int, db: Session = Depends(get_db)) -> PatientHome:
    account = db.get(Account, account_id)
    if not account or account.role != "patient" or not account.patient_id:
        raise HTTPException(status_code=403, detail="Patient account required")
    patient = db.get(User, account.patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    return PatientHome(
        account=account,
        patient=patient,
        doctors=_doctors_for_patient(db, patient.id),
        latest_visit=_latest_visit_for(db, patient.id),
        medication_reminders=_reminders_for_patient(db, patient.id),
        medication_check_ins=_recent_check_ins_for_patient(db, patient.id, limit=10),
    )


@app.patch("/api/patient/profile/{account_id}", response_model=PatientHome)
def update_patient_profile(
    account_id: int,
    payload: PersonaUpdate,
    db: Session = Depends(get_db),
) -> PatientHome:
    account = db.get(Account, account_id)
    if not account or account.role != "patient" or not account.patient_id:
        raise HTTPException(status_code=403, detail="Patient account required")
    patient = db.get(User, account.patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient profile not found")

    patient.persona_summary = payload.persona_summary.strip()
    db.commit()
    db.refresh(patient)
    return patient_home(account_id, db)


@app.patch("/api/doctor/profile/{account_id}", response_model=DoctorDashboard)
def update_doctor_profile(
    account_id: int,
    payload: PersonaUpdate,
    db: Session = Depends(get_db),
) -> DoctorDashboard:
    account = db.get(Account, account_id)
    if not account or account.role != "doctor" or not account.doctor_id:
        raise HTTPException(status_code=403, detail="Doctor account required")
    doctor = db.get(DoctorProfile, account.doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor profile not found")

    doctor.persona_summary = payload.persona_summary.strip()
    db.commit()
    db.refresh(doctor)
    return doctor_dashboard(account_id, db)


@app.get("/api/patient/medication-check-ins/{patient_id}", response_model=list[MedicationCheckInRead])
def patient_medication_check_ins(
    patient_id: int,
    account_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[MedicationCheckIn]:
    if not can_access_patient(db, _account_or_none(db, account_id), patient_id):
        raise HTTPException(status_code=403, detail="Account cannot access this patient")
    return _recent_check_ins_for_patient(db, patient_id)


@app.post("/api/patient/medication-check-in", response_model=MedicationCheckInRead)
def medication_check_in(payload: MedicationCheckInCreate, db: Session = Depends(get_db)) -> MedicationCheckIn:
    account = _account_or_none(db, payload.account_id)
    if not can_access_patient(db, account, payload.patient_id):
        raise HTTPException(status_code=403, detail="Account cannot access this patient")

    reminder = db.get(MedicationReminder, payload.reminder_id)
    if not reminder or reminder.patient_id != payload.patient_id or not reminder.active:
        raise HTTPException(status_code=404, detail="Medication reminder not found")

    check_in = MedicationCheckIn(
        reminder_id=payload.reminder_id,
        patient_id=payload.patient_id,
        account_id=payload.account_id,
        taken_date=payload.taken_date or datetime.now(timezone.utc).date(),
        status=payload.status,
        note=payload.note.strip(),
    )
    status_label = {"taken": "已吃藥", "missed": "未吃藥", "later": "稍後提醒"}.get(payload.status, payload.status)
    note_text = f"；備註：{check_in.note}" if check_in.note else ""
    db.add(check_in)
    db.add(
        InteractionLog(
            patient_id=payload.patient_id,
            message_type="text",
            user_message=f"用藥回報：{reminder.medication_name} {status_label}{note_text}",
            agent_response="已記錄您的用藥回報，回診時醫師可以看到這筆紀錄。 [Source: Doctor Orders]",
            extracted_adherence_event=True,
        )
    )
    db.commit()
    db.refresh(check_in)
    return check_in


@app.post("/api/patient/chat", response_model=ChatResponse)
async def patient_chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    if not db.get(User, payload.patient_id):
        raise HTTPException(status_code=404, detail="Patient not found")
    if not can_access_patient(db, _account_or_none(db, payload.account_id), payload.patient_id):
        raise HTTPException(status_code=403, detail="Account cannot access this patient")

    result = await chat_and_log(db, payload.patient_id, payload.text_message, payload.message_type)
    return ChatResponse(
        agent_response=result.text,
        sources=result.sources,
        guardrail_triggered=result.guardrail_triggered,
    )


@app.post("/api/patient/voice", response_model=VoiceJsonResponse)
async def patient_voice(
    patient_id: int = Form(...),
    account_id: int | None = Form(None),
    asr_profile: str = Form("mandarin"),
    demo_recorded_at: str | None = Form(None),
    audio_file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> VoiceJsonResponse:
    if not db.get(User, patient_id):
        raise HTTPException(status_code=404, detail="Patient not found")
    if not can_access_patient(db, _account_or_none(db, account_id), patient_id):
        raise HTTPException(status_code=403, detail="Account cannot access this patient")

    audio_bytes = await audio_file.read()
    asr_result = await asr_service.transcribe(audio_bytes, audio_file.filename or "audio.wav", asr_profile)
    recorded_at = None
    if demo_recorded_at:
        try:
            recorded_at = datetime.fromisoformat(demo_recorded_at)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid demo_recorded_at datetime") from exc
    result = await chat_and_log(db, patient_id, asr_result.text, "voice", timestamp=recorded_at)
    tts_result = await synthesize_reply_data_url(result.text)

    return VoiceJsonResponse(
        transcribed_text=asr_result.text,
        asr_profile=asr_profile,
        asr_source=asr_result.source,
        asr_language=asr_result.language,
        asr_fallback_trace=asr_result.fallback_trace,
        agent_response_text=result.text,
        agent_response_audio_url=tts_result.audio_data_url,
        tts_source=tts_result.source,
        tts_fallback_trace=tts_result.fallback_trace,
        sources=result.sources,
        guardrail_triggered=result.guardrail_triggered,
    )


@app.get("/api/doctor/patient/{patient_id}", response_model=PatientDashboard)
def doctor_patient(
    patient_id: int,
    account_id: int | None = None,
    db: Session = Depends(get_db),
) -> PatientDashboard:
    patient = db.get(User, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    if not can_access_patient(db, _account_or_none(db, account_id), patient_id):
        raise HTTPException(status_code=403, detail="Account cannot access this patient")

    visits = list(
        db.scalars(
            select(VisitRecord)
            .where(VisitRecord.patient_id == patient_id)
            .order_by(VisitRecord.visit_date.desc(), VisitRecord.id.desc())
        )
    )
    recent_interactions = list(
        db.scalars(
            select(InteractionLog)
            .where(InteractionLog.patient_id == patient_id)
            .order_by(InteractionLog.timestamp.desc())
            .limit(20)
        )
    )
    return PatientDashboard(
        patient=patient,
        doctors=_doctors_for_patient(db, patient_id),
        latest_visit=visits[0] if visits else None,
        visits=visits,
        recent_interactions=recent_interactions,
        medication_reminders=_reminders_for_patient(db, patient_id),
        medication_check_ins=_recent_check_ins_for_patient(db, patient_id, limit=20),
    )


@app.delete("/api/doctor/interaction/{log_id}")
def delete_doctor_interaction_log(
    log_id: int,
    account_id: int,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    log = db.get(InteractionLog, log_id)
    if not log:
        return {"status": "already_deleted"}
    account = _account_or_none(db, account_id)
    if not account or account.role != "doctor" or not can_access_patient(db, account, log.patient_id):
        raise HTTPException(status_code=403, detail="Doctor account cannot delete this interaction log")

    db.delete(log)
    db.commit()
    return {"status": "deleted"}


@app.post("/api/doctor/visit", response_model=VisitRecordRead)
def create_visit(payload: VisitRecordCreate, db: Session = Depends(get_db)) -> VisitRecord:
    if not db.get(User, payload.patient_id):
        raise HTTPException(status_code=404, detail="Patient not found")
    account = _account_or_none(db, payload.account_id)
    if not can_create_doctor_visit(db, account, payload.patient_id, payload.doctor_id):
        raise HTTPException(status_code=403, detail="Doctor account cannot create visits for this patient")

    try:
        doctor_id = resolve_visit_doctor_id(account, payload.doctor_id)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    visit_data = payload.model_dump(exclude={"account_id"})
    visit_data["doctor_id"] = doctor_id
    visit = VisitRecord(**visit_data)
    db.add(visit)
    db.commit()
    db.refresh(visit)
    return visit


@app.get("/api/doctor/summary/{patient_id}", response_model=SummaryResponse)
async def doctor_summary(
    patient_id: int,
    account_id: int | None = None,
    db: Session = Depends(get_db),
) -> SummaryResponse:
    account = _account_or_none(db, account_id)
    if not can_access_patient(db, account, patient_id):
        raise HTTPException(status_code=403, detail="Account cannot access this patient")
    try:
        markdown = await generate_doctor_summary(
            db,
            patient_id,
            requesting_doctor_id=account.doctor_id if account and account.role == "doctor" else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return SummaryResponse(markdown_summary=markdown)
