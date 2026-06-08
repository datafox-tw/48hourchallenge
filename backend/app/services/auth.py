from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import Account, DoctorPatientLink


def authenticate(db: Session, username: str, password: str) -> Account | None:
    account = db.scalar(select(Account).where(Account.username == username))
    if not account or account.password != password:
        return None
    return account


def is_linked_doctor(db: Session, doctor_id: int | None, patient_id: int) -> bool:
    if not doctor_id:
        return False
    return bool(
        db.scalar(
            select(
                exists().where(
                    DoctorPatientLink.doctor_id == doctor_id,
                    DoctorPatientLink.patient_id == patient_id,
                    DoctorPatientLink.active.is_(True),
                )
            )
        )
    )


def can_access_patient(db: Session, account: Account | None, patient_id: int) -> bool:
    if account is None:
        return False
    if account.role == "patient":
        return account.patient_id == patient_id
    if account.role == "doctor":
        return is_linked_doctor(db, account.doctor_id, patient_id)
    return False


def can_create_doctor_visit(db: Session, account: Account | None, patient_id: int, doctor_id: int | None) -> bool:
    if not account or account.role != "doctor" or not account.doctor_id:
        return False
    if doctor_id is not None and doctor_id != account.doctor_id:
        return False
    return is_linked_doctor(db, account.doctor_id, patient_id)


def resolve_visit_doctor_id(account: Account, doctor_id: int | None) -> int:
    if doctor_id is not None and doctor_id != account.doctor_id:
        raise ValueError("Visit doctor_id must match the requesting doctor account")
    if not account.doctor_id:
        raise ValueError("Doctor account is missing doctor profile")
    return account.doctor_id
