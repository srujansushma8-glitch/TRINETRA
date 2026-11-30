import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app, startup_event

startup_event()
client = TestClient(app)

def test_rbac_matrix():
    # Login as Investigator
    r_inv = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert r_inv.status_code == 200
    inv_token = r_inv.json()["access_token"]
    inv_h = {"Authorization": f"Bearer {inv_token}"}

    # Login as Supervisor
    r_sup = client.post("/api/auth/login", data={"username": "supervisor", "password": "supervisor123"})
    assert r_sup.status_code == 200
    sup_token = r_sup.json()["access_token"]
    sup_h = {"Authorization": f"Bearer {sup_token}"}

    # Ensure candidates are populated
    client.get("/api/entities/candidates", headers=inv_h)

    # 1. Investigator attempt on merge -> 403
    r = client.post("/api/entities/merge/2?action=APPROVE", headers=inv_h)
    assert r.status_code == 403, "Investigator must be denied entity merge"

    # 2. Investigator attempt on cross-case linkages -> 403
    r = client.get("/api/cases/cross-linkages", headers=inv_h)
    assert r.status_code == 403, "Investigator must be denied cross-linkages"

    # 3. Supervisor allowed on merge -> 200
    r = client.post("/api/entities/merge/2?action=APPROVE", headers=sup_h)
    assert r.status_code == 200, "Supervisor must be permitted to approve merge"

    # 4. Supervisor allowed on cross-case linkages -> 200
    r = client.get("/api/cases/cross-linkages", headers=sup_h)
    assert r.status_code == 200, "Supervisor must be permitted cross-linkages"

    # 5. Investigator denied audit verification -> 403
    r = client.get("/api/audit/verify", headers=inv_h)
    assert r.status_code == 403, "Investigator must be denied audit verify"

    # 6. Supervisor permitted audit verification -> 200
    r = client.get("/api/audit/verify", headers=sup_h)
    assert r.status_code == 200, "Supervisor must be permitted audit verify"

if __name__ == "__main__":
    test_rbac_matrix()
