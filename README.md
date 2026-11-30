# TRINETRA — AI-Powered Criminal Network Intelligence Platform

TRINETRA (त्रि नेत्र — "the third eye") is an AI-powered Criminal Network Intelligence and Investigation Assistant for law enforcement agencies. It bridges the **Karnataka Police Department FIR Relational Database Schema** and a multi-relational **Criminal-Network Intelligence Graph**, converting fragmented case files, call detail records (CDRs), and financial transactions into an explainable, audit-logged knowledge graph.

TRINETRA is strictly a **decision-support copilot** and does not make automated accusations or guilt determinations.

---

## 1. Key Architectural Capabilities

1. **Karnataka Police FIR Schema Conformance**:
   - Implements `CaseMaster`, `ComplainantDetails`, `Victim`, `Accused`, `ArrestSurrender`, `ActSectionAssociation`, and `ChargesheetDetails`.
   - Validates official 18-digit Karnataka Crime Numbers: `[1-digit Category] + [4-digit District] + [4-digit Station] + [4-digit Year] + [5-digit Serial]` (e.g. `104430006202600001`).
   - Links to `CaseNo` (last 9 digits of CrimeNo).

2. **Multi-Source Evidence Ingestion & Multilingual NLP**:
   - Ingests FIR PDFs, CDR CSVs, Bank Transaction CSVs, and OCR text.
   - Extracts phone numbers, bank accounts, vehicle plates (`KA-01-AB-1234`), and Indian named entities.
   - Preserves complete evidentiary provenance (source file, row, confidence score).

3. **Dual-Engine Criminal Knowledge Graph**:
   - NetworkX graph analytics engine running locally with zero dependencies.
   - Production-ready connector for Neo4j.
   - Multi-relational edges: `CALLED`, `TRANSFERRED_TO`, `OWNS`, `ACCUSED_IN`, `FILED_FIR`.

4. **Explainable Graph Analytics & Leads**:
   - **PageRank & Betweenness Centrality**: Pinpoints syndicate kingpins and bridge operatives.
   - **Louvain Modularity Clustering**: Segregates operational crime cells.
   - **Behavioral Anomaly Detection**: Highlights burner phone bursts, rapid financial layering, and multi-case operatives.
   - **Link Prediction (Adamic-Adar)**: Identifies latent associations for investigator verification.

5. **Human-in-the-Loop Entity Resolution**:
   - Ambiguous identities (e.g., `Vicky Malhotra` vs `Vikram Malhotra`) are held as candidate merges requiring explicit Supervisor/Admin sign-off.

6. **Tamper-Evident SHA-256 Hash Chain**:
   - Every system query, ingestion, entity merge, and report export is cryptographically chained.
   - One-click cryptographic integrity verification.

7. **Legal-Grade PDF Intelligence Reports**:
   - Built with ReportLab, producing formal court dossiers complete with topology stats, influencer ranks, anomalies, and statutory disclaimers.

---

## 2. Windows Setup & Run Instructions

### Prerequisites
- Python 3.10+ (Tested and verified on Python 3.14 on Windows)
- Modern web browser (Chrome, Edge, Firefox)

### Option A: One-Click Startup (Recommended)
Double-click:
```cmd
run_trinetra.bat
```

### Option B: Manual Terminal Execution
```powershell
cd "C:\Users\Srujan S\.gemini\antigravity\scratch\trinetra\backend"

# 1. Install dependencies (if not already installed)
python -m pip install fastapi uvicorn pydantic sqlalchemy python-jose reportlab networkx pypdf httpx

# 2. Start the FastAPI server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Now open your browser at:
**[http://localhost:8000](http://localhost:8000)**

---

## 3. Demo Credentials

| Role | Username | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Investigator** | `investigator` | `investigator123` | Case queries, graph exploration, evidence ingestion, report export |
| **Supervisor** | `supervisor` | `supervisor123` | All investigator rights + Entity merge approvals & Cross-case linkages |
| **Administrator** | `admin` | `admin123` | All permissions + System configuration & Hash chain audit integrity verification |

---

## 4. Automated Verification Results

All 4 automated test suites passed:
```
1. Authentication & Role-Based Access Control (RBAC): PASSED
2. Police FIR Schema & 18-digit CrimeNo Validation:   PASSED
3. Knowledge Graph, Centrality & Anomaly Detection:   PASSED
4. Tamper-Evident SHA-256 Hash Chain Integrity:       PASSED
```

---

## 5. Demonstration Walkthrough (For College Faculty / Hackathon)

1. **Login**: Authenticate as `investigator` or `supervisor`.
2. **Overview**: Observe the 12 ingested FIRs, 40+ graph entities, and top structural influencers (PageRank & Betweenness).
3. **FIR & Case Management**: View the Karnataka Police FIR table. Show the 18-digit CrimeNo standard (e.g., `104430006202600001`).
4. **Network Explorer**: Open the Cytoscape.js interactive canvas. Click on `PERSON-VIKRAM_MALHOTRA` or phone lines to inspect relationships and expand 2-hop perimeters.
5. **Investigative Leads**: Show explainable behavioral anomalies (e.g. fund layering of ₹4,20,000 and burner phone dispatchers).
6. **Entity Resolution**: Demonstrate human-in-the-loop review by approving or rejecting candidate merges (e.g., `Vicky Malhotra` ➔ `Vikram Malhotra`).
7. **Timeline**: Review the cross-evidence chronological timeline combining calls, money flows, and FIR filings.
8. **NL Query**: Type `Who called 9886012345?` or `Transactions above 200000` to demonstrate natural language query interpretation.
9. **Report Generation**: Click "Download Official Intelligence PDF" to generate the court-ready dossier.
10. **Audit Trust**: Navigate to Audit Logs and click "Verify Hash Chain Integrity" to show 100% cryptographic validation.
