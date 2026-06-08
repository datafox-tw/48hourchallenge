from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import DoctorProfile, InteractionLog, User, VisitRecord


def _format_logs(logs: list[InteractionLog]) -> str:
    if not logs:
        return "No patient interactions in the last 7 days."
    lines = []
    for log in logs:
        flag = "adherence" if log.extracted_adherence_event else "general"
        lines.append(f"- {log.timestamp.date()} ({flag}): Patient: {log.user_message} | Agent: {log.agent_response}")
    return "\n".join(lines)


def _format_visits(visits: list[VisitRecord]) -> str:
    if not visits:
        return "- No visit records in this scope."
    lines = []
    for visit in visits:
        doctor_name = visit.doctor.name if visit.doctor else "Unassigned doctor"
        lines.append(
            f"- {visit.visit_date} · {doctor_name}: {visit.status_notes} Orders: {visit.doctor_orders}"
        )
    return "\n".join(lines)


def _local_summary(
    patient: User,
    primary_visits: list[VisitRecord],
    secondary_visits: list[VisitRecord],
    logs: list[InteractionLog],
    requesting_doctor: DoctorProfile | None,
) -> str:
    adherence_logs = [log for log in logs if log.extracted_adherence_event]
    flagged = [
        log.user_message
        for log in logs
        if any(keyword in log.user_message for keyword in ["忘記", "漏服", "頭暈", "胸悶", "不舒服"])
    ]

    return f"""# Doctor-ready Summary: {patient.name}

## Patient Metadata
- Age/Gender: {patient.age} / {patient.gender}
- First Visit: {patient.first_visit_date}
- Main Condition: {patient.main_condition}
- Summary Perspective: {requesting_doctor.name if requesting_doctor else "All care team"}

## Primary Scope for This Doctor
{_format_visits(primary_visits)}

## Secondary Context from Other Doctors
{_format_visits(secondary_visits)}

## Adherence Status
- Recent adherence-related logs: {len(adherence_logs)}
- Objective pattern: patient reported at least one medication check-in; review consistency at next visit.

## Reported Symptoms or Side Effects
{chr(10).join(f"- {item}" for item in flagged) if flagged else "- No flagged symptom or side-effect statements in recent logs."}

## Flagged Issues
{chr(10).join(f"- {item}" for item in flagged) if flagged else "- None from the last 7 days of interactions."}

## Suggested Clinician Review Topics
- Confirm medication adherence pattern and missed-dose handling.
- Review home blood pressure log quality and measurement schedule.
- Reinforce when to contact clinic for dizziness, chest tightness, or abnormal readings.
"""


async def generate_doctor_summary(
    db: Session,
    patient_id: int,
    requesting_doctor_id: int | None = None,
) -> str:
    patient = db.get(User, patient_id)
    if not patient:
        raise ValueError("Patient not found")

    visits = list(
        db.scalars(
            select(VisitRecord)
            .where(VisitRecord.patient_id == patient_id)
            .order_by(VisitRecord.visit_date.desc(), VisitRecord.id.desc())
        )
    )
    requesting_doctor = db.get(DoctorProfile, requesting_doctor_id) if requesting_doctor_id else None
    if requesting_doctor_id:
        primary_visits = [visit for visit in visits if visit.doctor_id == requesting_doctor_id]
        secondary_visits = [visit for visit in visits if visit.doctor_id != requesting_doctor_id]
    else:
        primary_visits = visits
        secondary_visits = []
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
    logs = list(
        db.scalars(
            select(InteractionLog)
            .where(InteractionLog.patient_id == patient_id, InteractionLog.timestamp >= since)
            .order_by(InteractionLog.timestamp.desc())
        )
    )

    settings = get_settings()
    if not settings.openai_api_key:
        return _local_summary(patient, primary_visits, secondary_visits, logs, requesting_doctor)

    try:
        from openai import AsyncOpenAI
    except ImportError:
        return _local_summary(patient, primary_visits, secondary_visits, logs, requesting_doctor)

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    response = await client.chat.completions.create(
        model=settings.openai_chat_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "Generate a strict objective Markdown one-pager for a clinician handoff. "
                    "Use Traditional Chinese for all headings and content. "
                    "Remove conversational filler. Do not give medical advice. Include sections: "
                    "Patient Metadata, Primary Scope for This Doctor, Secondary Context from Other Doctors, "
                    "Adherence Status, Reported Symptoms or Side Effects, Flagged Issues, "
                    "Suggested Clinician Review Topics. Keep the requesting doctor's scope clearly separated "
                    "from other doctors' care context."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Patient: {patient.name}, {patient.age}, {patient.gender}\n"
                    f"First visit: {patient.first_visit_date}\n"
                    f"Main condition: {patient.main_condition}\n"
                    f"Requesting doctor: {requesting_doctor.name if requesting_doctor else 'All care team'}\n"
                    f"Primary visit/order context:\n{_format_visits(primary_visits)}\n\n"
                    f"Secondary other-doctor context:\n{_format_visits(secondary_visits)}\n\n"
                    f"Recent logs:\n{_format_logs(logs)}"
                ),
            },
        ],
        temperature=0.1,
    )
    return response.choices[0].message.content
