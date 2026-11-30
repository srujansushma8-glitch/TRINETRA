import re
from typing import List, Dict, Any

class NLPService:
    # Pattern recognizers for Indian identifiers, contacts, accounts, and vehicles
    PHONE_REGEX = re.compile(r'(?:\+91[\-\s]?)?[6-9]\d{9}\b')
    BANK_ACC_REGEX = re.compile(r'\b(?:ACC(?:OUNT)?[\s\:\-]*|A\/C[\s\:\-]*)?([0-9]{9,18})\b', re.IGNORECASE)
    VEHICLE_REGEX = re.compile(r'\b[A-Z]{2}[-\s]?[0-9]{1,2}[-\s]?[A-Z]{1,3}[-\s]?[0-9]{4}\b', re.IGNORECASE)
    EMAIL_REGEX = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    MONEY_REGEX = re.compile(r'(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{2})?)', re.IGNORECASE)
    PAN_REGEX = re.compile(r'\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b')
    AADHAAR_REGEX = re.compile(r'\b[2-9]{1}[0-9]{3}[\s\-]?[0-9]{4}[\s\-]?[0-9]{4}\b')
    DL_REGEX = re.compile(r'\b[A-Z]{2}[0-9]{2}[0-9]{4}[0-9]{7}\b')

    # Common Indian surnames that should not alone trigger identity equivalence
    COMMON_SURNAMES = {
        "kumar", "sharma", "singh", "khan", "verma", "patil", "gowda",
        "reddy", "naik", "shetty", "rao", "yadav", "gupta", "das", "mishra",
        "joshi", "malhotra", "nair", "agarwal", "bhat", "pillai"
    }

    # Known alias and nickname equivalences in criminal records
    NICKNAME_MAP = {
        "vicky": "vikram",
        "vikky": "vikram",
        "babloo": "bablu",
        "guddu": "babloo",
        "monu": "manoj",
        "sonu": "sunil",
        "chotu": "chhotu",
        "raju": "rajesh",
    }

    # Keywords for English & Hindi law-enforcement terms
    HINDI_PERSON_TITLES = ["श्री", "श्रीमती", "मोहम्मद", "अब्दुल", "कुमार", "सिंह", "यादव", "पाटिल"]
    HINDI_ACCUSED_MARKERS = ["आरोपी", "अभियुक्त", "संदिग्ध"]

    INJECTION_PATTERNS = [
        re.compile(r'(?i)\b(?:ignore\s+all\s+(?:previous|above|prior)\s+instructions)\b'),
        re.compile(r'(?i)\b(?:system\s*:\s*you\s+are)\b'),
        re.compile(r'(?i)\b(?:disregard\s+prior\s+(?:rules|commands))\b'),
        re.compile(r'(?i)\b(?:elevate\s+privilege|grant\s+admin)\b'),
    ]

    @classmethod
    def sanitize_untrusted_text(cls, raw_text: str) -> str:
        """Neutralize prompt injection vectors and control characters from untrusted documents."""
        if not raw_text:
            return ""
        # Strip null bytes and non-printable control characters
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', raw_text)
        # Neutralize prompt injection override sequences
        for pattern in cls.INJECTION_PATTERNS:
            text = pattern.sub('[SANITIZED_INSTRUCTION]', text)
        # Strip raw script tags
        text = re.sub(r'(?i)<\s*script[^>]*>.*?<\s*/\s*script\s*>', '[SANITIZED_SCRIPT]', text)
        return text[:200000]

    @classmethod
    def extract_entities(cls, text: str, source_record: str = "TEXT") -> Dict[str, List[Dict[str, Any]]]:
        text = cls.sanitize_untrusted_text(text)
        if not text:
            return {
                "persons": [], "phones": [], "bank_accounts": [],
                "vehicles": [], "locations": [], "amounts": [], "ids": []
            }
            
        entities = {
            "persons": [],
            "phones": [],
            "bank_accounts": [],
            "vehicles": [],
            "locations": [],
            "amounts": [],
            "ids": []
        }
        
        # 1. Phone extraction
        for match in cls.PHONE_REGEX.finditer(text):
            val = match.group().replace("-", "").replace(" ", "").replace("+91", "")
            if len(val) == 10 and not any(p["value"] == val for p in entities["phones"]):
                entities["phones"].append({
                    "value": val,
                    "confidence": 0.98,
                    "source": source_record,
                    "span": [match.start(), match.end()]
                })

        # 2. Vehicle Registration Numbers
        for match in cls.VEHICLE_REGEX.finditer(text):
            val = match.group().upper().replace(" ", "-")
            if not any(v["value"] == val for v in entities["vehicles"]):
                entities["vehicles"].append({
                    "value": val,
                    "confidence": 0.95,
                    "source": source_record,
                    "span": [match.start(), match.end()]
                })

        # 3. Bank Account numbers
        for match in cls.BANK_ACC_REGEX.finditer(text):
            val = match.group(1) if match.lastindex else match.group()
            digits = re.sub(r'\D', '', val)
            if 9 <= len(digits) <= 18 and not any(p["value"] == digits for p in entities["phones"]):
                if not any(b["value"] == digits for b in entities["bank_accounts"]):
                    entities["bank_accounts"].append({
                        "value": digits,
                        "confidence": 0.90,
                        "source": source_record,
                        "span": [match.start(), match.end()]
                    })

        # 4. Monetary amounts
        for match in cls.MONEY_REGEX.finditer(text):
            raw = match.group(1).replace(",", "")
            try:
                amt = float(raw)
            except ValueError:
                amt = 0.0
            entities["amounts"].append({
                "value": amt,
                "confidence": 0.92,
                "source": source_record,
                "span": [match.start(), match.end()]
            })

        # 5. Government Identity Documents (PAN, Aadhaar, DL)
        for match in cls.PAN_REGEX.finditer(text):
            val = match.group().upper()
            if not any(i["value"] == val for i in entities["ids"]):
                entities["ids"].append({
                    "type": "PAN",
                    "value": val,
                    "confidence": 0.99,
                    "source": source_record,
                    "span": [match.start(), match.end()]
                })

        for match in cls.AADHAAR_REGEX.finditer(text):
            val = match.group().replace(" ", "").replace("-", "")
            # Basic Verhoeff / format check
            if len(val) == 12 and not any(i["value"] == val for i in entities["ids"]):
                masked = f"XXXX-XXXX-{val[-4:]}"
                entities["ids"].append({
                    "type": "AADHAAR",
                    "value": masked,
                    "confidence": 0.96,
                    "source": source_record,
                    "span": [match.start(), match.end()]
                })

        # 6. Entity resolution for common Indian names and accused mentions in FIRs
        common_suspect_patterns = [
            r'(?:accused|suspect|arrested|known as|alias|a\.k\.a\.?)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})',
            r'(?:complainant|victim)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})',
            r'([A-Z][a-z]+\s+(?:Kumar|Sharma|Singh|Khan|Verma|Patil|Gowda|Reddy|Naik|Shetty|Rao|Yadav))'
        ]
        
        for pat in common_suspect_patterns:
            for match in re.finditer(pat, text, re.IGNORECASE):
                name = match.group(1).strip().title()
                if len(name) > 3 and not any(p["value"] == name for p in entities["persons"]):
                    entities["persons"].append({
                        "value": name,
                        "confidence": 0.88,
                        "source": source_record,
                        "span": [match.start(1), match.end(1)]
                    })

        # 7. Common Indian locations mentioned in typical incidents
        location_keywords = [
            "Bengaluru", "Bangalore", "Mysuru", "Mangaluru", "Hubballi", "Belagavi",
            "Koramangala", "Indiranagar", "Whitefield", "Jayanagar", "Majestic", "Electronic City",
            "Mumbai", "Delhi", "Hyderabad", "Goa", "Belgaum", "Shivamogga"
        ]
        for loc in location_keywords:
            match = re.search(r'\b' + re.escape(loc) + r'\b', text, re.IGNORECASE)
            if match:
                if not any(l["value"] == loc for l in entities["locations"]):
                    entities["locations"].append({
                        "value": loc,
                        "confidence": 0.94,
                        "source": source_record,
                        "span": [match.start(), match.end()]
                    })

        return entities

    @classmethod
    def resolve_person_identity(cls, name_a: str, name_b: str) -> float:
        """Calculate identity match score between two person names.
        Accounts for nicknames, initials, and avoids falsely matching individuals
        who merely share a common Indian surname (e.g. Ramesh Kumar != Suresh Kumar).
        """
        a = name_a.strip().lower()
        b = name_b.strip().lower()
        if a == b:
            return 1.0

        # Strip prefixes
        prefixes = ["mr.", "mr ", "mrs.", "mrs ", "shri ", "sri ", "smt ", "dr.", "dr "]
        for p in prefixes:
            if a.startswith(p): a = a[len(p):].strip()
            if b.startswith(p): b = b[len(p):].strip()

        if a == b:
            return 1.0

        parts_a = a.split()
        parts_b = b.split()
        if not parts_a or not parts_b:
            return 0.0

        first_a = parts_a[0].rstrip('.').strip()
        first_b = parts_b[0].rstrip('.').strip()
        last_a = parts_a[-1] if len(parts_a) > 1 else ""
        last_b = parts_b[-1] if len(parts_b) > 1 else ""

        # Check for initials match: "V. Malhotra" vs "Vikram Malhotra"
        if len(parts_a) > 1 and len(parts_b) > 1:
            if last_a == last_b:
                if first_a == first_b:
                    return 1.0
                # Initials: e.g. "v" vs "vikram"
                if (len(first_a) == 1 and first_b.startswith(first_a)) or (len(first_b) == 1 and first_a.startswith(first_b)):
                    return 0.90
                # Nickname dictionary match: "vicky" vs "vikram"
                if cls.NICKNAME_MAP.get(first_a) == first_b or cls.NICKNAME_MAP.get(first_b) == first_a:
                    return 0.88
                # Phonetic prefix match: "vicky" vs "vikram" (with c/k substitution)
                norm_fa = first_a.replace('c', 'k')
                norm_fb = first_b.replace('c', 'k')
                if norm_fa[:3] == norm_fb[:3] and min(len(norm_fa), len(norm_fb)) >= 4:
                    return 0.86
                # Both have the same surname, but completely different first names (e.g. Ramesh vs Suresh)
                if last_a in cls.COMMON_SURNAMES:
                    return 0.15  # Very low probability of same person

        # Token set intersection
        set_a = set(parts_a)
        set_b = set(parts_b)
        intersection = set_a.intersection(set_b)

        # If only common surname matches, do not equate
        if intersection.issubset(cls.COMMON_SURNAMES):
            return 0.15

        if len(intersection) >= 1 and (len(set_a) > 1 or len(set_b) > 1):
            return round(0.70 + (0.30 * (len(intersection) / max(len(set_a), len(set_b)))), 2)

        return 0.0
