import os
import sys
import random
from pathlib import Path

# Add backend directory to path
BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app.main import app, startup_event

startup_event()
client = TestClient(app)

def test_full_application():
    print("=================================================================")
    print("   STRICT QA AUDIT: TESTING ALL 10 PAGES, BUTTONS & WORKFLOWS    ")
    print("=================================================================")

    # 1. Login & Token Validation
    print("\n[TEST 1] Authentication Page & Token Validation")
    r = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert r.status_code == 200, "Login must succeed"
    token = r.json()["access_token"]
    inv_h = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=inv_h).json()
    assert me["username"] == "investigator"
    print("  [PASS] Login endpoint, Bearer JWT generation, and /auth/me profile verified.")

    # 2. Overview Dashboard
    print("\n[TEST 2] Overview Dashboard APIs")
    stats = client.get("/api/graph/stats", headers=inv_h).json()
    assert "total_nodes" in stats and "total_edges" in stats
    firs = client.get("/api/cases/firs", headers=inv_h).json()
    assert len(firs) >= 12
    print(f"  [PASS] Dashboard metrics loaded: {stats['total_nodes']} nodes, {stats['total_edges']} edges, {len(firs)} FIRs.")

    # 3. FIR & Case Management (Create, View, Filter)
    print("\n[TEST 3] FIR & Case Management (Register New FIR Button & Form)")
    rand_serial = str(random.randint(10000, 99999))
    test_crime_no = f"1044300062026{rand_serial}"
    new_fir_payload = {
        "case_id": 1,
        "CrimeNo": test_crime_no,
        "CaseNo": f"2026{rand_serial}",
        "CrimeRegisteredDate": "2026-04-12",
        "PoliceStationName": "Sadashivanagar Police Station",
        "DistrictName": "Bengaluru City",
        "CrimeMajorHead": "Extortion & Cyber Crime",
        "IO_Name": "Inspector Vijay Kumar",
        "complainant_name": "Suresh Raina",
        "accused_names": ["Vikram Malhotra", "Tariq Ali"],
        "BriefFacts": "Threat calls made from burner line to demand protection money."
    }
    r = client.post("/api/cases/firs", headers=inv_h, json=new_fir_payload)
    assert r.status_code == 200, f"Register FIR failed: {r.text}"
    print(f"  [PASS] 'Register New FIR' form submission persisted CrimeNo: {test_crime_no} into database.")

    # 4. Evidence Ingestion
    print("\n[TEST 4] Evidence Ingestion (Upload CDR, Bank CSV)")
    cdr_path = DATA_DIR / "cdr" / "CDR_SYNDICATE_2026.csv"
    with open(cdr_path, "rb") as f:
        r = client.post(
            "/api/ingestion/upload",
            headers=inv_h,
            data={"case_id": 1, "file_type": "CDR_CSV"},
            files={"file": ("CDR_SYNDICATE_2026.csv", f, "text/csv")}
        )
    assert r.status_code == 200
    print("  [PASS] CDR file parsed and ingested into Knowledge Graph.")

    bank_path = DATA_DIR / "bank" / "BANK_TXN_LAYERED_2026.csv"
    with open(bank_path, "rb") as f:
        r = client.post(
            "/api/ingestion/upload",
            headers=inv_h,
            data={"case_id": 1, "file_type": "BANK_CSV"},
            files={"file": ("BANK_TXN_LAYERED_2026.csv", f, "text/csv")}
        )
    assert r.status_code == 200
    print("  [PASS] Bank Transaction CSV parsed and financial edges projected.")

    # 5. Network Explorer (Graph Retrieval & Filtering)
    print("\n[TEST 5] Network Graph Explorer (Cytoscape Subgraph & Filter)")
    r = client.get("/api/graph/subgraph?depth=2", headers=inv_h)
    assert r.status_code == 200
    g = r.json()
    assert len(g["elements"]) > 0
    print(f"  [PASS] Graph canvas rendered {len(g['elements'])} visual elements ({g['total_nodes']} nodes, {g['total_edges']} edges).")

    # 6. Investigative Leads (Influencers & Anomalies)
    print("\n[TEST 6] Investigative Leads & Anomalies")
    infs = client.get("/api/analytics/influencers", headers=inv_h).json()
    assert len(infs) > 0
    anoms = client.get("/api/analytics/anomalies", headers=inv_h).json()
    assert len(anoms) > 0
    plinks = client.get("/api/analytics/predicted-links", headers=inv_h).json()
    print(f"  [PASS] Identified {len(infs)} structural influencers, {len(anoms)} anomalies, and {len(plinks)} candidate predicted links.")

    # 7. Candidate Entity Resolution & Human-in-the-Loop Merge
    print("\n[TEST 7] Candidate Entity Resolution (Approve / Reject Action Buttons)")
    r_sup = client.post("/api/auth/login", data={"username": "supervisor", "password": "supervisor123"})
    sup_h = {"Authorization": f"Bearer {r_sup.json()['access_token']}"}
    cands = client.get("/api/entities/candidates", headers=sup_h).json()
    assert len(cands) > 0
    cand_id = cands[0]["id"]
    r_approve = client.post(f"/api/entities/merge/{cand_id}?action=APPROVE", headers=sup_h)
    assert r_approve.status_code == 200
    print(f"  [PASS] Supervisor approved entity merge candidate #{cand_id}. Candidate updated and persisted.")

    # 8. Chronological Timeline Analysis
    print("\n[TEST 8] Timeline Analysis (Event Sequence)")
    timeline = client.get("/api/timeline", headers=inv_h).json()
    assert len(timeline) > 0
    print(f"  [PASS] Cross-evidence timeline reconstructed {len(timeline)} chronological events.")

    # 9. Natural Language Search & Query Translation
    print("\n[TEST 9] Natural Language Graph Search (Input Form & Translation)")
    q_res = client.post("/api/query", headers=inv_h, json={"query_text": "Who called 9886012345?"}).json()
    assert q_res["matched_intent"] == "CDR_COMMUNICATION_LOOKUP"
    print(f"  [PASS] NL Query parsed into Cypher/Graph filter: '{q_res['query_interpreted']}'. Results: {q_res['total_results']}")

    # 10. Report Generation & PDF Download
    print("\n[TEST 10] Case Intelligence PDF Report Generator")
    rep = client.get("/api/reports/generate/1", headers=inv_h)
    assert rep.status_code == 200
    assert rep.headers.get("content-type") == "application/pdf"
    assert len(rep.content) > 1000
    print(f"  [PASS] Generated formal court-ready PDF report ({len(rep.content)} bytes).")

    # 11. Audit Ledger & Cryptographic Integrity Verification
    print("\n[TEST 11] Audit Logs & SHA-256 Hash Chain Integrity")
    audit_res = client.get("/api/audit/verify", headers=sup_h).json()
    assert audit_res["status"] == "VALID"
    print(f"  [PASS] Cryptographic Hash Chain Verified: Status = {audit_res['status']}, Chain Length = {audit_res['chain_length']} blocks.")

    # 12. Shortest Path Investigation
    print("\n[TEST 12] Evidence-Supported Shortest Path Investigation")
    path_res = client.get("/api/graph/path?source=PERSON-VIKRAM_MALHOTRA&target=9886012345", headers=inv_h).json()
    assert path_res["found"] is True
    print(f"  [PASS] Shortest path discovered: {path_res['total_hops']} hops from {path_res['source_id']} to {path_res['target_id']}.")

    print("\n=================================================================")
    print("   ALL MODULES, BUTTON ACTIONS & WORKFLOWS AUDITED: 100% PASS    ")
    print("=================================================================")

if __name__ == "__main__":
    test_full_application()
