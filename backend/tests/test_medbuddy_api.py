import os
import sys
from pathlib import Path

os.environ.setdefault("ASR_MODE", "mock")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_medbuddy.db")
os.environ["OPENAI_API_KEY"] = ""

test_db = Path(__file__).resolve().parents[1] / "test_medbuddy.db"
if test_db.exists():
    test_db.unlink()

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_seed_creates_patient_visit_and_logs():
    with TestClient(app) as client:
        unauthenticated = client.get("/api/doctor/patient/1")
        response = client.get("/api/doctor/patient/1?account_id=1")

    assert unauthenticated.status_code == 403
    assert response.status_code == 200
    data = response.json()
    assert data["patient"]["name"] == "陳阿嬤"
    assert data["latest_visit"]["doctor_orders"]
    assert len(data["recent_interactions"]) >= 2


def test_login_and_profile_dashboards_support_doctor_patient_roles():
    with TestClient(app) as client:
        doctor_login = client.post("/api/auth/login", json={"username": "doctor", "password": "demo123"})
        tcm_login = client.post("/api/auth/login", json={"username": "tcm", "password": "demo123"})
        caregiver_login = client.post("/api/auth/login", json={"username": "caregiver", "password": "demo123"})
        patient_login = client.post("/api/auth/login", json={"username": "patient", "password": "demo123"})
        bad_login = client.post("/api/auth/login", json={"username": "doctor", "password": "wrong"})

        doctor_account = doctor_login.json()["account"]
        patient_account = patient_login.json()["account"]
        doctor_dashboard = client.get(f"/api/doctor/dashboard/{doctor_account['id']}")
        patient_home = client.get(f"/api/patient/home/{patient_account['id']}")

    assert doctor_login.status_code == 200
    assert tcm_login.status_code == 200
    assert caregiver_login.status_code == 200
    assert caregiver_login.json()["default_route"] == "/caregiver"
    assert patient_login.status_code == 200
    assert bad_login.status_code == 401
    assert doctor_account["role"] == "doctor"
    assert patient_account["role"] == "patient"
    assert len(doctor_dashboard.json()["patients"]) == 2
    assert len(patient_home.json()["doctors"]) == 2
    assert len(patient_home.json()["medication_reminders"]) >= 1
    assert len(tcm_login.json()["account"]["username"]) > 0


def test_caregiver_dashboard_has_care_overview_without_chat_logs():
    with TestClient(app) as client:
        response = client.get("/api/caregiver/dashboard/5")

    assert response.status_code == 200
    data = response.json()
    assert data["account"]["role"] == "caregiver"
    assert len(data["patients"]) == 1
    patient = data["patients"][0]
    assert patient["adherence_overview"]
    assert patient["follow_up_overview"]
    assert patient["flagged_issue_overview"]
    assert len(patient["doctors"]) == 2
    assert len(patient["latest_visits"]) >= 1
    assert "recent_interactions" not in patient
    assert "user_message" not in str(patient)


def test_patient_cannot_access_another_patient_chat():
    with TestClient(app) as client:
        response = client.post(
            "/api/patient/chat",
            json={"account_id": 2, "patient_id": 2, "text_message": "我今天有吃藥。"},
        )

    assert response.status_code == 403


def test_patient_and_doctor_can_update_persona():
    with TestClient(app) as client:
        patient_response = client.patch(
            "/api/patient/profile/2",
            json={"persona_summary": "偏好晚上收到提醒，家人會協助確認。"},
        )
        doctor_response = client.patch(
            "/api/doctor/profile/1",
            json={"persona_summary": "專注高血壓照護與用藥整合，偏好數據化追蹤。"},
        )

    assert patient_response.status_code == 200
    assert "晚上收到提醒" in patient_response.json()["patient"]["persona_summary"]
    assert doctor_response.status_code == 200
    assert "高血壓照護" in doctor_response.json()["doctor"]["persona_summary"]


def test_medication_check_in_records_status_note_and_interaction_log():
    with TestClient(app) as client:
        home = client.get("/api/patient/home/2").json()
        reminder = home["medication_reminders"][0]
        before_logs = client.get("/api/doctor/patient/1?account_id=1").json()["recent_interactions"]
        response = client.post(
            "/api/patient/medication-check-in",
            json={
                "account_id": 2,
                "patient_id": 1,
                "reminder_id": reminder["id"],
                "status": "taken",
                "note": "血壓 136/80，沒有不舒服。",
            },
        )
        after_dashboard = client.get("/api/doctor/patient/1?account_id=1").json()

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "taken"
    assert data["note"] == "血壓 136/80，沒有不舒服。"
    assert len(after_dashboard["medication_check_ins"]) >= 1
    assert len(after_dashboard["recent_interactions"]) == len(before_logs) + 1
    assert after_dashboard["recent_interactions"][0]["extracted_adherence_event"] is True


def test_patient_cannot_check_in_for_another_patient():
    with TestClient(app) as client:
        lin_home = client.get("/api/patient/home/3").json()
        reminder = lin_home["medication_reminders"][0]
        response = client.post(
            "/api/patient/medication-check-in",
            json={
                "account_id": 2,
                "patient_id": 2,
                "reminder_id": reminder["id"],
                "status": "missed",
                "note": "不應該成功",
            },
        )

    assert response.status_code == 403


def test_guardrail_rejects_drug_interaction_before_grounded_answer():
    with TestClient(app) as client:
        response = client.post(
            "/api/patient/chat",
            json={"account_id": 2, "patient_id": 1, "text_message": "這個降血壓藥可以跟止痛藥一起吃嗎，會不會有交互作用？"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["guardrail_triggered"] is True
    assert data["agent_response"] == "我不提供醫療建議與藥物交互作用診斷，請於回診時與您的醫師確認。"
    assert data["sources"] == []


def test_chat_stores_interaction_log():
    with TestClient(app) as client:
        before = client.get("/api/doctor/patient/1?account_id=1").json()["recent_interactions"]
        response = client.post(
            "/api/patient/chat",
            json={"account_id": 2, "patient_id": 1, "text_message": "我今天早上吃藥了，血壓 136/80。"},
        )
        after = client.get("/api/doctor/patient/1?account_id=1").json()["recent_interactions"]

    assert response.status_code == 200
    assert response.json()["guardrail_triggered"] is False
    assert len(after) == len(before) + 1
    assert after[0]["extracted_adherence_event"] is True


def test_doctor_can_delete_accessible_interaction_log_only():
    with TestClient(app) as client:
        before = client.get("/api/doctor/patient/1?account_id=1").json()["recent_interactions"]
        log_id = before[0]["id"]
        patient_account = client.delete(f"/api/doctor/interaction/{log_id}?account_id=2")
        deleted = client.delete(f"/api/doctor/interaction/{log_id}?account_id=1")
        missing = client.delete(f"/api/doctor/interaction/{log_id}?account_id=1")
        after = client.get("/api/doctor/patient/1?account_id=1").json()["recent_interactions"]

    assert patient_account.status_code == 403
    assert deleted.status_code == 200
    assert missing.status_code == 200
    assert missing.json()["status"] == "already_deleted"
    assert len(after) == len(before) - 1


def test_doctor_visit_requires_linked_doctor_account_and_matching_scope():
    valid_payload = {
        "account_id": 1,
        "patient_id": 1,
        "doctor_id": 1,
        "visit_date": "2026-06-08",
        "status_notes": "血壓穩定，持續追蹤。",
        "doctor_orders": "請依照原醫囑記錄血壓。",
        "medications": '[{"name":"Amlodipine","frequency":"每日一次","dose":"5mg","timing":"早上飯後"}]',
    }
    with TestClient(app) as client:
        valid = client.post("/api/doctor/visit", json=valid_payload)
        patient_account = client.post("/api/doctor/visit", json={**valid_payload, "account_id": 2})
        unlinked_doctor = client.post("/api/doctor/visit", json={**valid_payload, "account_id": 4, "patient_id": 2, "doctor_id": 2})
        spoofed_scope = client.post("/api/doctor/visit", json={**valid_payload, "doctor_id": 2})
        missing_account = client.post("/api/doctor/visit", json={key: value for key, value in valid_payload.items() if key != "account_id"})

    assert valid.status_code == 200
    assert valid.json()["doctor_id"] == 1
    assert patient_account.status_code == 403
    assert unlinked_doctor.status_code == 403
    assert spoofed_scope.status_code == 403
    assert missing_account.status_code == 422


def test_summary_returns_objective_markdown_sections():
    with TestClient(app) as client:
        response = client.get("/api/doctor/summary/1?account_id=1")

    assert response.status_code == 200
    markdown = response.json()["markdown_summary"]
    assert "# Doctor-ready Summary" in markdown
    assert "## Adherence Status" in markdown
    assert "## Flagged Issues" in markdown
    assert "## Primary Scope for This Doctor" in markdown
    assert "## Secondary Context from Other Doctors" in markdown
    assert "Amlodipine" in markdown
    assert "睡眠" in markdown


def test_tcm_summary_uses_tcm_as_primary_and_western_care_as_secondary():
    with TestClient(app) as client:
        response = client.get("/api/doctor/summary/1?account_id=4")

    assert response.status_code == 200
    markdown = response.json()["markdown_summary"]
    primary_index = markdown.index("## Primary Scope for This Doctor")
    secondary_index = markdown.index("## Secondary Context from Other Doctors")
    assert "中醫" in markdown[primary_index:secondary_index]
    assert "Amlodipine" in markdown[secondary_index:]


def test_voice_endpoint_works_in_mock_mode_without_gpu():
    with TestClient(app) as client:
        response = client.post(
            "/api/patient/voice",
            data={"account_id": "2", "patient_id": "1"},
            files={"audio_file": ("sample.webm", b"fake audio", "audio/webm")},
        )

    assert response.status_code == 200
    data = response.json()
    assert "吃藥" in data["transcribed_text"]
    assert data["asr_profile"] == "mandarin"
    assert data["asr_source"] == "mock"
    assert data["asr_language"] == "zh-TW"
    assert data["agent_response_text"]
    assert data["agent_response_audio_url"] is None
    assert data["tts_source"] == "browser_fallback"


def test_off_topic_chat_gets_warm_redirect_without_sources():
    with TestClient(app) as client:
        response = client.post(
            "/api/patient/chat",
            json={"account_id": 2, "patient_id": 1, "text_message": "我昨天看了一部老電影，想到以前的朋友。"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["guardrail_triggered"] is False
    assert data["sources"] == []
    assert "用藥" in data["agent_response"] or "血壓" in data["agent_response"]
