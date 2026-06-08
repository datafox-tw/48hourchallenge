from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    age: int
    gender: str
    first_visit_date: date
    main_condition: str
    persona_summary: str = ""


class DoctorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    specialty: str
    clinic_name: str
    persona_summary: str = ""


class AccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: Literal["doctor", "patient", "caregiver"]
    display_name: str
    patient_id: int | None = None
    doctor_id: int | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    account: AccountRead
    default_route: str


class PersonaUpdate(BaseModel):
    persona_summary: str


class VisitRecordBase(BaseModel):
    patient_id: int
    doctor_id: int | None = None
    visit_date: date
    status_notes: str
    doctor_orders: str
    medications: str = Field(description="JSON string containing medication name, frequency, and dose.")


class VisitRecordCreate(VisitRecordBase):
    account_id: int


class VisitRecordRead(VisitRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class InteractionLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    timestamp: datetime
    message_type: Literal["voice", "text"]
    user_message: str
    agent_response: str
    extracted_adherence_event: bool


class MedicationReminderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    doctor_id: int | None = None
    medication_name: str
    dose: str
    scheduled_time: str
    instructions: str
    active: bool


class MedicationCheckInCreate(BaseModel):
    account_id: int | None = None
    reminder_id: int
    patient_id: int
    status: Literal["taken", "missed", "later"]
    note: str = ""
    taken_date: date | None = None


class MedicationCheckInRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reminder_id: int
    patient_id: int
    account_id: int | None = None
    taken_date: date
    status: Literal["taken", "missed", "later"]
    note: str
    created_at: datetime
    reminder: MedicationReminderRead


class PatientDashboard(BaseModel):
    patient: UserRead
    doctors: list[DoctorRead] = []
    latest_visit: VisitRecordRead | None
    visits: list[VisitRecordRead]
    recent_interactions: list[InteractionLogRead]
    medication_reminders: list[MedicationReminderRead] = []
    medication_check_ins: list[MedicationCheckInRead] = []


class DoctorPatientListItem(BaseModel):
    patient: UserRead
    relationship_label: str
    latest_visit: VisitRecordRead | None = None
    last_interaction_at: datetime | None = None
    today_adherence_status: str | None = None


class DoctorDashboard(BaseModel):
    account: AccountRead
    doctor: DoctorRead
    patients: list[DoctorPatientListItem]


class PatientHome(BaseModel):
    account: AccountRead
    patient: UserRead
    doctors: list[DoctorRead]
    latest_visit: VisitRecordRead | None = None
    medication_reminders: list[MedicationReminderRead] = []
    medication_check_ins: list[MedicationCheckInRead] = []


class CaregiverPatientOverview(BaseModel):
    patient: UserRead
    relationship_label: str
    doctors: list[DoctorRead]
    latest_visits: list[VisitRecordRead]
    medication_reminders: list[MedicationReminderRead]
    medication_check_ins: list[MedicationCheckInRead]
    adherence_overview: str
    follow_up_overview: str
    flagged_issue_overview: str


class CaregiverDashboard(BaseModel):
    account: AccountRead
    patients: list[CaregiverPatientOverview]


class ChatRequest(BaseModel):
    patient_id: int
    text_message: str
    message_type: Literal["text", "voice"] = "text"
    account_id: int | None = None


class ChatResponse(BaseModel):
    agent_response: str
    sources: list[str]
    guardrail_triggered: bool


class VoiceJsonResponse(BaseModel):
    transcribed_text: str
    asr_profile: str
    asr_source: str
    asr_language: str
    asr_fallback_trace: list[str] = []
    agent_response_text: str
    agent_response_audio_url: str | None = None
    tts_source: str
    tts_fallback_trace: list[str] = []
    sources: list[str]
    guardrail_triggered: bool


class SummaryResponse(BaseModel):
    markdown_summary: str
