from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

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


def seed_demo_data(db: Session) -> None:
    patient = db.get(User, 1) or User(
        id=1,
        name="陳阿嬤",
        age=76,
        gender="女",
        first_visit_date=date(2026, 4, 12),
        main_condition="高血壓，需追蹤居家血壓與用藥規律性",
        persona_summary="偏好台語/華語混合溝通，重視家人意見。容易忘記晚間紀錄，需要溫和提醒與清楚步驟。",
    )
    patient_two = db.get(User, 2) or User(
        id=2,
        name="林先生",
        age=68,
        gender="男",
        first_visit_date=date(2026, 5, 3),
        main_condition="第二型糖尿病與血壓追蹤",
        persona_summary="習慣用數字記錄血糖與血壓，偏好簡短直接的提醒。",
    )
    doctor = DoctorProfile(
        id=1,
        name="王柏仁醫師",
        specialty="家醫科",
        clinic_name="仁心慢病照護診所",
        persona_summary="西醫慢病管理，重視血壓數據、用藥 adherence 與危險症狀分流。",
    )
    tcm_doctor = DoctorProfile(
        id=2,
        name="林映竹中醫師",
        specialty="中醫內科",
        clinic_name="和安中醫調理院",
        persona_summary="中醫體質調理，重視睡眠、胃口、手腳冷熱與精神狀態的長期變化。",
    )
    accounts = [
        Account(
            id=1,
            username="doctor",
            password="demo123",
            role="doctor",
            display_name="王柏仁醫師",
            doctor_id=1,
        ),
        Account(
            id=4,
            username="tcm",
            password="demo123",
            role="doctor",
            display_name="林映竹中醫師",
            doctor_id=2,
        ),
        Account(
            id=2,
            username="patient",
            password="demo123",
            role="patient",
            display_name="陳阿嬤",
            patient_id=1,
        ),
        Account(
            id=3,
            username="lin",
            password="demo123",
            role="patient",
            display_name="林先生",
            patient_id=2,
        ),
        Account(
            id=5,
            username="caregiver",
            password="demo123",
            role="caregiver",
            display_name="陳小美",
        ),
    ]
    links = [
        DoctorPatientLink(doctor_id=1, patient_id=1, relationship_label="Western hypertension care"),
        DoctorPatientLink(doctor_id=2, patient_id=1, relationship_label="TCM constitution care"),
        DoctorPatientLink(doctor_id=1, patient_id=2, relationship_label="Primary chronic-care doctor"),
    ]
    caregiver_links = [
        CaregiverPatientLink(caregiver_account_id=5, patient_id=1, relationship_label="女兒 / 主要照顧者"),
    ]
    reminders = [
        MedicationReminder(
            patient_id=1,
            doctor_id=1,
            medication_name="Amlodipine",
            dose="5mg",
            scheduled_time="08:00",
            instructions="早上飯後服用，並於晚間量血壓。",
        ),
        MedicationReminder(
            patient_id=1,
            doctor_id=1,
            medication_name="居家血壓紀錄",
            dose="量測一次",
            scheduled_time="20:00",
            instructions="晚間坐定後量測血壓並記錄數值。",
        ),
        MedicationReminder(
            patient_id=1,
            doctor_id=2,
            medication_name="睡眠與體感紀錄",
            dose="記錄一次",
            scheduled_time="21:00",
            instructions="記錄睡眠品質、手腳冷熱、胃口與精神狀態，供中醫師回診參考。",
        ),
        MedicationReminder(
            patient_id=2,
            doctor_id=1,
            medication_name="Metformin",
            dose="500mg",
            scheduled_time="08:00",
            instructions="早餐後服用並記錄早餐前血糖。",
        ),
    ]
    visit = VisitRecord(
        patient_id=1,
        doctor_id=1,
        visit_date=date(2026, 6, 1),
        status_notes="血壓控制尚可，偶有頭暈。建議每日量測血壓並記錄。",
        doctor_orders="請每天早上飯後服用降血壓藥，晚間量血壓並記錄。若持續頭暈、胸悶或血壓明顯異常，請回診或聯絡診所。",
        medications='[{"name":"Amlodipine","frequency":"每日一次","dose":"5mg","timing":"早上飯後"}]',
    )
    tcm_visit = VisitRecord(
        patient_id=1,
        doctor_id=2,
        visit_date=date(2026, 6, 4),
        status_notes="主訴睡眠淺、手腳偏冷，脈象偏細。以調整作息與體質調理為主。",
        doctor_orders="請記錄睡眠品質、胃口、手腳冰冷程度與精神狀況。中藥茶飲依中醫師指示使用，若有明顯不適請回診確認。",
        medications='[{"name":"調理茶飲","frequency":"每日一次","dose":"一包","timing":"晚飯後"}]',
    )
    visit_two = VisitRecord(
        patient_id=2,
        doctor_id=1,
        visit_date=date(2026, 6, 2),
        status_notes="飯前血糖偶有偏高，已提醒飲食記錄。",
        doctor_orders="請每天早餐前測量血糖並記錄，依照原醫囑服用糖尿病與血壓藥物。若出現冒冷汗、暈眩或血糖明顯異常，請聯絡診所。",
        medications='[{"name":"Metformin","frequency":"每日兩次","dose":"500mg","timing":"早晚飯後"}]',
    )
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    logs = [
        InteractionLog(
            patient_id=1,
            timestamp=now - timedelta(days=3),
            message_type="text",
            user_message="我今天早上吃藥了，血壓 138/82。",
            agent_response="已記錄今天早上的用藥與血壓。根據醫師醫囑，請晚間也量血壓並記錄。 [Source: Doctor Orders]",
            extracted_adherence_event=True,
        ),
        InteractionLog(
            patient_id=1,
            timestamp=now - timedelta(days=1),
            message_type="voice",
            user_message="昨天忘記吃藥，今天有補吃。",
            agent_response="我已記錄您提到昨天漏服、今天有服用。若常忘記，回診時可和醫師討論提醒方式。 [Source: Doctor Orders]",
            extracted_adherence_event=True,
        ),
        InteractionLog(
            patient_id=2,
            timestamp=now - timedelta(days=2),
            message_type="text",
            user_message="今天早餐前血糖 142，有吃藥。",
            agent_response="已記錄今天早餐前血糖與用藥。請持續依醫囑記錄。 [Source: Doctor Orders]",
            extracted_adherence_event=True,
        ),
    ]
    check_ins = [
        MedicationCheckIn(
            reminder_id=1,
            patient_id=1,
            account_id=2,
            taken_date=now.date(),
            status="taken",
            note="早上飯後已吃，血壓 136/80。",
            created_at=now - timedelta(hours=2),
        ),
        MedicationCheckIn(
            reminder_id=3,
            patient_id=1,
            account_id=2,
            taken_date=now.date(),
            status="later",
            note="晚上再補睡眠和手腳冷熱紀錄。",
            created_at=now - timedelta(hours=1),
        ),
    ]

    if not db.scalar(select(Account).where(Account.username == "doctor")):
        db.merge(patient)
        db.merge(patient_two)
        db.add_all([doctor, tcm_doctor])
        db.add_all([account for account in accounts if account.username != "caregiver"])
        db.add_all(links)
        db.add_all(caregiver_links)
        db.add_all([visit, tcm_visit, visit_two])
        db.add_all(logs)

    if not db.scalar(select(Account).where(Account.username == "caregiver")):
        db.add(next(account for account in accounts if account.username == "caregiver"))

    if not db.scalar(select(CaregiverPatientLink).where(CaregiverPatientLink.caregiver_account_id == 5)):
        db.add_all(caregiver_links)

    if not db.scalar(select(MedicationReminder).where(MedicationReminder.patient_id == 1)):
        db.add_all(reminders)
        db.flush()

    if not db.scalar(select(MedicationCheckIn).where(MedicationCheckIn.patient_id == 1)):
        db.add_all(check_ins)

    db.commit()
