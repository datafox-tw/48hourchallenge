from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(32), nullable=False)
    first_visit_date: Mapped[date] = mapped_column(Date, nullable=False)
    main_condition: Mapped[str] = mapped_column(String(240), nullable=False)
    persona_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")

    visits: Mapped[list["VisitRecord"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    interactions: Mapped[list["InteractionLog"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    account: Mapped["Account | None"] = relationship(back_populates="patient", uselist=False)
    doctor_links: Mapped[list["DoctorPatientLink"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    caregiver_links: Mapped[list["CaregiverPatientLink"]] = relationship(back_populates="patient", cascade="all, delete-orphan")


class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    specialty: Mapped[str] = mapped_column(String(120), nullable=False)
    clinic_name: Mapped[str] = mapped_column(String(160), nullable=False)
    persona_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")

    account: Mapped["Account | None"] = relationship(back_populates="doctor", uselist=False)
    patient_links: Mapped[list["DoctorPatientLink"]] = relationship(back_populates="doctor", cascade="all, delete-orphan")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    password: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    patient_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctor_profiles.id"), nullable=True, index=True)

    patient: Mapped[User | None] = relationship(back_populates="account")
    doctor: Mapped[DoctorProfile | None] = relationship(back_populates="account")
    caregiver_links: Mapped[list["CaregiverPatientLink"]] = relationship(back_populates="caregiver", cascade="all, delete-orphan")


class CaregiverPatientLink(Base):
    __tablename__ = "caregiver_patient_links"
    __table_args__ = (UniqueConstraint("caregiver_account_id", "patient_id", name="uq_caregiver_patient"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    caregiver_account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    relationship_label: Mapped[str] = mapped_column(String(120), nullable=False, default="Family caregiver")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    caregiver: Mapped[Account] = relationship(back_populates="caregiver_links")
    patient: Mapped[User] = relationship(back_populates="caregiver_links")


class DoctorPatientLink(Base):
    __tablename__ = "doctor_patient_links"
    __table_args__ = (UniqueConstraint("doctor_id", "patient_id", name="uq_doctor_patient"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor_profiles.id"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    relationship_label: Mapped[str] = mapped_column(String(120), nullable=False, default="Primary care")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    doctor: Mapped[DoctorProfile] = relationship(back_populates="patient_links")
    patient: Mapped[User] = relationship(back_populates="doctor_links")


class VisitRecord(Base):
    __tablename__ = "visit_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctor_profiles.id"), nullable=True, index=True)
    visit_date: Mapped[date] = mapped_column(Date, nullable=False)
    status_notes: Mapped[str] = mapped_column(Text, nullable=False)
    doctor_orders: Mapped[str] = mapped_column(Text, nullable=False)
    medications: Mapped[str] = mapped_column(Text, nullable=False)

    patient: Mapped[User] = relationship(back_populates="visits")
    doctor: Mapped[DoctorProfile | None] = relationship()


class MedicationReminder(Base):
    __tablename__ = "medication_reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    doctor_id: Mapped[int | None] = mapped_column(ForeignKey("doctor_profiles.id"), nullable=True, index=True)
    medication_name: Mapped[str] = mapped_column(String(160), nullable=False)
    dose: Mapped[str] = mapped_column(String(80), nullable=False)
    scheduled_time: Mapped[str] = mapped_column(String(5), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    patient: Mapped[User] = relationship()
    doctor: Mapped[DoctorProfile | None] = relationship()
    check_ins: Mapped[list["MedicationCheckIn"]] = relationship(back_populates="reminder", cascade="all, delete-orphan")


class MedicationCheckIn(Base):
    __tablename__ = "medication_check_ins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reminder_id: Mapped[int] = mapped_column(ForeignKey("medication_reminders.id"), nullable=False, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True, index=True)
    taken_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now_naive)

    reminder: Mapped[MedicationReminder] = relationship(back_populates="check_ins")
    patient: Mapped[User] = relationship()
    account: Mapped[Account | None] = relationship()


class InteractionLog(Base):
    __tablename__ = "interaction_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now_naive)
    message_type: Mapped[str] = mapped_column(String(16), nullable=False)
    user_message: Mapped[str] = mapped_column(Text, nullable=False)
    agent_response: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_adherence_event: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    patient: Mapped[User] = relationship(back_populates="interactions")
