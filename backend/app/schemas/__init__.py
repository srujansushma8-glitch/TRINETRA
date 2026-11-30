from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
import datetime

class UserBase(BaseModel):
    username: str
    email: str
    full_name: str
    badge_number: Optional[str] = None
    role: str = "Investigator"


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)

class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime.datetime
    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

class CaseCreate(BaseModel):
    case_title: str
    case_number: str
    description: Optional[str] = None
    status: Optional[str] = "Under Investigation"
    priority: Optional[str] = "High"

class CaseUpdate(BaseModel):
    case_title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_officer_id: Optional[int] = None

class CaseResponse(BaseModel):
    id: int
    case_title: str
    case_number: str
    description: Optional[str] = None
    status: str
    priority: Optional[str] = "High"
    assigned_officer_id: Optional[int] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    model_config = ConfigDict(from_attributes=True)

class CaseNoteCreate(BaseModel):
    note_text: str

class CaseNoteResponse(BaseModel):
    id: int
    case_id: int
    user_id: int
    author_name: str
    note_text: str
    created_at: datetime.datetime
    model_config = ConfigDict(from_attributes=True)

class PasswordChangeRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)

class PasswordResetRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)

class UserStatusUpdateRequest(BaseModel):
    is_active: bool

class LeadReviewUpdateRequest(BaseModel):
    review_status: str  # PENDING, APPROVED, REJECTED, UNDER_REVIEW
    review_notes: Optional[str] = None

class InvestigativeLeadResponse(BaseModel):
    id: str
    case_id: int
    title: str
    category: str
    priority: str
    confidence_score: float
    confidence_breakdown: Optional[dict] = None
    explanation: str
    identified_entities: List[str] = []
    supporting_evidence_ids: List[int] = []
    source_records: List[dict] = []
    detected_pattern: str
    alternative_explanations: Optional[str] = None
    limitations_or_missing_evidence: Optional[str] = None
    recommended_verification_steps: str
    review_status: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime.datetime] = None
    review_notes: Optional[str] = None
    created_at: datetime.datetime
    model_config = ConfigDict(from_attributes=True)

class CDRRecordResponse(BaseModel):
    id: int
    case_id: int
    caller_number: str
    receiver_number: str
    call_timestamp: datetime.datetime
    duration_sec: int
    cell_tower_id: Optional[str] = None
    location_metadata: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class BankTransactionResponse(BaseModel):
    id: int
    case_id: int
    from_account: str
    to_account: str
    amount: float
    txn_timestamp: datetime.datetime
    ref_no: Optional[str] = None
    txn_type: str
    description: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class FIRCreate(BaseModel):
    case_id: Optional[int] = None
    CrimeNo: str
    CaseNo: str
    CrimeRegisteredDate: datetime.date
    PoliceStationName: str
    DistrictName: str
    StateName: Optional[str] = "Karnataka"
    CaseCategory: Optional[str] = "FIR"
    GravityOffence: Optional[str] = "Heinous"
    CrimeMajorHead: Optional[str] = None
    CrimeMinorHead: Optional[str] = None
    CourtName: Optional[str] = None
    IO_Name: Optional[str] = None
    IO_KGID: Optional[str] = None
    IncidentFromDate: Optional[datetime.datetime] = None
    IncidentToDate: Optional[datetime.datetime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    BriefFacts: str
    
    complainant_name: Optional[str] = None
    accused_names: Optional[List[str]] = []
    victim_names: Optional[List[str]] = []
    act_sections: Optional[List[str]] = []

class EvidenceFileResponse(BaseModel):
    id: int
    case_id: int
    file_name: str
    file_type: str
    file_size: int
    uploaded_at: datetime.datetime
    extracted_entities_count: int
    status: str
    file_hash: Optional[str] = None
    uploaded_by_id: Optional[int] = None
    uploaded_by_name: Optional[str] = None
    extraction_summary_json: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class ShortestPathResponse(BaseModel):
    found: bool
    source_id: str
    target_id: str
    total_hops: int
    path_nodes: List[dict] = []
    path_edges: List[dict] = []
    narrative_explanation: str
    disclaimer: str

class AuditLogResponse(BaseModel):
    id: int
    case_id: Optional[int] = None
    user_id: Optional[int] = None
    actor_username: str
    action: str
    resource: str
    details: Optional[str] = None
    timestamp: datetime.datetime
    prev_hash: str
    current_hash: str
    model_config = ConfigDict(from_attributes=True)
