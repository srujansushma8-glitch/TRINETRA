import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, Date, Float, Text, ForeignKey, Boolean
)
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    badge_number = Column(String(50), nullable=True)
    role = Column(String(20), default="Investigator")  # Investigator, Supervisor, Admin
    is_active = Column(Boolean, default=True)
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Case(Base):
    __tablename__ = "cases"
    
    id = Column(Integer, primary_key=True, index=True)
    case_title = Column(String(200), nullable=False)
    case_number = Column(String(50), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="Under Investigation")  # Under Investigation, Charge Sheeted, Closed
    priority = Column(String(20), default="High")  # Critical, High, Medium, Low
    assigned_officer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    assigned_officer = relationship("User")
    fir_records = relationship("CaseMaster", back_populates="case_ref")
    evidence_files = relationship("EvidenceFile", back_populates="case_ref")
    case_notes = relationship("CaseNote", back_populates="case_ref", cascade="all, delete-orphan")
    cdr_records = relationship("CDRRecord", back_populates="case_ref", cascade="all, delete-orphan")
    bank_transactions = relationship("BankTransaction", back_populates="case_ref", cascade="all, delete-orphan")
    leads = relationship("InvestigativeLead", back_populates="case_ref", cascade="all, delete-orphan")

# Police Master Lookup Tables
class StateMaster(Base):
    __tablename__ = "states"
    StateID = Column(Integer, primary_key=True, index=True)
    StateName = Column(String(100), nullable=False)
    Active = Column(Boolean, default=True)

class DistrictMaster(Base):
    __tablename__ = "districts"
    DistrictID = Column(Integer, primary_key=True, index=True)
    DistrictName = Column(String(100), nullable=False)
    StateID = Column(Integer, ForeignKey("states.StateID"), nullable=True)
    Active = Column(Boolean, default=True)

class PoliceUnit(Base):
    __tablename__ = "units"
    UnitID = Column(Integer, primary_key=True, index=True)
    UnitName = Column(String(100), nullable=False)
    DistrictID = Column(Integer, ForeignKey("districts.DistrictID"), nullable=True)
    Active = Column(Boolean, default=True)

class PoliceEmployee(Base):
    __tablename__ = "employees"
    EmployeeID = Column(Integer, primary_key=True, index=True)
    KGID = Column(String(50), unique=True, nullable=False)
    FirstName = Column(String(100), nullable=False)
    UnitID = Column(Integer, ForeignKey("units.UnitID"), nullable=True)
    RankName = Column(String(50), default="Sub-Inspector")
    DesignationName = Column(String(50), default="Investigating Officer")

class CaseCategoryMaster(Base):
    __tablename__ = "case_categories"
    CaseCategoryID = Column(Integer, primary_key=True, index=True)
    CategoryCode = Column(String(10), default="1")  # 1: FIR, 3: UDR, 4: PAR, 8: Zero FIR
    LookupValue = Column(String(50), nullable=False)

class GravityOffenceMaster(Base):
    __tablename__ = "gravity_offences"
    GravityOffenceID = Column(Integer, primary_key=True, index=True)
    LookupValue = Column(String(50), nullable=False)  # Heinous, Non-Heinous

class CrimeHeadMaster(Base):
    __tablename__ = "crime_heads"
    CrimeHeadID = Column(Integer, primary_key=True, index=True)
    CrimeGroupName = Column(String(100), nullable=False)  # e.g., Crimes Against Property, Cyber Crime, NDPS
    Active = Column(Boolean, default=True)

class CrimeSubHeadMaster(Base):
    __tablename__ = "crime_sub_heads"
    CrimeSubHeadID = Column(Integer, primary_key=True, index=True)
    CrimeHeadID = Column(Integer, ForeignKey("crime_heads.CrimeHeadID"), nullable=False)
    CrimeHeadName = Column(String(100), nullable=False)  # Extortion, Drug Trafficking, Hawala

# Primary CaseMaster Table (Karnataka Police FIR Model)
class CaseMaster(Base):
    __tablename__ = "casemaster"
    
    CaseMasterID = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=True)
    CrimeNo = Column(String(50), unique=True, index=True, nullable=False)
    CaseNo = Column(String(50), nullable=False)
    CrimeRegisteredDate = Column(Date, nullable=False)
    
    PoliceStationID = Column(Integer, ForeignKey("units.UnitID"), nullable=True)
    PoliceStationName = Column(String(100), nullable=False)
    DistrictName = Column(String(100), nullable=False)
    StateName = Column(String(50), default="Karnataka")
    
    CaseCategoryID = Column(Integer, ForeignKey("case_categories.CaseCategoryID"), nullable=True)
    CaseCategory = Column(String(50), default="FIR")
    
    GravityOffenceID = Column(Integer, ForeignKey("gravity_offences.GravityOffenceID"), nullable=True)
    GravityOffence = Column(String(50), default="Heinous")
    
    CrimeMajorHeadID = Column(Integer, ForeignKey("crime_heads.CrimeHeadID"), nullable=True)
    CrimeMajorHead = Column(String(100), nullable=True)
    
    CrimeMinorHeadID = Column(Integer, ForeignKey("crime_sub_heads.CrimeSubHeadID"), nullable=True)
    CrimeMinorHead = Column(String(100), nullable=True)
    
    CaseStatus = Column(String(50), default="Under Investigation")
    CourtName = Column(String(100), nullable=True)
    
    IO_Name = Column(String(100), nullable=True)
    IO_KGID = Column(String(50), nullable=True)
    
    IncidentFromDate = Column(DateTime, nullable=True)
    IncidentToDate = Column(DateTime, nullable=True)
    InfoReceivedPSDate = Column(DateTime, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    BriefFacts = Column(Text, nullable=False)
    
    case_ref = relationship("Case", back_populates="fir_records")
    complainants = relationship("ComplainantDetails", back_populates="fir_ref")
    victims = relationship("Victim", back_populates="fir_ref")
    accused_list = relationship("Accused", back_populates="fir_ref")
    act_sections = relationship("ActSectionAssociation", back_populates="fir_ref")
    arrests = relationship("ArrestSurrender", back_populates="fir_ref")
    chargesheets = relationship("ChargesheetDetails", back_populates="fir_ref")

class ComplainantDetails(Base):
    __tablename__ = "complainant_details"
    
    ComplainantID = Column(Integer, primary_key=True, index=True)
    CaseMasterID = Column(Integer, ForeignKey("casemaster.CaseMasterID"), nullable=False)
    ComplainantName = Column(String(100), nullable=False)
    AgeYear = Column(Integer, nullable=True)
    GenderID = Column(String(10), default="M")
    Occupation = Column(String(100), nullable=True)
    Religion = Column(String(50), nullable=True)
    Caste = Column(String(50), nullable=True)
    Phone = Column(String(20), nullable=True)
    Address = Column(Text, nullable=True)
    
    fir_ref = relationship("CaseMaster", back_populates="complainants")

class Victim(Base):
    __tablename__ = "victims"
    
    VictimMasterID = Column(Integer, primary_key=True, index=True)
    CaseMasterID = Column(Integer, ForeignKey("casemaster.CaseMasterID"), nullable=False)
    VictimName = Column(String(100), nullable=False)
    AgeYear = Column(Integer, nullable=True)
    GenderID = Column(String(10), default="M")
    VictimPolice = Column(String(10), default="0")  # 1 if police officer, 0 otherwise
    
    fir_ref = relationship("CaseMaster", back_populates="victims")

class Accused(Base):
    __tablename__ = "accused"
    
    AccusedMasterID = Column(Integer, primary_key=True, index=True)
    CaseMasterID = Column(Integer, ForeignKey("casemaster.CaseMasterID"), nullable=False)
    AccusedName = Column(String(100), nullable=False)
    AgeYear = Column(Integer, nullable=True)
    GenderID = Column(String(10), default="M")
    PersonID = Column(String(20), default="A1")  # A1, A2, etc.
    Alias = Column(String(100), nullable=True)
    Phone = Column(String(20), nullable=True)
    Address = Column(Text, nullable=True)
    
    fir_ref = relationship("CaseMaster", back_populates="accused_list")

class ActSectionAssociation(Base):
    __tablename__ = "act_section_association"
    
    id = Column(Integer, primary_key=True, index=True)
    CaseMasterID = Column(Integer, ForeignKey("casemaster.CaseMasterID"), nullable=False)
    ActCode = Column(String(50), nullable=False)      # e.g., IPC, NDPS, IT Act, BNS
    SectionCode = Column(String(50), nullable=False)  # e.g., 302, 420, 120B, 66C
    Description = Column(String(255), nullable=True)
    
    fir_ref = relationship("CaseMaster", back_populates="act_sections")

class ArrestSurrender(Base):
    __tablename__ = "arrest_surrender"
    
    ArrestSurrenderID = Column(Integer, primary_key=True, index=True)
    CaseMasterID = Column(Integer, ForeignKey("casemaster.CaseMasterID"), nullable=False)
    AccusedName = Column(String(100), nullable=False)
    ArrestSurrenderDate = Column(Date, nullable=False)
    ArrestSurrenderType = Column(String(50), default="Arrest")  # Arrest or Voluntary Surrender
    PoliceStation = Column(String(100), nullable=True)
    IO_Name = Column(String(100), nullable=True)
    CourtName = Column(String(100), nullable=True)
    IsAccused = Column(Boolean, default=True)
    IsComplainantAccused = Column(Boolean, default=False)
    
    fir_ref = relationship("CaseMaster", back_populates="arrests")

class ChargesheetDetails(Base):
    __tablename__ = "chargesheet_details"
    
    CSID = Column(Integer, primary_key=True, index=True)
    CaseMasterID = Column(Integer, ForeignKey("casemaster.CaseMasterID"), nullable=False)
    csdate = Column(DateTime, default=datetime.datetime.utcnow)
    cstype = Column(String(10), default="A")  # A -> Chargesheet, B -> False Case, C -> Undetected
    PolicePersonName = Column(String(100), nullable=True)
    Summary = Column(Text, nullable=True)
    
    fir_ref = relationship("CaseMaster", back_populates="chargesheets")

class EvidenceFile(Base):
    __tablename__ = "evidence_files"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)  # FIR_PDF, CDR_CSV, BANK_CSV, SCAN_OCR, JSON
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)
    extracted_entities_count = Column(Integer, default=0)
    status = Column(String(50), default="Processed")
    file_hash = Column(String(64), nullable=True)
    extraction_summary_json = Column(Text, nullable=True)
    
    case_ref = relationship("Case", back_populates="evidence_files")
    uploaded_by = relationship("User")

class CaseNote(Base):
    __tablename__ = "case_notes"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    author_name = Column(String(100), nullable=False)
    note_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    case_ref = relationship("Case", back_populates="case_notes")
    user_ref = relationship("User")

class CDRRecord(Base):
    __tablename__ = "cdr_records"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id"), nullable=True, index=True)
    caller_number = Column(String(30), nullable=False, index=True)
    receiver_number = Column(String(30), nullable=False, index=True)
    call_timestamp = Column(DateTime, nullable=False, index=True)
    duration_sec = Column(Integer, default=0)
    cell_tower_id = Column(String(100), nullable=True)
    location_metadata = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    case_ref = relationship("Case", back_populates="cdr_records")
    evidence_ref = relationship("EvidenceFile")

class BankTransaction(Base):
    __tablename__ = "bank_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id"), nullable=True, index=True)
    from_account = Column(String(50), nullable=False, index=True)
    to_account = Column(String(50), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    txn_timestamp = Column(DateTime, nullable=False, index=True)
    ref_no = Column(String(100), nullable=True)
    txn_type = Column(String(50), default="TRANSFER")
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    case_ref = relationship("Case", back_populates="bank_transactions")
    evidence_ref = relationship("EvidenceFile")

class InvestigativeLead(Base):
    __tablename__ = "investigative_leads"
    
    id = Column(String(50), primary_key=True, index=True)  # e.g. LEAD-2026-001
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    category = Column(String(50), nullable=False)  # FINANCIAL_LAYERING, BURNER_PHONE_BURST, CROSS_CASE_ENTITY, MULTI_HOP_TRANSFER, REPEATED_CONTACT, HIGH_FREQUENCY_COMMUNICATION
    priority = Column(String(20), default="HIGH")  # HIGH, MEDIUM, LOW
    confidence_score = Column(Float, default=75.0)  # 0.0 to 100.0
    confidence_breakdown_json = Column(Text, nullable=True)
    explanation = Column(Text, nullable=False)
    identified_entities_json = Column(Text, nullable=True)
    supporting_evidence_ids_json = Column(Text, nullable=True)
    source_records_json = Column(Text, nullable=True)
    detected_pattern = Column(Text, nullable=False)
    alternative_explanations = Column(Text, nullable=True)
    limitations_or_missing_evidence = Column(Text, nullable=True)
    recommended_verification_steps = Column(Text, nullable=False)
    review_status = Column(String(30), default="PENDING")  # PENDING, APPROVED, REJECTED, UNDER_REVIEW
    reviewed_by = Column(String(100), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    case_ref = relationship("Case", back_populates="leads")

class CandidateEntityMerge(Base):
    __tablename__ = "candidate_entity_merges"
    
    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(50), nullable=False)
    source_name = Column(String(100), nullable=False)
    target_name = Column(String(100), nullable=False)
    match_score = Column(Float, nullable=False)
    matching_evidence = Column(Text, nullable=False)
    status = Column(String(50), default="PENDING")  # PENDING, APPROVED, REJECTED
    reviewed_by = Column(String(50), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, nullable=True)
    user_id = Column(Integer, nullable=True)
    actor_username = Column(String(50), nullable=False)
    action = Column(String(100), nullable=False)  # INGEST_FILE, GRAPH_QUERY, EXPORT_REPORT, ENTITY_MERGE
    resource = Column(String(200), nullable=False)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    prev_hash = Column(String(64), nullable=False)
    current_hash = Column(String(64), nullable=False)
    # Stores the exact canonical input so future verification does not depend on
    # database timestamp serialization (SQLite drops timezone offsets).
    hash_payload = Column(Text, nullable=True)

class GraphNode(Base):
    __tablename__ = "graph_nodes"
    
    id = Column(String(100), primary_key=True, index=True)
    label = Column(String(50), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class GraphEdge(Base):
    __tablename__ = "graph_edges"
    
    id = Column(String(150), primary_key=True, index=True)
    source_id = Column(String(100), nullable=False, index=True)
    target_id = Column(String(100), nullable=False, index=True)
    rel_type = Column(String(50), nullable=False, index=True)
    source_record = Column(String(255), nullable=True)
    confidence = Column(Float, default=1.0)
    evidence_sha256 = Column(String(64), nullable=True)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String(100), unique=True, index=True, nullable=False)
    username = Column(String(50), nullable=False, index=True)
    revoked_at = Column(DateTime, default=datetime.datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)


