import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app, startup_event

startup_event()
client = TestClient(app)


def test_login_and_auth():
    # 1. Login with demo investigator
    response = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["username"] == "investigator"
    token = data["access_token"]
    
    # 2. Get Profile
    headers = {"Authorization": f"Bearer {token}"}
    me_resp = client.get("/api/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["role"] == "Investigator"

def test_fir_creation_and_karnataka_validation():
    # Login
    login_resp = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test Invalid CrimeNo format
    invalid_fir = {
        "CrimeNo": "INVALID_123",
        "CaseNo": "202699999",
        "CrimeRegisteredDate": "2026-04-10",
        "PoliceStationName": "Cubbon Park",
        "DistrictName": "Bengaluru City",
        "BriefFacts": "Fictional FIR test"
    }
    bad_resp = client.post("/api/cases/firs", json=invalid_fir, headers=headers)
    assert bad_resp.status_code == 400
    
    import random
    rand_serial = f"{random.randint(10000, 99999)}"
    test_crime_no = f"1044300062026{rand_serial}"
    valid_fir = {
        "CrimeNo": test_crime_no,
        "CaseNo": f"2026{rand_serial}",
        "CrimeRegisteredDate": "2026-04-10",
        "PoliceStationName": "Cubbon Park",
        "DistrictName": "Bengaluru City",
        "BriefFacts": "Fictional valid 18-digit Crime Number test narrative.",
        "complainant_name": "S. Narayan",
        "accused_names": ["Kishore B."]
    }
    good_resp = client.post("/api/cases/firs", json=valid_fir, headers=headers)
    assert good_resp.status_code == 200
    assert good_resp.json()["CrimeNo"] == test_crime_no


def test_graph_and_analytics():
    login_resp = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Subgraph retrieval
    graph_resp = client.get("/api/graph/subgraph?depth=2", headers=headers)
    assert graph_resp.status_code == 200
    g_data = graph_resp.json()
    assert g_data["total_nodes"] > 10
    assert g_data["total_edges"] > 10
    
    # Influencer ranking
    inf_resp = client.get("/api/analytics/influencers", headers=headers)
    assert inf_resp.status_code == 200
    influencers = inf_resp.json()
    assert len(influencers) > 0
    assert "composite_score" in influencers[0]
    
    # Anomalies
    anom_resp = client.get("/api/analytics/anomalies", headers=headers)
    assert anom_resp.status_code == 200
    anomalies = anom_resp.json()
    assert len(anomalies) > 0

def test_hash_chain_tamper_detection():
    # Login as Admin
    login_resp = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Verify hash chain integrity
    verify_resp = client.get("/api/audit/verify", headers=headers)
    assert verify_resp.status_code == 200
    res = verify_resp.json()
    assert res["status"] == "VALID"
    assert res["chain_length"] > 0


def test_public_registration_cannot_assign_privileged_role():
    import uuid
    username = f"student_{uuid.uuid4().hex[:8]}"
    response = client.post("/api/auth/register", json={
        "username": username,
        "email": f"{username}@example.edu",
        "full_name": "College Test User",
        "password": "CollegeDemoPass123!",
        "role": "Admin",
    })
    assert response.status_code == 200
    assert response.json()["role"] == "Investigator"


def test_report_requires_authentication():
    response = client.get("/api/reports/generate/1")
    assert response.status_code == 401
