import pytest
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app.main import app, startup_event
from app.services.nlp_service import NLPService
from app.services.analytics_service import AnalyticsService
from app.services.timeline_service import TimelineService
from app.services.graph_service import knowledge_graph

@pytest.fixture(scope="module")
def client():
    startup_event()
    return TestClient(app)

@pytest.fixture(scope="module")
def investigator_token(client):
    r = client.post("/api/auth/login", data={"username": "investigator", "password": "investigator123"})
    assert r.status_code == 200
    return r.json()["access_token"]

def test_entity_resolution_scoring_safeguards():
    nlp = NLPService()
    
    # 1. False positive protection: common surname should NOT falsely match different first names
    score_surname = nlp.resolve_person_identity("Ramesh Kumar", "Suresh Kumar")
    assert score_surname <= 0.15, f"Expected <= 0.15 but got {score_surname}"
    
    # 2. Known alias / nickname match
    score_alias = nlp.resolve_person_identity("Vicky Malhotra", "Vikram Malhotra")
    assert score_alias >= 0.86, f"Expected >= 0.86 but got {score_alias}"
    
    # 3. Initial + Surname match
    score_initial = nlp.resolve_person_identity("V. Malhotra", "Vikram Malhotra")
    assert score_initial >= 0.80, f"Expected >= 0.80 but got {score_initial}"
    
    # 4. Exact match
    score_exact = nlp.resolve_person_identity("Vikram Malhotra", "Vikram Malhotra")
    assert score_exact == 1.0

def test_nlp_entity_extraction_patterns():
    nlp = NLPService()
    text = (
        "Accused Tariq Ali (PAN: ABCDE1234F, Aadhaar: 2345 6789 9012) driving vehicle KA04MH1234 "
        "received Rs 5,50,000 on account 123456789012 and called 9886012345."
    )
    entities = nlp.extract_entities(text)
    
    # Check phone
    phones = [p["value"] for p in entities["phones"]]
    assert "9886012345" in phones
    
    # Check vehicle
    vehicles = [v["value"] for v in entities["vehicles"]]
    assert "KA04MH1234" in vehicles
    
    # Check bank account
    accounts = [b["value"] for b in entities["bank_accounts"]]
    assert "123456789012" in accounts
    
    # Check amounts
    amounts = [a["value"] for a in entities["amounts"]]
    assert 550000.0 in amounts
    
    # Check ID documents (PAN & Aadhaar)
    id_types = [i["type"] for i in entities["ids"]]
    id_values = [i["value"] for i in entities["ids"]]
    assert "PAN" in id_types
    assert "ABCDE1234F" in id_values

def test_shortest_path_endpoint(client, investigator_token):
    headers = {"Authorization": f"Bearer {investigator_token}"}
    
    # Query path between two connected entities in seeded graph
    # Vikram Malhotra and phone 9886012345
    r = client.get("/api/graph/path?source=PERSON-VIKRAM_MALHOTRA&target=9886012345", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["found"] is True
    assert data["total_hops"] >= 1
    assert len(data["path_nodes"]) >= 2
    assert len(data["path_edges"]) >= 1
    assert "disclaimer" in data
    assert "Section 65B" in data["disclaimer"]
    assert "hop" in data["narrative_explanation"].lower() or "chain" in data["narrative_explanation"].lower()

def test_shortest_path_disconnected_nodes(client, investigator_token):
    headers = {"Authorization": f"Bearer {investigator_token}"}
    
    # Add a temporary isolated node to graph
    knowledge_graph.graph.add_node("ISOLATED_TEST_NODE_999", type="TEST", label="Isolated Node")
    
    r = client.get("/api/graph/path?source=ISOLATED_TEST_NODE_999&target=PERSON-VIKRAM_MALHOTRA", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["found"] is False
    assert data["total_hops"] == 0
    assert len(data["path_nodes"]) == 0

def test_anomaly_detection_and_disclaimer():
    analytics = AnalyticsService()
    anomalies = analytics.detect_anomalies()
    assert isinstance(anomalies, list)
    assert len(anomalies) > 0
    
    # Verify that each anomaly includes required fields and disclaimers
    for anom in anomalies:
        assert "type" in anom
        assert "severity" in anom
        assert "evidence" in anom
        assert "disclaimer" in anom
        assert "decision-support" in anom["disclaimer"].lower() or "not constitute judicial proof" in anom["disclaimer"].lower()

def test_timeline_cross_source_correlation():
    timeline_service = TimelineService()
    events = timeline_service.get_chronological_timeline()
    assert isinstance(events, list)
    assert len(events) > 0
    
    # Check that events have is_correlated flag and correlation_tag
    has_correlation_attribute = False
    for ev in events:
        if "is_correlated" in ev:
            has_correlation_attribute = True
            if ev["is_correlated"]:
                assert "correlation_tag" in ev
                assert ev["correlation_tag"] is not None
    assert has_correlation_attribute, "Events should feature cross-source correlation tracking"
