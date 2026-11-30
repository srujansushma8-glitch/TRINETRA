import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_headers():
    res = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="module")
def investigator_headers():
    res = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_case_lifecycle_and_notes(investigator_headers):
    unique_suffix = uuid.uuid4().hex[:6]
    case_num = f"CASE-TEST-{unique_suffix}"
    # 1. Create a Case
    case_payload = {
        "case_number": case_num,
        "case_title": f"Test Operation Falcon {unique_suffix}",
        "description": "Integration test for case lifecycle and docket notes.",
        "status": "Under Investigation",
        "priority": "High"
    }
    r_create = client.post("/api/cases", json=case_payload, headers=investigator_headers)
    assert r_create.status_code == 200
    case_data = r_create.json()
    case_id = case_data["id"]
    assert case_data["case_number"] == case_num

    # 2. Add an Investigator Note
    note_payload = {"note_text": "Field surveillance established connection between subjects at Koramangala."}
    r_note = client.post(f"/api/cases/{case_id}/notes", json=note_payload, headers=investigator_headers)
    assert r_note.status_code == 200
    note_data = r_note.json()
    assert note_data["note_text"] == note_payload["note_text"]

    # 3. Retrieve Case Notes
    r_notes_list = client.get(f"/api/cases/{case_id}/notes", headers=investigator_headers)
    assert r_notes_list.status_code == 200
    assert len(r_notes_list.json()) >= 1

    # 4. Retrieve Full Docket
    r_docket = client.get(f"/api/cases/{case_id}/docket", headers=investigator_headers)
    assert r_docket.status_code == 200
    docket = r_docket.json()
    assert docket["case"]["case_number"] == case_num
    assert docket["total_notes"] >= 1

    # 5. Update Case
    update_payload = {"status": "Evidence Analysis", "priority": "Critical"}
    r_update = client.put(f"/api/cases/{case_id}", json=update_payload, headers=investigator_headers)
    assert r_update.status_code == 200
    assert r_update.json()["status"] == "Evidence Analysis"

def test_investigative_leads_generation_and_review(investigator_headers):
    # Generate leads on Case 1
    r_gen = client.post("/api/analytics/leads/generate/1", headers=investigator_headers)
    assert r_gen.status_code == 200
    assert "count" in r_gen.json()

    # Retrieve leads
    r_leads = client.get("/api/analytics/leads?case_id=1", headers=investigator_headers)
    assert r_leads.status_code == 200
    leads = r_leads.json()
    assert len(leads) > 0

    first_lead = leads[0]
    lead_id = first_lead["id"]
    assert "confidence_score" in first_lead
    assert "detected_pattern" in first_lead
    assert "recommended_verification_steps" in first_lead

    # Review lead (Approve)
    review_payload = {
        "review_status": "APPROVED",
        "review_notes": "Corroborated with bank branch manager statement."
    }
    r_review = client.put(f"/api/analytics/leads/{lead_id}/review", json=review_payload, headers=investigator_headers)
    assert r_review.status_code == 200
    assert r_review.json()["status"] == "APPROVED"

def test_user_management_by_admin(admin_headers):
    unique_suffix = uuid.uuid4().hex[:6]
    # Admin lists users
    r_list = client.get("/api/auth/users", headers=admin_headers)
    assert r_list.status_code == 200
    users = r_list.json()
    assert len(users) >= 3

    # Admin provisions new investigator
    new_user = {
        "username": f"officer_{unique_suffix}",
        "email": f"officer_{unique_suffix}@police.kar.gov.in",
        "full_name": f"Sub-Inspector Priya {unique_suffix}",
        "badge_number": f"KAR-POL-{unique_suffix[:4]}",
        "role": "Investigator",
        "password": "SecurePassword123!"
    }
    r_prov = client.post("/api/auth/users", json=new_user, headers=admin_headers)
    assert r_prov.status_code == 200
    created = r_prov.json()
    created_id = created["id"]
    assert created["role"] == "Investigator"

    # Toggle active status
    r_status = client.put(f"/api/auth/users/{created_id}/status", json={"is_active": False}, headers=admin_headers)
    assert r_status.status_code == 200

    # Reset password
    r_reset = client.post(f"/api/auth/users/{created_id}/reset-password", json={"new_password": "NewSecretPass456!"}, headers=admin_headers)
    assert r_reset.status_code == 200
