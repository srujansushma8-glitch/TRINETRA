import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Determine whether to use HTTP requests or FastAPI TestClient
BASE_URL = os.getenv("TRINETRA_BASE_URL")
client = None

if BASE_URL:
    import requests
    class RequestsAdapter:
        def __init__(self, base_url):
            self.base_url = base_url.rstrip("/")
        def post(self, path, **kwargs):
            return requests.post(f"{self.base_url}{path}", **kwargs)
        def get(self, path, **kwargs):
            return requests.get(f"{self.base_url}{path}", **kwargs)
    client = RequestsAdapter(BASE_URL)
else:
    from fastapi.testclient import TestClient
    from app.main import app, startup_event
    startup_event()
    client = TestClient(app)

def run_workflow():
    print("Step 1: Authenticate as Investigator")
    r = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert r.status_code == 200, f"Login failed: {r.text}"
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("  Authenticated as:", r.json()["user"]["full_name"], "(Badge:", r.json()["user"]["badge_number"], ")")

    print("\nStep 2: Upload CDR Evidence File")
    cdr_path = DATA_DIR / "cdr" / "CDR_SYNDICATE_2026.csv"
    with open(cdr_path, "rb") as f:
        r = client.post(
            "/api/ingestion/upload",
            headers=headers,
            data={"case_id": 1, "file_type": "CDR_CSV"},
            files={"file": ("CDR_SYNDICATE_2026.csv", f, "text/csv")}
        )
    assert r.status_code == 200, f"CDR upload failed: {r.text}"
    print("  Ingestion processed successfully:", r.json()["entities_extracted_count"], "entities extracted.")

    print("\nStep 3: Upload Bank Layering Evidence File")
    bank_path = DATA_DIR / "bank" / "BANK_TXN_LAYERED_2026.csv"
    with open(bank_path, "rb") as f:
        r = client.post(
            "/api/ingestion/upload",
            headers=headers,
            data={"case_id": 1, "file_type": "BANK_CSV"},
            files={"file": ("BANK_TXN_LAYERED_2026.csv", f, "text/csv")}
        )
    assert r.status_code == 200, f"Bank upload failed: {r.text}"
    print("  Ingestion processed successfully:", r.json()["entities_extracted_count"], "bank accounts linked.")

    print("\nStep 4: Retrieve and Inspect Knowledge Graph")
    r = client.get("/api/graph/subgraph?depth=2", headers=headers)
    assert r.status_code == 200
    g = r.json()
    print("  Graph successfully loaded:", g["total_nodes"], "nodes and", g["total_edges"], "edges.")

    print("\nStep 5: Inspect Centrality Influencers")
    r = client.get("/api/analytics/influencers", headers=headers)
    assert r.status_code == 200
    top_inf = r.json()[0]
    print("  Top Influencer:", top_inf["name"], "| Score:", top_inf["composite_score"], "| Significance:", top_inf["reason"])

    print("\nStep 6: Inspect Behavioral Anomalies")
    r = client.get("/api/analytics/anomalies", headers=headers)
    assert r.status_code == 200
    print("  Detected Anomalies:", len(r.json()), "flagged records.")
    for a in r.json()[:2]:
        print("   -", a["type"], "| Severity:", a["severity"], "| Evidence:", a["evidence"])

    print("\nStep 7: Generate and Download Official Intelligence PDF Dossier")
    r = client.get("/api/reports/generate/1", headers=headers)
    assert r.status_code == 200
    assert len(r.content) > 1000
    print("  Report downloaded successfully:", len(r.content), "bytes.")

    print("\nStep 8: Authenticate as Administrator & Verify Audit Hash Chain")
    r_admin = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    assert r_admin.status_code == 200
    admin_token = r_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    r_audit = client.get("/api/audit/verify", headers=admin_headers)
    audit_data = r_audit.json()
    print("  Audit Ledger Status:", audit_data["status"], "| Total Chained Blocks:", audit_data["chain_length"])
    assert audit_data["status"] == "VALID"

    print("\n===========================================================")
    print("   COMPLETE END-TO-END WORKFLOW SUCCEEDED WITH ZERO ERRORS ")
    print("===========================================================")

if __name__ == "__main__":
    run_workflow()
