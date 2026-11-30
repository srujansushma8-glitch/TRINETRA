import os
import sys
import io
import pytest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app.main import app, startup_event
from app.config import settings

startup_event()
client = TestClient(app)

@pytest.fixture(scope="module")
def auth_headers():
    res = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="module")
def supervisor_headers():
    res = client.post("/api/auth/login", data={"username": "supervisor", "password": "supervisor123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_evidence_upload_valid_cdr_csv(auth_headers):
    csv_content = (
        "caller_number,receiver_number,timestamp,duration_sec,cell_tower_id\n"
        "9886011111,9886022222,2026-04-10 14:00:00,120,TOWER-KOR-01\n"
        "9886022222,9886033333,2026-04-10 14:30:00,45,TOWER-IND-02\n"
    ).encode("utf-8")
    
    file_tuple = ("test_cdr.csv", io.BytesIO(csv_content), "text/csv")
    res = client.post(
        "/api/ingestion/upload",
        headers=auth_headers,
        data={"case_id": 1, "file_type": "CDR_CSV"},
        files={"file": file_tuple}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "PROCESSED"
    assert data["entities_extracted_count"] >= 3
    assert "file_hash" in data
    assert len(data["file_hash"]) == 64

def test_evidence_upload_valid_bank_csv(auth_headers):
    csv_content = (
        "from_account,to_account,amount,txn_type,timestamp,ref_no\n"
        "987654321111,987654322222,250000.00,IMPS,2026-04-10 15:00:00,TXN8899001\n"
        "987654322222,987654323333,180000.00,RTGS,2026-04-10 16:00:00,TXN8899002\n"
    ).encode("utf-8")
    
    file_tuple = ("test_bank.csv", io.BytesIO(csv_content), "text/csv")
    res = client.post(
        "/api/ingestion/upload",
        headers=auth_headers,
        data={"case_id": 1, "file_type": "BANK_CSV"},
        files={"file": file_tuple}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "PROCESSED"
    assert data["entities_extracted_count"] >= 3
    assert len(data["file_hash"]) == 64

def test_evidence_upload_missing_required_columns(auth_headers):
    csv_content = "some_random_col,another_col\n1,2\n".encode("utf-8")
    file_tuple = ("bad_columns.csv", io.BytesIO(csv_content), "text/csv")
    res = client.post(
        "/api/ingestion/upload",
        headers=auth_headers,
        data={"case_id": 1, "file_type": "CDR_CSV"},
        files={"file": file_tuple}
    )
    assert res.status_code == 422
    assert "missing required columns" in res.json()["detail"].lower()

def test_evidence_upload_invalid_pdf_content(auth_headers):
    fake_pdf = b"NOT_A_REAL_PDF_HEADER"
    file_tuple = ("fake.pdf", io.BytesIO(fake_pdf), "application/pdf")
    res = client.post(
        "/api/ingestion/upload",
        headers=auth_headers,
        data={"case_id": 1, "file_type": "FIR_PDF"},
        files={"file": file_tuple}
    )
    assert res.status_code == 400
    assert "not a valid pdf" in res.json()["detail"].lower()

def test_evidence_upload_path_traversal_sanitization(auth_headers):
    csv_content = (
        "caller_number,receiver_number,timestamp,duration_sec\n"
        "9886011111,9886022222,2026-04-10 14:00:00,60\n"
    ).encode("utf-8")
    # Malicious filename attempting directory traversal
    file_tuple = ("../../../../etc/passwd.csv", io.BytesIO(csv_content), "text/csv")
    res = client.post(
        "/api/ingestion/upload",
        headers=auth_headers,
        data={"case_id": 1, "file_type": "CDR_CSV"},
        files={"file": file_tuple}
    )
    assert res.status_code == 200
    # Verified filename is cleaned
    assert ".." not in res.json()["file_name"]
    assert "/" not in res.json()["file_name"]
    assert "\\" not in res.json()["file_name"]

def test_evidence_upload_unauthorized_case_access():
    # Register a new investigator who is not assigned to Case 1
    new_user = {
        "username": "unassigned_inv",
        "email": "unassigned@police.kar.gov.in",
        "full_name": "Unassigned Officer",
        "password": "Password123!",
        "badge_number": "KAR-POL-9999"
    }
    client.post("/api/auth/register", json=new_user)
    login_res = client.post("/api/auth/login", data={"username": "unassigned_inv", "password": "Password123!"})
    token = login_res.json()["access_token"]
    unassigned_h = {"Authorization": f"Bearer {token}"}

    csv_content = "caller_number,receiver_number,timestamp,duration_sec\n9886011111,9886022222,2026-04-10 14:00:00,60\n".encode("utf-8")
    file_tuple = ("test.csv", io.BytesIO(csv_content), "text/csv")
    
    # Attempt upload on Case 1 (assigned to officer id 1)
    res = client.post(
        "/api/ingestion/upload",
        headers=unassigned_h,
        data={"case_id": 1, "file_type": "CDR_CSV"},
        files={"file": file_tuple}
    )
    assert res.status_code == 403
    assert "not assigned to this case" in res.json()["detail"].lower()

