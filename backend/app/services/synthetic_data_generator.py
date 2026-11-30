import csv
import json
import os
import datetime

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
ROOT_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "data")
for base_dir in (DATA_DIR, ROOT_DATA_DIR):
    os.makedirs(os.path.join(base_dir, "synthetic_firs"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "cdr"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "bank"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "surveillance"), exist_ok=True)

# 12 Fictional Karnataka Police FIRs based on realistic multi-crime syndicate investigations
SYNTHETIC_FIRS = [
    {
        "CrimeNo": "104430006202600001",
        "CaseNo": "202600001",
        "CrimeRegisteredDate": "2026-01-12",
        "PoliceStationName": "Koramangala Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Cyber Crime",
        "CrimeMinorHead": "Ransomware & Extortion",
        "CourtName": "1st ACMM Court Bengaluru",
        "IO_Name": "Inspector Raghavendra Rao",
        "IO_KGID": "KGID89421",
        "latitude": 12.9352,
        "longitude": 77.6245,
        "BriefFacts": "Complainant reported severe cyber ransom extortion by syndicate operatives using virtual VOIP and phone 9886012345. Accused Vikram Malhotra alias Vicky contacted victim demanding ₹15,00,000 ransom to be transferred to Bank Account 987654321001. A black Scorpio vehicle KA-01-AB-1234 was sighted conducting surveillance outside victim office in Koramangala.",
        "complainant_name": "Dr. Arvind Swamy",
        "accused_list": [
            {"name": "Vikram Malhotra", "alias": "Vicky", "person_id": "A1", "phone": "9886012345"},
            {"name": "Sameer Khan", "alias": "Sammy", "person_id": "A2", "phone": "9886012346"}
        ],
        "victims": ["TechServe Solutions Pvt Ltd"],
        "act_sections": [{"act": "IT Act", "sec": "66C"}, {"act": "IT Act", "sec": "66D"}, {"act": "IPC", "sec": "384"}]
    },
    {
        "CrimeNo": "104430006202600002",
        "CaseNo": "202600002",
        "CrimeRegisteredDate": "2026-01-18",
        "PoliceStationName": "Indiranagar Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Organized Crime",
        "CrimeMinorHead": "Protection Racket",
        "CourtName": "1st ACMM Court Bengaluru",
        "IO_Name": "Inspector Raghavendra Rao",
        "IO_KGID": "KGID89421",
        "latitude": 12.9784,
        "longitude": 77.6408,
        "BriefFacts": "Local commercial establishment extorted by accused Rajesh Gowda operating under instructions from Vikram Malhotra. Accused threatened store owner via phone 9886012347 and demanded cash drops delivered using motorbike KA-03-XY-9988. Calls originated from cell tower Koramangala.",
        "complainant_name": "Manish Parekh",
        "accused_list": [
            {"name": "Rajesh Gowda", "alias": "Raja", "person_id": "A1", "phone": "9886012347"},
            {"name": "Vikram Malhotra", "alias": "Vicky", "person_id": "A2", "phone": "9886012345"}
        ],
        "victims": ["Parekh Electronics"],
        "act_sections": [{"act": "IPC", "sec": "386"}, {"act": "IPC", "sec": "120B"}]
    },
    {
        "CrimeNo": "104430006202600003",
        "CaseNo": "202600003",
        "CrimeRegisteredDate": "2026-01-25",
        "PoliceStationName": "Whitefield Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Economic Offences",
        "CrimeMinorHead": "Hawala & Money Laundering",
        "CourtName": "Chief Metropolitan Magistrate Bengaluru",
        "IO_Name": "ACP Pradeep Kumar",
        "IO_KGID": "KGID77102",
        "latitude": 12.9698,
        "longitude": 77.7500,
        "BriefFacts": "Suspicious hawala fund routing involving shell company accounts. Account 987654321001 operated by Sameer Khan transferred ₹18,00,000 to offshore conduit accounts linked to Ananya Deshmukh. Cell location of transacting mobile 9886012346 coincided with Vikram Malhotra residences.",
        "complainant_name": "Directorate of Financial Audit",
        "accused_list": [
            {"name": "Sameer Khan", "alias": "Sammy", "person_id": "A1", "phone": "9886012346"},
            {"name": "Ananya Deshmukh", "alias": "Annie", "person_id": "A2", "phone": "9886012348"}
        ],
        "victims": ["State Financial Oversight Board"],
        "act_sections": [{"act": "IPC", "sec": "420"}, {"act": "IPC", "sec": "468"}, {"act": "IPC", "sec": "120B"}]
    },
    {
        "CrimeNo": "104430006202600004",
        "CaseNo": "202600004",
        "CrimeRegisteredDate": "2026-02-02",
        "PoliceStationName": "Majestic Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Narcotics",
        "CrimeMinorHead": "Inter-State Drug Smuggling",
        "CourtName": "Special NDPS Court Bengaluru",
        "IO_Name": "Inspector Suresh Nayak",
        "IO_KGID": "KGID65119",
        "latitude": 12.9772,
        "longitude": 77.5713,
        "BriefFacts": "Contraband shipment intercepted near railway terminal. Accused Imran Qureshi apprehended with 4.5kg synthetic narcotics transported in vehicle KA-05-MN-4321. Interrogation revealed coordination by Tariq Ali using burner line 9886012349, connected upstream to Sameer Khan and Rajesh Gowda.",
        "complainant_name": "Sub-Inspector Anand Babu",
        "accused_list": [
            {"name": "Imran Qureshi", "alias": "Kabir", "person_id": "A1", "phone": "9886012350"},
            {"name": "Tariq Ali", "alias": "Ustad", "person_id": "A2", "phone": "9886012349"}
        ],
        "victims": ["Public Health & Safety"],
        "act_sections": [{"act": "NDPS Act", "sec": "21"}, {"act": "NDPS Act", "sec": "29"}]
    },
    {
        "CrimeNo": "104430006202600005",
        "CaseNo": "202600005",
        "CrimeRegisteredDate": "2026-02-10",
        "PoliceStationName": "Electronic City Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Cyber Crime",
        "CrimeMinorHead": "SIM Box Fraud & Spoofing",
        "CourtName": "1st ACMM Court Bengaluru",
        "IO_Name": "Inspector Raghavendra Rao",
        "IO_KGID": "KGID89421",
        "latitude": 12.8452,
        "longitude": 77.6602,
        "BriefFacts": "Illegal VoIP GSM gateway SIM box installation raided. Hardware controlled remotely using phone lines 9886012345 and 9886012351. Accused Karthik Verma operated infrastructure routing extortion calls for Vikram Malhotra syndicate.",
        "complainant_name": "Telecom Enforcement Wing",
        "accused_list": [
            {"name": "Karthik Verma", "alias": "Kittu", "person_id": "A1", "phone": "9886012351"},
            {"name": "Vikram Malhotra", "alias": "Vicky", "person_id": "A2", "phone": "9886012345"}
        ],
        "victims": ["Department of Telecommunications"],
        "act_sections": [{"act": "Indian Telegraph Act", "sec": "20"}, {"act": "IT Act", "sec": "66"}]
    },
    {
        "CrimeNo": "104430006202600006",
        "CaseNo": "202600006",
        "CrimeRegisteredDate": "2026-02-19",
        "PoliceStationName": "Jayanagar Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Violent Crimes",
        "CrimeMinorHead": "Armed Assault & Intimidation",
        "CourtName": "Principal City Sessions Court",
        "IO_Name": "Inspector Harish Gowda",
        "IO_KGID": "KGID90123",
        "latitude": 12.9250,
        "longitude": 77.5938,
        "BriefFacts": "Armed assault outside commercial complex in Jayanagar 4th Block. Assailants arrived in black Scorpio KA-01-AB-1234 registered to Vikram Malhotra. Complainant beaten after refusing to withdraw police complaint. Accused Bilal Ahmed identified on scene.",
        "complainant_name": "Sunil Shettigar",
        "accused_list": [
            {"name": "Bilal Ahmed", "alias": "Billa", "person_id": "A1", "phone": "9886012352"},
            {"name": "Rajesh Gowda", "alias": "Raja", "person_id": "A2", "phone": "9886012347"}
        ],
        "victims": ["Sunil Shettigar"],
        "act_sections": [{"act": "IPC", "sec": "307"}, {"act": "IPC", "sec": "326"}, {"act": "Arms Act", "sec": "25"}]
    },
    {
        "CrimeNo": "104430006202600007",
        "CaseNo": "202600007",
        "CrimeRegisteredDate": "2026-02-27",
        "PoliceStationName": "Koramangala Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Non-Heinous",
        "CrimeMajorHead": "Property Offences",
        "CrimeMinorHead": "Vehicle Theft",
        "CourtName": "1st ACMM Court Bengaluru",
        "IO_Name": "Sub-Inspector Mahesh Naik",
        "IO_KGID": "KGID54129",
        "latitude": 12.9340,
        "longitude": 77.6150,
        "BriefFacts": "Theft of luxury SUV from apartment parking. Tracking records indicate stolen car was fitted with fake number plate KA-01-AB-1234 by gang handler Imran Qureshi.",
        "complainant_name": "Rohan D'Souza",
        "accused_list": [
            {"name": "Imran Qureshi", "alias": "Kabir", "person_id": "A1", "phone": "9886012350"}
        ],
        "victims": ["Rohan D'Souza"],
        "act_sections": [{"act": "IPC", "sec": "379"}]
    },
    {
        "CrimeNo": "104430006202600008",
        "CaseNo": "202600008",
        "CrimeRegisteredDate": "2026-03-05",
        "PoliceStationName": "Indiranagar Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Economic Offences",
        "CrimeMinorHead": "Crypto Investment Scam",
        "CourtName": "Chief Metropolitan Magistrate Bengaluru",
        "IO_Name": "ACP Pradeep Kumar",
        "IO_KGID": "KGID77102",
        "latitude": 12.9710,
        "longitude": 77.6410,
        "BriefFacts": "Victim duped into bogus cryptocurrency investment portal yielding ₹42,00,000 loss. Funds layered through Bank Account 987654321002 registered under Ananya Deshmukh and routed to account 987654321001.",
        "complainant_name": "Pooja Hegde",
        "accused_list": [
            {"name": "Ananya Deshmukh", "alias": "Annie", "person_id": "A1", "phone": "9886012348"},
            {"name": "Karthik Verma", "alias": "Kittu", "person_id": "A2", "phone": "9886012351"}
        ],
        "victims": ["Pooja Hegde"],
        "act_sections": [{"act": "IPC", "sec": "420"}, {"act": "IT Act", "sec": "66D"}]
    },
    {
        "CrimeNo": "104430006202600009",
        "CaseNo": "202600009",
        "CrimeRegisteredDate": "2026-03-12",
        "PoliceStationName": "Mysuru City Police Station",
        "DistrictName": "Mysuru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Narcotics",
        "CrimeMinorHead": "Sub-Dealer Distribution Network",
        "CourtName": "Mysuru District & Sessions Court",
        "IO_Name": "Inspector Chethan Patil",
        "IO_KGID": "KGID81230",
        "latitude": 12.2958,
        "longitude": 76.6394,
        "BriefFacts": "Sub-dealer ring busted in Gokulam area. Accused Santosh Kulkarni caught with commercial quantity MDMA. Intercepted WhatsApp call logs trace supplier to Tariq Ali and Vikram Malhotra syndicate in Bengaluru.",
        "complainant_name": "CCB Narcotics Team Mysuru",
        "accused_list": [
            {"name": "Santosh Kulkarni", "alias": "Sandy", "person_id": "A1", "phone": "9886012353"},
            {"name": "Tariq Ali", "alias": "Ustad", "person_id": "A2", "phone": "9886012349"}
        ],
        "victims": ["General Public"],
        "act_sections": [{"act": "NDPS Act", "sec": "22"}, {"act": "NDPS Act", "sec": "29"}]
    },
    {
        "CrimeNo": "104430006202600010",
        "CaseNo": "202600010",
        "CrimeRegisteredDate": "2026-03-20",
        "PoliceStationName": "Whitefield Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Violent Crimes",
        "CrimeMinorHead": "Contract Extortion",
        "CourtName": "1st ACMM Court Bengaluru",
        "IO_Name": "Inspector Raghavendra Rao",
        "IO_KGID": "KGID89421",
        "latitude": 12.9800,
        "longitude": 77.7400,
        "BriefFacts": "Attempted extortion of real estate developer. Two motorcyclists riding KA-03-XY-9988 fired two rounds at site office. Investigation connects vehicle to Rajesh Gowda and Bilal Ahmed.",
        "complainant_name": "Kishore Reddy",
        "accused_list": [
            {"name": "Rajesh Gowda", "alias": "Raja", "person_id": "A1", "phone": "9886012347"},
            {"name": "Bilal Ahmed", "alias": "Billa", "person_id": "A2", "phone": "9886012352"}
        ],
        "victims": ["Kishore Reddy Builders"],
        "act_sections": [{"act": "IPC", "sec": "307"}, {"act": "IPC", "sec": "387"}, {"act": "Arms Act", "sec": "27"}]
    },
    {
        "CrimeNo": "104430006202600011",
        "CaseNo": "202600011",
        "CrimeRegisteredDate": "2026-03-28",
        "PoliceStationName": "Mangaluru North Police Station",
        "DistrictName": "Mangaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Maritime & Smuggling",
        "CrimeMinorHead": "Gold & Contraband Transit",
        "CourtName": "District Sessions Court Mangaluru",
        "IO_Name": "ACP Devendra Bhat",
        "IO_KGID": "KGID72314",
        "latitude": 12.8700,
        "longitude": 74.8800,
        "BriefFacts": "Consignment seized at port approach road. Bank transfers from Account 987654321003 owned by Deepak Salian to Account 987654321001 operated by Sameer Khan. Communication line 9886012354 in direct touch with Tariq Ali.",
        "complainant_name": "Coast Guard Enforcement Officer",
        "accused_list": [
            {"name": "Deepak Salian", "alias": "Deepu", "person_id": "A1", "phone": "9886012354"},
            {"name": "Sameer Khan", "alias": "Sammy", "person_id": "A2", "phone": "9886012346"}
        ],
        "victims": ["Customs Revenue Department"],
        "act_sections": [{"act": "Customs Act", "sec": "135"}, {"act": "IPC", "sec": "120B"}]
    },
    {
        "CrimeNo": "104430006202600012",
        "CaseNo": "202600012",
        "CrimeRegisteredDate": "2026-04-05",
        "PoliceStationName": "Majestic Police Station",
        "DistrictName": "Bengaluru City",
        "StateName": "Karnataka",
        "CaseCategory": "FIR",
        "GravityOffence": "Heinous",
        "CrimeMajorHead": "Organized Crime",
        "CrimeMinorHead": "Master Syndicate Conspiracy",
        "CourtName": "Principal City Sessions Court",
        "IO_Name": "ACP Pradeep Kumar",
        "IO_KGID": "KGID77102",
        "latitude": 12.9770,
        "longitude": 77.5720,
        "BriefFacts": "Comprehensive Karnataka Control of Organized Crime Act (KCOCA) docket against the Vikram Malhotra crime syndicate. Synthesis of digital evidence, CDR bursts, and bank layering confirms unified leadership by Vikram Malhotra, coordinated via Tariq Ali, Sameer Khan, and Rajesh Gowda.",
        "complainant_name": "Special Task Force Karnataka",
        "accused_list": [
            {"name": "Vikram Malhotra", "alias": "Vicky", "person_id": "A1", "phone": "9886012345"},
            {"name": "Tariq Ali", "alias": "Ustad", "person_id": "A2", "phone": "9886012349"},
            {"name": "Sameer Khan", "alias": "Sammy", "person_id": "A3", "phone": "9886012346"},
            {"name": "Rajesh Gowda", "alias": "Raja", "person_id": "A4", "phone": "9886012347"}
        ],
        "victims": ["State of Karnataka"],
        "act_sections": [{"act": "KCOCA", "sec": "3"}, {"act": "IPC", "sec": "120B"}]
    }
]

# Generate synthetic CDR records (60+ calls showing communication bursts and burner hubs)
CDR_RECORDS = []
call_pairs = [
    # Vikram Malhotra (9886012345) central coordinator
    ("9886012345", "9886012346", 14, 180, "TWR-BLR-KRM-01"),
    ("9886012345", "9886012347", 12, 95, "TWR-BLR-KRM-01"),
    ("9886012345", "9886012349", 22, 340, "TWR-BLR-IND-02"),
    ("9886012345", "9886012351", 8, 45, "TWR-BLR-ELC-04"),
    # Sameer Khan (9886012346) financial officer
    ("9886012346", "9886012348", 16, 210, "TWR-BLR-WHF-03"),
    ("9886012346", "9886012354", 7, 120, "TWR-MLR-PRT-01"),
    # Tariq Ali (9886012349) logistics & narcotics hub
    ("9886012349", "9886012350", 18, 150, "TWR-BLR-MAJ-01"),
    ("9886012349", "9886012353", 11, 80, "TWR-MYS-GOK-01"),
    ("9886012349", "9886012352", 9, 65, "TWR-BLR-JAY-02"),
    # Rajesh Gowda (9886012347) enforcement wing
    ("9886012347", "9886012352", 15, 110, "TWR-BLR-JAY-02"),
    ("9886012347", "9886012350", 6, 40, "TWR-BLR-MAJ-01")
]

base_date = datetime.datetime(2026, 1, 10, 9, 0, 0)
for caller, receiver, count, avg_dur, tower in call_pairs:
    for i in range(count):
        call_time = base_date + datetime.timedelta(days=i*3, hours=i*2, minutes=i*7)
        CDR_RECORDS.append({
            "caller_number": caller,
            "receiver_number": receiver,
            "timestamp": call_time.strftime("%Y-%m-%d %H:%M:%S"),
            "duration_sec": avg_dur + (i * 12 % 90),
            "cell_tower_id": tower,
            "call_type": "VOICE"
        })

# Bank KYC / FIU Account Holder Registry linking financial accounts to syndicate personas
BANK_ACCOUNT_HOLDERS = {
    "987654321001": {"holder_name": "Sameer Khan", "bank": "HDFC Bank Koramangala", "account_role": "Syndicate Treasury Conduit"},
    "987654321002": {"holder_name": "Ananya Deshmukh", "bank": "ICICI Bank Whitefield", "account_role": "Crypto & Hawala Collection"},
    "987654321003": {"holder_name": "Deepak Salian", "bank": "Axis Bank Mangaluru Port", "account_role": "Maritime Contraband Settlement"},
    "987654321004": {"holder_name": "Vikram Malhotra", "bank": "Kotak Mahindra Indiranagar", "account_role": "Beneficial Kingpin Shell Account"},
    "987654321005": {"holder_name": "Tariq Ali", "bank": "SBI Majestic Branch", "account_role": "Narcotics Logistics Disbursement"},
    "987654321006": {"holder_name": "Rajesh Gowda", "bank": "Canara Bank Jayanagar", "account_role": "Field Enforcement Payouts"},
    "987654321007": {"holder_name": "Imran Qureshi", "bank": "Union Bank Majestic", "account_role": "Courier Operational Float"},
    "987654321008": {"holder_name": "Karthik Verma", "bank": "Yes Bank Electronic City", "account_role": "VoIP & SIM-Box Infrastructure Fund"}
}

# Mapping of CDR Cell Towers to Police Jurisdiction / Surveillance Operational Zones
CELL_TOWER_LOCATIONS = {
    "TWR-BLR-KRM-01": "Koramangala Police Station",
    "TWR-BLR-IND-02": "Indiranagar Police Station",
    "TWR-BLR-WHF-03": "Whitefield Police Station",
    "TWR-BLR-ELC-04": "Electronic City Police Station",
    "TWR-BLR-MAJ-01": "Majestic Police Station",
    "TWR-BLR-JAY-02": "Jayanagar Police Station",
    "TWR-MYS-GOK-01": "Mysuru City Police Station",
    "TWR-MLR-PRT-01": "Mangaluru North Police Station"
}

# Generate synthetic Bank Transactions (showing layering/smurfing with KYC holder attribution)
BANK_RECORDS = [
    # Layering into account 987654321001 (Sameer Khan / Syndicate Treasury)
    {"from_account": "987654321002", "to_account": "987654321001", "from_holder": "Ananya Deshmukh", "to_holder": "Sameer Khan", "amount": 420000.0, "txn_type": "RTGS", "timestamp": "2026-01-15 11:30:00", "ref_no": "UTR99882201"},
    {"from_account": "987654321002", "to_account": "987654321001", "from_holder": "Ananya Deshmukh", "to_holder": "Sameer Khan", "amount": 350000.0, "txn_type": "NEFT", "timestamp": "2026-01-16 14:10:00", "ref_no": "UTR99882202"},
    {"from_account": "987654321003", "to_account": "987654321001", "from_holder": "Deepak Salian", "to_holder": "Sameer Khan", "amount": 580000.0, "txn_type": "IMPS", "timestamp": "2026-01-22 16:45:00", "ref_no": "UTR99882203"},
    {"from_account": "987654321001", "to_account": "987654321004", "from_holder": "Sameer Khan", "to_holder": "Vikram Malhotra", "amount": 250000.0, "txn_type": "RTGS", "timestamp": "2026-01-26 10:15:00", "ref_no": "UTR99882204"},
    {"from_account": "987654321001", "to_account": "987654321005", "from_holder": "Sameer Khan", "to_holder": "Tariq Ali", "amount": 190000.0, "txn_type": "IMPS", "timestamp": "2026-02-05 13:20:00", "ref_no": "UTR99882205"},
    {"from_account": "987654321004", "to_account": "987654321006", "from_holder": "Vikram Malhotra", "to_holder": "Rajesh Gowda", "amount": 180000.0, "txn_type": "NEFT", "timestamp": "2026-02-12 15:35:00", "ref_no": "UTR99882206"},
    {"from_account": "987654321005", "to_account": "987654321007", "from_holder": "Tariq Ali", "to_holder": "Imran Qureshi", "amount": 160000.0, "txn_type": "IMPS", "timestamp": "2026-02-18 17:00:00", "ref_no": "UTR99882207"},
    {"from_account": "987654321002", "to_account": "987654321005", "from_holder": "Ananya Deshmukh", "to_holder": "Tariq Ali", "amount": 210000.0, "txn_type": "RTGS", "timestamp": "2026-02-25 12:40:00", "ref_no": "UTR99882208"},
    {"from_account": "987654321003", "to_account": "987654321006", "from_holder": "Deepak Salian", "to_holder": "Rajesh Gowda", "amount": 320000.0, "txn_type": "IMPS", "timestamp": "2026-03-02 09:50:00", "ref_no": "UTR99882209"},
    {"from_account": "987654321001", "to_account": "987654321008", "from_holder": "Sameer Khan", "to_holder": "Karthik Verma", "amount": 490000.0, "txn_type": "RTGS", "timestamp": "2026-03-15 14:30:00", "ref_no": "UTR99882210"}
]

# 10 Cross-Corroborated Field, ANPR/CCTV & Technical Surveillance Reports
# Explicitly links the SAME people, phones, bank accounts, vehicles, and zones across all 4 data sources
SURVEILLANCE_REPORTS = [
    {
        "report_id": "SURV-BLR-2026-001",
        "timestamp": "2026-01-15 10:40:00",
        "surveillance_type": "FIELD_TAIL_ANPR",
        "location": "Koramangala Police Station",
        "cell_tower_id": "TWR-BLR-KRM-01",
        "subjects_observed": ["Vikram Malhotra", "Sameer Khan"],
        "phones_intercepted": ["9886012345", "9886012346"],
        "accounts_observed": ["987654321001", "987654321004"],
        "vehicles_sighted": ["KA-01-AB-1234"],
        "officer_unit": "CCB Technical Surveillance Wing",
        "summary": "ANPR camera and field tail logged black Scorpio KA-01-AB-1234 parked outside Koramangala HDFC commercial branch. Vikram Malhotra and Sameer Khan met for 22 minutes; IMSI geofence captured phones 9886012345 and 9886012346 50 minutes prior to ₹4,20,000 RTGS credit into Account 987654321001."
    },
    {
        "report_id": "SURV-BLR-2026-002",
        "timestamp": "2026-01-16 13:45:00",
        "surveillance_type": "FINANCIAL_BRANCH_CCTV",
        "location": "Whitefield Police Station",
        "cell_tower_id": "TWR-BLR-WHF-03",
        "subjects_observed": ["Ananya Deshmukh", "Sameer Khan"],
        "phones_intercepted": ["9886012348", "9886012346"],
        "accounts_observed": ["987654321002", "987654321001"],
        "vehicles_sighted": [],
        "officer_unit": "Economic Offences Surveillance Unit",
        "summary": "Branch CCTV timestamped Ananya Deshmukh authorizing NEFT batch voucher from Account 987654321002 to Account 987654321001 while coordinating via phone 9886012348 with Sameer Khan (9886012346) outside Whitefield IT corridor."
    },
    {
        "report_id": "SURV-BLR-2026-003",
        "timestamp": "2026-02-02 07:30:00",
        "surveillance_type": "SAFEHOUSE_WATCH",
        "location": "Majestic Police Station",
        "cell_tower_id": "TWR-BLR-MAJ-01",
        "subjects_observed": ["Tariq Ali", "Imran Qureshi"],
        "phones_intercepted": ["9886012349", "9886012350"],
        "accounts_observed": ["987654321005", "987654321007"],
        "vehicles_sighted": ["KA-05-MN-4321"],
        "officer_unit": "Anti-Narcotics Field Surveillance",
        "summary": "Pre-dawn surveillance near Majestic railway parcel gate documented Tariq Ali handing sealed parcels and ATM card linked to Account 987654321007 to Imran Qureshi inside vehicle KA-05-MN-4321. Tower TWR-BLR-MAJ-01 recorded simultaneous activity on 9886012349 and 9886012350."
    },
    {
        "report_id": "SURV-BLR-2026-004",
        "timestamp": "2026-01-26 09:50:00",
        "surveillance_type": "FINANCIAL_BRANCH_CCTV",
        "location": "Indiranagar Police Station",
        "cell_tower_id": "TWR-BLR-IND-02",
        "subjects_observed": ["Vikram Malhotra", "Sameer Khan", "Tariq Ali"],
        "phones_intercepted": ["9886012345", "9886012346", "9886012349"],
        "accounts_observed": ["987654321001", "987654321004", "987654321005"],
        "vehicles_sighted": ["KA-01-AB-1234"],
        "officer_unit": "STF Field Unit Bengaluru",
        "summary": "Covert surveillance at Indiranagar 100ft Road lounge confirmed triad meeting of Vikram Malhotra, Sameer Khan, and Tariq Ali immediately preceding ₹2,50,000 RTGS settlement (UTR99882204) from Account 987654321001 to Vikram Malhotra's conduit Account 987654321004."
    },
    {
        "report_id": "SURV-BLR-2026-005",
        "timestamp": "2026-02-12 15:05:00",
        "surveillance_type": "CCTV_ANPR",
        "location": "Indiranagar Police Station",
        "cell_tower_id": "TWR-BLR-IND-02",
        "subjects_observed": ["Rajesh Gowda", "Vikram Malhotra"],
        "phones_intercepted": ["9886012347", "9886012345"],
        "accounts_observed": ["987654321004", "987654321006"],
        "vehicles_sighted": ["KA-03-XY-9988"],
        "officer_unit": "CCB Technical Surveillance Wing",
        "summary": "Traffic ANPR flagged motorcycle KA-03-XY-9988 ridden by Rajesh Gowda near Indiranagar commercial block. Subsequent ATM vestibule CCTV captured withdrawal confirmation linked to Account 987654321006 minutes after NEFT inflow from Account 987654321004."
    },
    {
        "report_id": "SURV-BLR-2026-006",
        "timestamp": "2026-02-19 08:20:00",
        "surveillance_type": "FIELD_TAIL_ANPR",
        "location": "Jayanagar Police Station",
        "cell_tower_id": "TWR-BLR-JAY-02",
        "subjects_observed": ["Rajesh Gowda", "Bilal Ahmed"],
        "phones_intercepted": ["9886012347", "9886012352"],
        "accounts_observed": ["987654321006"],
        "vehicles_sighted": ["KA-01-AB-1234", "KA-03-XY-9988"],
        "officer_unit": "South Division Crime Surveillance",
        "summary": "CCTV footage from Jayanagar 4th Block captured Rajesh Gowda and Bilal Ahmed conducting reconnaissance in black Scorpio KA-01-AB-1234 and motorbike KA-03-XY-9988 prior to armed assault incident (FIR 104430006202600006)."
    },
    {
        "report_id": "SURV-BLR-2026-007",
        "timestamp": "2026-02-25 12:15:00",
        "surveillance_type": "FINANCIAL_BRANCH_CCTV",
        "location": "Whitefield Police Station",
        "cell_tower_id": "TWR-BLR-WHF-03",
        "subjects_observed": ["Ananya Deshmukh", "Tariq Ali"],
        "phones_intercepted": ["9886012348", "9886012349"],
        "accounts_observed": ["987654321002", "987654321005"],
        "vehicles_sighted": [],
        "officer_unit": "Economic Offences Surveillance Unit",
        "summary": "Physical surveillance at Whitefield hawala clearing desk photographed Ananya Deshmukh exchanging crypto ledger sheets with Tariq Ali 25 minutes before RTGS transfer UTR99882208 (₹2,10,000) from Account 987654321002 to Account 987654321005."
    },
    {
        "report_id": "SURV-BLR-2026-008",
        "timestamp": "2026-03-15 13:55:00",
        "surveillance_type": "TECHNICAL_RF_INTERCEPT",
        "location": "Electronic City Police Station",
        "cell_tower_id": "TWR-BLR-ELC-04",
        "subjects_observed": ["Karthik Verma", "Vikram Malhotra"],
        "phones_intercepted": ["9886012351", "9886012345"],
        "accounts_observed": ["987654321008", "987654321001"],
        "vehicles_sighted": ["KA-01-AB-1234"],
        "officer_unit": "Cyber & Telecom Enforcement Wing",
        "summary": "RF direction-finding sweep in Electronic City Phase-1 located active GSM SIM-box array operated by Karthik Verma. Vikram Malhotra visited premises in KA-01-AB-1234 shortly before ₹4,90,000 RTGS payout (UTR99882210) from Account 987654321001 to Account 987654321008."
    },
    {
        "report_id": "SURV-BLR-2026-009",
        "timestamp": "2026-03-12 06:45:00",
        "surveillance_type": "HIGHWAY_TOLL_ANPR",
        "location": "Mysuru City Police Station",
        "cell_tower_id": "TWR-MYS-GOK-01",
        "subjects_observed": ["Santosh Kulkarni", "Tariq Ali"],
        "phones_intercepted": ["9886012353", "9886012349"],
        "accounts_observed": ["987654321005"],
        "vehicles_sighted": ["KA-05-MN-4321"],
        "officer_unit": "Mysuru CCB Narcotics Surveillance",
        "summary": "Bengaluru-Mysuru expressway ANPR and Gokulam watch team confirmed rendezvous between Tariq Ali and local distributor Santosh Kulkarni using vehicle KA-05-MN-4321 on the morning of MDMA seizure (FIR 104430006202600009)."
    },
    {
        "report_id": "SURV-BLR-2026-010",
        "timestamp": "2026-01-22 16:10:00",
        "surveillance_type": "PORT_CHECKPOINT_CCTV",
        "location": "Mangaluru North Police Station",
        "cell_tower_id": "TWR-MLR-PRT-01",
        "subjects_observed": ["Deepak Salian", "Sameer Khan"],
        "phones_intercepted": ["9886012354", "9886012346"],
        "accounts_observed": ["987654321003", "987654321001"],
        "vehicles_sighted": [],
        "officer_unit": "Mangaluru Coastal Intelligence Unit",
        "summary": "Port approach CCTV and telecom tower dump (TWR-MLR-PRT-01) placed Deepak Salian in call contact with Sameer Khan 35 minutes prior to ₹5,80,000 IMPS wire (UTR99882203) from Account 987654321003 to Syndicate Treasury Account 987654321001."
    }
]


def _write_datasets_to_dir(target_dir: str):
    # 1. Write FIRs JSON
    with open(os.path.join(target_dir, "synthetic_firs", "firs.json"), "w", encoding="utf-8") as f:
        json.dump(SYNTHETIC_FIRS, f, indent=2)

    # 2. Write CDR CSV
    cdr_csv_path = os.path.join(target_dir, "cdr", "CDR_SYNDICATE_2026.csv")
    with open(cdr_csv_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["caller_number", "receiver_number", "timestamp", "duration_sec", "cell_tower_id", "call_type"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(CDR_RECORDS)

    # 3. Write Bank CSV (with KYC holder columns for cross-source entity resolution)
    bank_csv_path = os.path.join(target_dir, "bank", "BANK_TXN_LAYERED_2026.csv")
    with open(bank_csv_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["from_account", "to_account", "from_holder", "to_holder", "amount", "txn_type", "timestamp", "ref_no"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(BANK_RECORDS)

    # 4. Write Surveillance Reports JSON & CSV
    surv_json_path = os.path.join(target_dir, "surveillance", "SURVEILLANCE_REPORTS_2026.json")
    with open(surv_json_path, "w", encoding="utf-8") as f:
        json.dump(SURVEILLANCE_REPORTS, f, indent=2)

    surv_csv_path = os.path.join(target_dir, "surveillance", "SURVEILLANCE_REPORTS_2026.csv")
    with open(surv_csv_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "report_id", "timestamp", "surveillance_type", "location", "cell_tower_id",
            "subjects_observed", "phones_intercepted", "accounts_observed",
            "vehicles_sighted", "officer_unit", "summary"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in SURVEILLANCE_REPORTS:
            writer.writerow({
                "report_id": rec["report_id"],
                "timestamp": rec["timestamp"],
                "surveillance_type": rec["surveillance_type"],
                "location": rec["location"],
                "cell_tower_id": rec["cell_tower_id"],
                "subjects_observed": "; ".join(rec["subjects_observed"]),
                "phones_intercepted": "; ".join(rec["phones_intercepted"]),
                "accounts_observed": "; ".join(rec["accounts_observed"]),
                "vehicles_sighted": "; ".join(rec["vehicles_sighted"]),
                "officer_unit": rec["officer_unit"],
                "summary": rec["summary"]
            })


def generate_datasets():
    _write_datasets_to_dir(DATA_DIR)
    _write_datasets_to_dir(ROOT_DATA_DIR)
    print(
        f"Generated {len(SYNTHETIC_FIRS)} FIR records, {len(CDR_RECORDS)} CDR records, "
        f"{len(BANK_RECORDS)} Bank transactions, and {len(SURVEILLANCE_REPORTS)} Surveillance reports."
    )

if __name__ == "__main__":
    generate_datasets()
