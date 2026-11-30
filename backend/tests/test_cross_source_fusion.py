import io
import sys
from pathlib import Path
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app.main import app, startup_event


@pytest.fixture(scope="module")
def client():
    startup_event()
    return TestClient(app)


@pytest.fixture(scope="module")
def auth_headers(client):
    res = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_four_source_cross_intelligence_fusion(client, auth_headers):
    """Verify the Knowledge Graph identifies the same people and accounts across FIR, CDR, Bank, and Surveillance."""
    res = client.get("/api/analytics/cross-source", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()

    # All 4 data sources must be active
    assert set(data["sources_active"]) == {"FIR", "CDR", "BANK", "SURVEILLANCE"}
    assert data["source_summary"]["FIR"]["records"] >= 12
    assert data["source_summary"]["CDR"]["edges"] >= 100
    assert data["source_summary"]["BANK"]["records"] >= 8
    assert data["source_summary"]["SURVEILLANCE"]["records"] >= 10

    # Key syndicate members must be identified across all 4 sources
    persons_by_name = {p["name"]: p for p in data["matched_persons"]}
    for expected_person in [
        "Vikram Malhotra",
        "Sameer Khan",
        "Ananya Deshmukh",
        "Tariq Ali",
        "Rajesh Gowda",
        "Deepak Salian",
        "Imran Qureshi",
        "Karthik Verma",
    ]:
        assert expected_person in persons_by_name, f"{expected_person} missing from cross-source correlation"
        p = persons_by_name[expected_person]
        assert p["source_count"] == 4, f"Expected 4/4 sources for {expected_person}, got {p['sources']}"
        assert set(p["sources"]) == {"FIR", "CDR", "BANK", "SURVEILLANCE"}
        assert len(p["firs"]) >= 1
        assert p["cdr_call_count"] >= 1
        assert len(p["bank_accounts"]) >= 1
        assert len(p["surveillance_reports"]) >= 1

    # Key bank accounts must be linked across Bank, FIR, CDR (via holder), and Surveillance
    accounts_by_id = {a["account_id"]: a for a in data["matched_accounts"]}
    for acc_id in ["987654321001", "987654321002", "987654321003", "987654321004", "987654321005"]:
        assert acc_id in accounts_by_id
        acc = accounts_by_id[acc_id]
        assert acc["source_count"] == 4, f"Expected 4/4 sources for A/C {acc_id}, got {acc['sources']}"
        assert len(acc["holders"]) >= 1
        assert len(acc["surveillance_reports"]) >= 1
        assert acc["txn_count"] >= 1


def test_cross_source_shortest_paths(client, auth_headers):
    """Verify Bank accounts are fully bridged with FIRs, CDRs, Persons, Vehicles, and Surveillance Reports."""
    path_pairs = [
        ("PERSON-VIKRAM_MALHOTRA", "987654321001"),
        ("SURV-BLR-2026-001", "987654321006"),
        ("FIR-104430006202600001", "987654321008"),
        ("9886012354", "KA-01-AB-1234"),
    ]
    for src, tgt in path_pairs:
        res = client.get(f"/api/graph/path?source={src}&target={tgt}", headers=auth_headers)
        assert res.status_code == 200
        payload = res.json()
        assert payload["found"] is True, f"Expected connected pathway between {src} and {tgt}"
        assert payload["total_hops"] >= 1
        assert len(payload["path_edges"]) == payload["total_hops"]


def test_surveillance_csv_upload_and_projection(client, auth_headers):
    """Verify live ingestion of a Surveillance CSV links into existing people, phones, accounts, and vehicles."""
    csv_content = (
        "report_id,timestamp,surveillance_type,location,cell_tower_id,subjects_observed,phones_intercepted,accounts_observed,vehicles_sighted,officer_unit,summary\n"
        "SURV-TEST-2026-999,2026-04-11 18:15:00,FIELD_TAIL_ANPR,Koramangala Police Station,TWR-BLR-KRM-01,"
        "Vikram Malhotra; Sameer Khan,9886012345; 9886012346,987654321001; 987654321004,KA-01-AB-1234,"
        "CCB Night Surveillance,Observed Vikram Malhotra and Sameer Khan exchanging cash ledgers near Koramangala.\n"
    ).encode("utf-8")

    res = client.post(
        "/api/ingestion/upload",
        headers=auth_headers,
        data={"case_id": 1, "file_type": "SURVEILLANCE_CSV"},
        files={"file": ("test_surveillance.csv", io.BytesIO(csv_content), "text/csv")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "PROCESSED"
    assert body["summary"]["reports_ingested"] == 1
    assert body["summary"]["subjects_sighted"] == 2
    assert body["summary"]["accounts_observed"] == 2

    # Confirm newly ingested surveillance node links to Account 987654321001 in graph
    path_res = client.get(
        "/api/graph/path?source=SURV-TEST-2026-999&target=987654321001",
        headers=auth_headers,
    )
    assert path_res.status_code == 200
    assert path_res.json()["found"] is True


def test_timeline_includes_and_correlates_surveillance(client, auth_headers):
    """Verify timeline fuses FIR, CDR, Bank, and Surveillance events with temporal cross-source correlations."""
    res = client.get("/api/timeline", headers=auth_headers)
    assert res.status_code == 200
    events = res.json()

    event_types = {e["event_type"] for e in events}
    assert {"FIR_REGISTRATION", "CDR_CALL", "BANK_TRANSFER", "SURVEILLANCE_REPORT"}.issubset(event_types)

    correlated_surv = [
        e for e in events
        if e["event_type"] == "SURVEILLANCE_REPORT" and e.get("is_correlated") is True
    ]
    assert len(correlated_surv) >= 3, "Expected multiple surveillance sightings correlated with same-day transfers/FIRs/calls"


def test_nl_queries_for_four_sources(client, auth_headers):
    """Verify NL search supports cross-source fusion, surveillance reports, and vehicle tracing."""
    r1 = client.post("/api/query", headers=auth_headers, json={"query_text": "Cross-source matches"})
    assert r1.status_code == 200
    assert r1.json()["matched_intent"] == "CROSS_SOURCE_CORRELATION"
    assert r1.json()["total_results"] >= 6

    r2 = client.post("/api/query", headers=auth_headers, json={"query_text": "Surveillance reports"})
    assert r2.status_code == 200
    assert r2.json()["matched_intent"] == "SURVEILLANCE_REPORT_LOOKUP"
    assert r2.json()["total_results"] >= 10

    r3 = client.post("/api/query", headers=auth_headers, json={"query_text": "Vehicle KA-01-AB-1234"})
    assert r3.status_code == 200
    assert r3.json()["total_results"] >= 4
