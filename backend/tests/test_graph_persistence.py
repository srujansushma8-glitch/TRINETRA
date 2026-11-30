import sys
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base
from app.models import GraphNode, GraphEdge, CaseMaster, ComplainantDetails, Accused
from app.services.graph_service import GraphService
from app.services.fir_service import FIRService

def get_test_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()

def test_graph_nodes_and_edges_persisted_in_db():
    db = get_test_db()
    g_service = GraphService()

    # Add entity with db session
    g_service.add_entity("PERSON-TEST-ALICE", "Person", "Alice Sharma", metadata={"role": "Suspect"}, db=db)
    g_service.add_entity("PHONE-9886099999", "PhoneNumber", "9886099999", db=db)

    # Verify nodes in database
    alice_node = db.query(GraphNode).filter(GraphNode.id == "PERSON-TEST-ALICE").first()
    assert alice_node is not None
    assert alice_node.name == "Alice Sharma"
    assert alice_node.label == "Person"

    # Add relationship with db session
    g_service.add_relationship(
        source_id="PERSON-TEST-ALICE",
        target_id="PHONE-9886099999",
        rel_type="OWNS",
        source_record="FIR_TEST_001",
        confidence=0.98,
        metadata={"carrier": "JIO"},
        db=db
    )

    # Verify edge in database
    edge_rec = db.query(GraphEdge).filter(
        GraphEdge.source_id == "PERSON-TEST-ALICE",
        GraphEdge.target_id == "PHONE-9886099999"
    ).first()
    assert edge_rec is not None
    assert edge_rec.rel_type == "OWNS"
    assert edge_rec.confidence == 0.98

def test_graph_reload_from_db():
    db = get_test_db()
    g_service = GraphService()

    # Populate in DB
    g_service.add_entity("ACCOUNT-112233", "BankAccount", "A/C 2233", db=db)
    g_service.add_entity("ACCOUNT-445566", "BankAccount", "A/C 5566", db=db)
    g_service.add_relationship(
        "ACCOUNT-112233", "ACCOUNT-445566", "TRANSFERRED_TO",
        source_record="BANK_CSV", confidence=1.0, metadata={"amount": 75000.0, "ref_no": "REF-ABC-1"},
        db=db
    )

    # Clear in-memory graph
    g_service.clear()
    assert len(g_service.graph.nodes) == 0
    assert len(g_service.graph.edges) == 0

    # Rehydrate from SQLite database
    stats = g_service.load_from_db(db)
    assert stats["nodes_loaded"] >= 2
    assert stats["edges_loaded"] >= 1
    assert g_service.graph.has_node("ACCOUNT-112233")
    assert g_service.graph.has_node("ACCOUNT-445566")
    assert g_service.graph.has_edge("ACCOUNT-112233", "ACCOUNT-445566")

def test_duplicate_relationship_prevention():
    db = get_test_db()
    g_service = GraphService()

    # Add the exact same call edge twice
    g_service.add_entity("9886011111", "PhoneNumber", "9886011111", db=db)
    g_service.add_entity("9886022222", "PhoneNumber", "9886022222", db=db)

    # First insertion
    g_service.add_relationship(
        "9886011111", "9886022222", "CALLED",
        source_record="CDR_A.csv", confidence=0.98,
        metadata={"timestamp": "2026-04-10 10:00:00", "duration_sec": 30},
        db=db
    )

    # Duplicate insertion of identical record
    g_service.add_relationship(
        "9886011111", "9886022222", "CALLED",
        source_record="CDR_A.csv", confidence=0.98,
        metadata={"timestamp": "2026-04-10 10:00:00", "duration_sec": 30},
        db=db
    )

    # In-memory edge count between the two should be exactly 1
    edge_dict = g_service.graph.get_edge_data("9886011111", "9886022222")
    assert len(edge_dict) == 1, "Duplicate identical edge must not be duplicated"

def test_atomic_fir_creation_transaction():
    db = get_test_db()
    import datetime

    # Valid atomic creation
    fir = CaseMaster(
        CrimeNo="104430006202699991",
        CaseNo="202699991",
        CrimeRegisteredDate=datetime.date(2026, 4, 15),
        PoliceStationName="Central PS",
        DistrictName="Bengaluru City",
        BriefFacts="Atomic transaction test FIR"
    )
    db.add(fir)
    db.flush()

    comp = ComplainantDetails(CaseMasterID=fir.CaseMasterID, ComplainantName="Complainant One")
    db.add(comp)
    acc = Accused(CaseMasterID=fir.CaseMasterID, AccusedName="Accused One", PersonID="A1")
    db.add(acc)
    db.commit()

    saved_fir = db.query(CaseMaster).filter(CaseMaster.CrimeNo == "104430006202699991").first()
    assert saved_fir is not None
    assert len(saved_fir.complainants) == 1
    assert len(saved_fir.accused_list) == 1

