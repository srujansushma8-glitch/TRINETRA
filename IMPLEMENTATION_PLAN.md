# TRINETRA: AI-Powered Criminal Network Intelligence Platform
## Comprehensive Implementation Plan & Gap Analysis

### 1. Comparative Analysis: Requirements (`req.md`), Police FIR ER Diagram & Previous Plan

#### A. Police FIR ER Schema Mapping & Identified Gaps
| Police FIR Table / Column | ER Specification | Previous Plan Status | Updated Implementation Status |
| :--- | :--- | :--- | :--- |
| **CaseMaster.CrimeNo** | 1-digit Category + 4-digit District + 4-digit Station + 4-digit Year + 5-digit Serial (e.g. `104430006202600001`) | Generic string | **Implemented**: Strict regex validator & generator enforcing the exact Karnataka Police 18-digit CrimeNo standard. |
| **CaseMaster.CaseNo** | YYYY + 5-digit Serial (`202600001`) | Generic string | **Implemented**: Exactly matches the last 9 digits of CrimeNo per ER specification. |
| **CaseMaster Lookup FKs** | `CaseCategoryID`, `GravityOffenceID`, `CrimeMajorHeadID`, `CrimeMinorHeadID`, `CaseStatusID`, `CourtID`, `PoliceStationID`, `PolicePersonID` | Flat strings | **Implemented**: Relational tables & lookup masters (`CaseCategory`, `GravityOffence`, `CrimeHead`, `CrimeSubHead`, `Unit`, `Court`, `Employee`, `Rank`, `Designation`). |
| **ComplainantDetails** | `OccupationID`, `ReligionID`, `CasteID`, `AgeYear`, `GenderID` | Basic string columns | **Implemented**: Full relational demographics with privacy safeguards (DPDP Act data minimization: religion/caste stored only for statutory FIR compliance, masked in graph & analytics). |
| **Victim** | `VictimPolice` (1 if police officer, 0 else), `AgeYear`, `GenderID` | Partial | **Implemented**: Included `VictimPolice` flag and full victim attributes. |
| **Accused** | `PersonID` (A1, A2, A3...), `AgeYear`, `GenderID` | Partial | **Implemented**: `PersonID` accused ordering sequence (A1..An), alias handling. |
| **ArrestSurrender** | `ArrestSurrenderTypeID`, `ArrestSurrenderDate`, `StateID`, `DistrictID`, `PoliceStationID`, `IOID`, `CourtID`, `IsAccused`, `IsComplainantAccused` | Simplified | **Implemented**: Full arrest/surrender lifecycle tracking with IO, court production, and primary accused flags. |
| **Act & Section** | `Act.ActCode`, `Section.SectionCode`, `CrimeHeadActSection` | Flat list | **Implemented**: Master tables for Legal Acts (IPC, NDPS, IT Act, BNS) and Sections (302, 420, 120B, 66C). |
| **ChargesheetDetails** | `CSID`, `csdate`, `cstype` (A->Chargesheet, B->False, C->Undetected), `PolicePersonID` | Omitted in draft | **Implemented**: Added `ChargesheetDetails` lifecycle stage table. |

#### B. Functional Requirements (`req.md`) vs Plan Mapping
| Requirement ID | Requirement Name | Draft Status | Rectified & Scheduled Plan |
| :--- | :--- | :--- | :--- |
| **FR-01, FR-02** | JWT Auth + RBAC (Investigator, Supervisor, Admin) | Basic skeleton | Full RBAC router dependencies, session token invalidation, role-protected endpoints. |
| **FR-03** | Case & FIR Management | Basic model | Full CRUD, case assignment, status lifecycle, Karnataka CrimeNo validation. |
| **FR-04, FR-05** | Multi-Source Ingestion & OCR | PDF/CDR/Bank CSV | Added file validation, upload preview, OCR text fallback, and provenance metadata. |
| **FR-06** | Multilingual NER (English & Hindi) | Basic regex | Regex + Indic legal lexicons + token extraction for Hindi names, titles, and legal terms. |
| **FR-07** | Entity Resolution (Human-in-the-loop merge) | Automated score | **Risk Mitigated**: No silent merges. Match candidates flagged with confidence; explicit investigator approval endpoint (`POST /api/entities/merge`). |
| **FR-08, FR-09** | Knowledge Graph (Neo4j & NetworkX) | In-memory only | Dual-driver architecture: NetworkX memory engine with zero-dependency execution + Neo4j driver ready for live instance. |
| **FR-10** | Interactive Graph Explorer | Basic elements | Cytoscape.js interactive canvas: zoom/pan, multi-hop search, node filter, evidence drawer, layout switching (cose/concentric/breadthfirst). |
| **FR-11, FR-12** | Influencers & Louvain Communities | Implemented | PageRank, Betweenness, Degree Centrality + Louvain sub-network clusters with human-readable rationale. |
| **FR-13, FR-14** | Anomaly Detection & Link Prediction | Implemented | Call bursts, rapid financial layering, multi-FIR repeat operatives, Adamic-Adar candidate link scoring with explicit verification flags. |
| **FR-15, FR-16** | Explainable Leads Dashboard | Draft | Ranked investigative leads with "What was detected?", "Why?", "Supporting records?", "Confidence", "Limitations". |
| **FR-17** | Natural-Language Graph Query | Missing in draft | **Added**: Controlled NL-to-Graph translation (`POST /api/case/{id}/query`) translating queries like "who called phone X" or "transfers above 100000". |
| **FR-18** | Timeline Reconstruction | Missing in draft | **Added**: Chronological event stream combining FIR incident timestamps, CDR call records, and bank transfer timestamps. |
| **FR-19** | Cross-Case Linkage | Missing in draft | **Added**: Identification of entities shared across different FIRs and cases (`GET /api/cases/cross-linkages`). |
| **FR-20, FR-21** | Cryptographic Audit Hash Chain | SHA-256 chain | Full tamper-evident ledger (`prev_hash | current_hash`), integrity verification endpoint (`GET /api/audit/verify`), tamper-detection test. |
| **FR-22** | PDF Report Generation | Basic ReportLab | Complete case intelligence report with executive summary, metadata table, centrality ranks, anomalies, and chain-of-custody stamp. |

---

### 2. Architectural Structure
```
trinetra/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI entry point & CORS
│   │   ├── config.py                   # Environment & JWT configurations
│   │   ├── database.py                 # SQLAlchemy Session & DB connection
│   │   ├── models/
│   │   │   ├── __init__.py             # Relational ORM models (Police FIR ER + Case + Auth + Audit)
│   │   ├── schemas/
│   │   │   ├── __init__.py             # Pydantic schemas & validators
│   │   ├── auth/
│   │   │   ├── security.py             # JWT issuance, bcrypt hashing, RBAC guards
│   │   ├── services/
│   │   │   ├── fir_service.py          # FIR creation, Karnataka CrimeNo logic, FIR-to-Graph sync
│   │   │   ├── ingestion_service.py    # PDF, OCR, CDR CSV, Bank CSV ingestion
│   │   │   ├── nlp_service.py          # Multilingual English/Hindi NER & Entity Resolution
│   │   │   ├── graph_service.py        # Knowledge graph management (NetworkX + Neo4j connector)
│   │   │   ├── analytics_service.py    # PageRank, Betweenness, Louvain, Anomaly, Link Prediction
│   │   │   ├── timeline_service.py     # Multi-source chronological event sequencing
│   │   │   ├── nl_query_service.py     # Controlled Natural Language Query translation
│   │   │   ├── audit_service.py        # Cryptographic SHA-256 hash-chain ledger
│   │   │   └── report_service.py       # Legal-grade ReportLab PDF generator
│   │   └── api/
│   │       ├── auth_routes.py          # Login, user profile, registration
│   │       ├── case_routes.py          # Cases, FIRs, Chargesheets, Cross-case links
│   │       ├── ingestion_routes.py     # File upload, parsing, entity extraction preview
│   │       ├── entity_routes.py        # Entity catalog, candidate merges, manual merge approval
│   │       ├── graph_routes.py         # Subgraph retrieval, hop expansion, path search
│   │       ├── analytics_routes.py     # Influencers, Louvain clusters, Anomalies, Predicted Links
│   │       ├── timeline_routes.py      # Timeline event reconstruction
│   │       ├── query_routes.py         # Natural Language graph queries
│   │       ├── audit_routes.py         # Hash chain inspection & verification
│   │       └── report_routes.py        # PDF report download
│   └── tests/
│       ├── test_auth.py                # Authentication & RBAC tests
│       ├── test_fir_schema.py          # Police FIR validation tests
│       ├── test_graph_analytics.py     # Centrality, Louvain, and link prediction tests
│       ├── test_audit_hashchain.py     # Audit chain tamper-detection tests
│       └── test_ingestion.py           # Ingestion & NER tests
├── data/                               # Synthetic demonstration data (12 FIRs, CDRs, Bank CSVs)
├── frontend/                           # React 18, Tailwind, Lucide, Cytoscape.js single-page investigative UI
│   ├── index.html
│   └── static/
│       ├── app.js                      # Complete investigative intelligence SPA
│       └── style.css                   # Dark-navy and charcoal forensic theme
├── .env.example
├── README.md
└── run_trinetra.bat                    # One-click Windows startup script
```

---

### 3. Implementation Phases & Milestones

- **Phase 1: Database Architecture & Core Models**
  - Implement the complete Karnataka Police FIR schema with lookup tables, CrimeNo validator, and chargesheets.
  - Implement User and AuditLog models with SHA-256 cryptographic chain fields.
- **Phase 2: Synthetic Fictional Dataset Generation**
  - Generate 12 interconnected FIR narratives (Cyber-extortion, Narcotics syndicate, Hawala financial layering, Illegal arms transit).
  - Generate 60+ CDR entries with burner phone hubs.
  - Generate 40+ Bank transactions exhibiting rapid smurfing/layering.
- **Phase 3: Multi-Source Ingestion & Multilingual NLP**
  - Implement PDF text/OCR extraction, CDR CSV parsing, and Bank CSV ingestion.
  - Implement English & Hindi NER with confidence scoring.
  - Implement Candidate Entity Resolution with human-in-the-loop review.
- **Phase 4: Dual-Engine Knowledge Graph & Advanced Analytics**
  - Graph builder linking FIRs, Persons, Phones, Accounts, Vehicles, Locations.
  - NetworkX PageRank, Betweenness, Degree Centrality, and Louvain modularity clustering.
  - Rule-based anomaly detection and Adamic-Adar link prediction.
- **Phase 5: Timeline, NL Query, and Report Generation**
  - Unified chronological timeline across FIRs, CDRs, and bank transactions.
  - Controlled Natural Language query parser.
  - ReportLab PDF generator with case metadata, graph analytics, and disclaimer.
- **Phase 6: Professional Dark-Navy Investigative Frontend**
  - 10 full-featured interactive pages: Login, Overview Dashboard, Case & FIR Management, Evidence Ingestion, Entity Resolution, Network Graph Explorer, Timeline Analysis, Investigative Leads, Report Generation, Audit Logs & Settings.
- **Phase 7: Verification, Automated Testing, & Windows Deployment**
  - Automated test suite covering auth, FIR validation, graph analytics, audit tamper-detection, and ingestion.
  - Local execution validation and documentation.
