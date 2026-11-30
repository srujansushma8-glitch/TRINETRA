import re
from typing import List, Dict, Any

class NLQueryService:
    @staticmethod
    def process_query(query_text: str, graph) -> Dict[str, Any]:
        """Translates natural language questions into deterministic graph queries & results."""
        q = query_text.strip().lower()
        G = graph.graph

        # --------------------------------------------------------------------
        # 0. Cross-Source Intelligence Fusion lookup ("all four sources", "cross-source")
        # --------------------------------------------------------------------
        if any(kw in q for kw in ["cross source", "cross-source", "all four", "four sources", "all 4", "multi-source", "all sources"]):
            from app.services.analytics_service import AnalyticsService
            fusion = AnalyticsService.get_cross_source_correlations()
            results = []
            for p in fusion.get("matched_persons", []):
                results.append({
                    "id": p["entity_id"],
                    "name": p["name"],
                    "type": f"Person ({p['source_count']}/4 Sources)",
                    "sources": p["sources"],
                    "preview": (
                        f"Sources: {', '.join(p['sources'])} | "
                        f"FIRs: {len(p['firs'])}, CDR Calls: {p['cdr_call_count']}, "
                        f"Bank A/C: {', '.join(p['bank_accounts']) or 'None'}, "
                        f"Surveillance: {len(p['surveillance_reports'])}"
                    )
                })
            return {
                "matched_intent": "CROSS_SOURCE_CORRELATION",
                "query_interpreted": "Identify syndicate persons & accounts corroborated across FIR, CDR, Bank, and Surveillance sources",
                "total_results": len(results),
                "results": results,
                "explanation": (
                    f"Identified {fusion['total_four_source_persons']} person(s) and "
                    f"{fusion['total_four_source_accounts']} bank account(s) linked across all 4 intelligence sources "
                    f"(FIR, CDR, Bank, Surveillance)."
                )
            }

        # --------------------------------------------------------------------
        # 0b. Surveillance Report lookup ("surveillance", "sighted", "cctv", "anpr")
        # --------------------------------------------------------------------
        if any(kw in q for kw in ["surveillance", "sighted", "cctv", "anpr", "field report", "surv-"]):
            surv_results = []
            for node, data in G.nodes(data=True):
                if data.get("label") == "SurveillanceReport":
                    subjects = [
                        G.nodes[u].get("name", u)
                        for u, _, d in G.in_edges(node, data=True)
                        if d.get("type") == "SIGHTED_IN" and G.nodes[u].get("label") == "Person"
                    ]
                    accounts = [
                        u for u, _, d in G.in_edges(node, data=True)
                        if d.get("type") == "OBSERVED_IN" and G.nodes[u].get("label") == "BankAccount"
                    ]
                    vehicles = [
                        u for u, _, d in G.in_edges(node, data=True)
                        if d.get("type") == "SIGHTED_IN" and G.nodes[u].get("label") == "Vehicle"
                    ]
                    searchable = f"{node} {data.get('location', '')} {data.get('summary', '')} {' '.join(subjects)} {' '.join(accounts)} {' '.join(vehicles)}".lower()
                    # Filter if user asked about a specific location/person/id inside surveillance query
                    filter_terms = [t for t in re.findall(r'[a-z0-9-]+', q) if len(t) >= 4 and t not in {"surveillance", "report", "reports", "sighted", "cctv", "anpr", "show", "list", "find", "field", "where", "were"}]
                    if not filter_terms or any(ft in searchable for ft in filter_terms):
                        surv_results.append({
                            "id": node,
                            "name": f"{node} ({data.get('surveillance_type', 'FIELD')})",
                            "type": "SurveillanceReport",
                            "timestamp": data.get("timestamp", "N/A"),
                            "location": data.get("location", "N/A"),
                            "subjects": subjects,
                            "accounts": accounts,
                            "vehicles": vehicles,
                            "preview": f"{data.get('timestamp', '')} @ {data.get('location', '')} | Subjects: {', '.join(subjects)} | Accounts: {', '.join(accounts) or 'N/A'}"
                        })
            surv_results.sort(key=lambda x: x["timestamp"])
            if surv_results:
                return {
                    "matched_intent": "SURVEILLANCE_REPORT_LOOKUP",
                    "query_interpreted": f"Retrieve field/CCTV/ANPR surveillance reports matching '{query_text}'",
                    "total_results": len(surv_results),
                    "results": surv_results,
                    "explanation": f"Found {len(surv_results)} surveillance report(s) correlating physical sightings with telecom, FIR, and bank records."
                }

        # --------------------------------------------------------------------
        # 0c. Vehicle plate lookup (e.g., KA-01-AB-1234)
        # --------------------------------------------------------------------
        veh_match = re.search(r'\b([a-z]{2}[-\s]?\d{1,2}[-\s]?[a-z]{1,3}[-\s]?\d{4})\b', q)
        if veh_match:
            plate = veh_match.group(1).upper().replace(" ", "-")
            if G.has_node(plate):
                linked = []
                for u, _, d in G.in_edges(plate, data=True):
                    u_data = G.nodes.get(u, {})
                    linked.append({
                        "id": u,
                        "name": u_data.get("name", u),
                        "type": u_data.get("label", "Entity"),
                        "relationship": d.get("type", "LINKED"),
                        "source_record": d.get("source_record", "")
                    })
                for _, v, d in G.out_edges(plate, data=True):
                    v_data = G.nodes.get(v, {})
                    linked.append({
                        "id": v,
                        "name": v_data.get("name", v),
                        "type": v_data.get("label", "Entity"),
                        "relationship": d.get("type", "LINKED"),
                        "source_record": d.get("source_record", "")
                    })
                return {
                    "matched_intent": "ENTITY_ASSOCIATION_EXPANSION",
                    "query_interpreted": f"Trace all FIRs, suspects, and surveillance sightings linked to vehicle {plate}",
                    "total_results": len(linked),
                    "results": linked,
                    "explanation": f"Vehicle {plate} is linked to {len(linked)} record(s) across FIR and Surveillance sources."
                }

        # --------------------------------------------------------------------
        # 1. FIR & Crime Number lookup (18-digit CrimeNo or 9-digit CaseNo or "FIR ...")
        # --------------------------------------------------------------------
        crime_no_match = re.search(r'\b\d{18}\b', q)
        case_no_match = re.search(r'\b202\d{6}\b', q)
        if crime_no_match or case_no_match or ('fir' in q and any(c.isdigit() for c in q)):
            search_num = crime_no_match.group(0) if crime_no_match else (case_no_match.group(0) if case_no_match else "")
            matched_firs = []
            for node, data in G.nodes(data=True):
                if data.get("label") == "FIR":
                    c_no = str(data.get("crime_no", ""))
                    case_n = str(data.get("case_no", ""))
                    if (search_num and (search_num in c_no or search_num in case_n)) or (not search_num and any(tok in data.get("name", "").lower() for tok in q.split() if len(tok) >= 3)):
                        # Get connected accused, complainants, and locations
                        accused = []
                        complainants = []
                        location = None
                        for u, _, d in G.in_edges(node, data=True):
                            u_data = G.nodes.get(u, {})
                            if d.get("type") == "ACCUSED_IN":
                                accused.append({"id": u, "name": u_data.get("name", u), "alias": u_data.get("alias", "")})
                            elif d.get("type") == "FILED_FIR":
                                complainants.append({"id": u, "name": u_data.get("name", u)})
                        for _, v, d in G.out_edges(node, data=True):
                            if d.get("type") == "OCCURRED_IN":
                                location = G.nodes.get(v, {}).get("name", v)

                        matched_firs.append({
                            "id": node,
                            "crime_no": c_no,
                            "case_no": case_n,
                            "registered_date": data.get("registered_date", "N/A"),
                            "station": data.get("station", "N/A"),
                            "district": data.get("district", "N/A"),
                            "crime_head": data.get("crime_head", "N/A"),
                            "accused": accused,
                            "complainants": complainants,
                            "location": location
                        })

            if matched_firs:
                return {
                    "matched_intent": "FIR_RECORD_LOOKUP",
                    "query_interpreted": f"Retrieve official Karnataka Police FIR details for Crime/Case query '{query_text}'",
                    "total_results": len(matched_firs),
                    "results": matched_firs,
                    "explanation": f"Retrieved {len(matched_firs)} conforming Police FIR record(s) matching Crime/Case identifiers."
                }

        # --------------------------------------------------------------------
        # 2. Bank account lookup & Transaction searches
        # --------------------------------------------------------------------
        account_match = re.search(r'\b(98765\d{7}|acc(?:ount)?\s*#?\s*(\d+))\b', q)
        target_account = None
        if account_match:
            target_account = account_match.group(1) if not account_match.group(2) else account_match.group(2)
        elif "account" in q:
            acc_cand = re.search(r'\b\d{10,16}\b', q)
            if acc_cand:
                target_account = acc_cand.group(0)

        if target_account:
            txns = []
            for u, v, d in G.edges(data=True):
                if d.get("type") == "TRANSFERRED_TO":
                    if u == target_account or target_account in u:
                        txns.append({
                            "direction": "OUTGOING",
                            "from_account": u,
                            "to_account": v,
                            "amount": d.get("amount", 0.0),
                            "ref": d.get("ref_no", "N/A"),
                            "timestamp": d.get("timestamp", "N/A"),
                            "source_record": d.get("source_record", "BANK")
                        })
                    elif v == target_account or target_account in v:
                        txns.append({
                            "direction": "INCOMING",
                            "from_account": u,
                            "to_account": v,
                            "amount": d.get("amount", 0.0),
                            "ref": d.get("ref_no", "N/A"),
                            "timestamp": d.get("timestamp", "N/A"),
                            "source_record": d.get("source_record", "BANK")
                        })
            if txns:
                return {
                    "matched_intent": "ACCOUNT_TRANSACTION_LOOKUP",
                    "query_interpreted": f"Retrieve fund flow transactions linked to account {target_account}",
                    "total_results": len(txns),
                    "results": txns,
                    "explanation": f"Found {len(txns)} financial ledger transactions associated with account {target_account}."
                }

        # Threshold queries: "Transactions above 200000", "Transfers > 50000", "amount over 100000"
        amount_match = re.search(r'(?:above|greater than|over|more than|exceeding|>=|>|\+)\s*(?:rs\.?|inr|₹)?\s*(\d+)', q)
        if not amount_match:
            amount_match = re.search(r'(?:transfers?|transactions?|funds?|money|amount)\s+(?:of\s+)?(?:rs\.?|inr|₹)?\s*(\d+)', q)

        is_finance_kw = any(w in q for w in ["transaction", "transactions", "transfer", "transfers", "money", "fund", "funds", "account", "txn", "txns", "rtgs", "neft", "imps", "layering", "hawala"])

        if amount_match and (is_finance_kw or "above" in q or "greater" in q or "over" in q):
            threshold = float(amount_match.group(1))
            txns = []
            for u, v, d in G.edges(data=True):
                if d.get("type") == "TRANSFERRED_TO":
                    amt = float(d.get("amount", 0.0))
                    if amt >= threshold:
                        txns.append({
                            "from_account": u,
                            "to_account": v,
                            "amount": amt,
                            "ref": d.get("ref_no", "N/A"),
                            "timestamp": d.get("timestamp", "N/A"),
                            "txn_type": d.get("txn_type", "TRANSFER"),
                            "source_record": d.get("source_record", "BANK")
                        })
            txns.sort(key=lambda x: x["amount"], reverse=True)
            return {
                "matched_intent": "FINANCIAL_THRESHOLD_SEARCH",
                "query_interpreted": f"Filter all inter-account transfers equal to or exceeding ₹{threshold:,.2f}",
                "total_results": len(txns),
                "results": txns,
                "explanation": f"Identified {len(txns)} transactions meeting or exceeding ₹{threshold:,.2f}."
            }
        elif is_finance_kw and ("all" in q or "list" in q or "show" in q or "layer" in q or len(q.split()) <= 2):
            txns = []
            for u, v, d in G.edges(data=True):
                if d.get("type") == "TRANSFERRED_TO":
                    txns.append({
                        "from_account": u,
                        "to_account": v,
                        "amount": float(d.get("amount", 0.0)),
                        "ref": d.get("ref_no", "N/A"),
                        "timestamp": d.get("timestamp", "N/A"),
                        "txn_type": d.get("txn_type", "TRANSFER"),
                        "source_record": d.get("source_record", "BANK")
                    })
            txns.sort(key=lambda x: x["amount"], reverse=True)
            return {
                "matched_intent": "FINANCIAL_SUMMARY_LOOKUP",
                "query_interpreted": "List primary bank transactions in the intelligence graph",
                "total_results": len(txns),
                "results": txns[:15],
                "explanation": f"Displaying {min(len(txns), 15)} high-value financial transfers from evidentiary records."
            }

        # --------------------------------------------------------------------
        # 3. Phone communication lookup: "Who called X", "calls involving X", "9886012345"
        # --------------------------------------------------------------------
        phone_match = re.search(r'\b[6-9]\d{9}\b', q)
        if phone_match or (any(w in q for w in ["call", "dial", "cdr", "phone", "caller", "receiver", "mobile"]) and re.search(r'\b\d{8,12}\b', q)):
            target_phone = phone_match.group(0) if phone_match else re.search(r'\b\d{8,12}\b', q).group(0)
            connected_nodes = []
            owners = []
            for u, _, d in G.in_edges(target_phone, data=True):
                if d.get("type") == "OWNS":
                    owners.append(G.nodes[u].get("name", u))

            for u, v, d in G.edges(data=True):
                if d.get("type") == "CALLED":
                    if u == target_phone:
                        target_name = G.nodes.get(v, {}).get("name", v)
                        connected_nodes.append({
                            "direction": "OUTGOING",
                            "target": v,
                            "target_name": target_name,
                            "duration_sec": d.get("duration_sec", 0),
                            "timestamp": d.get("timestamp", "N/A"),
                            "cell_tower_id": d.get("cell_tower_id", "N/A"),
                            "source_record": d.get("source_record", "CDR")
                        })
                    elif v == target_phone:
                        source_name = G.nodes.get(u, {}).get("name", u)
                        connected_nodes.append({
                            "direction": "INCOMING",
                            "source": u,
                            "source_name": source_name,
                            "duration_sec": d.get("duration_sec", 0),
                            "timestamp": d.get("timestamp", "N/A"),
                            "cell_tower_id": d.get("cell_tower_id", "N/A"),
                            "source_record": d.get("source_record", "CDR")
                        })

            if connected_nodes or G.has_node(target_phone):
                owner_str = f" (Subscribed/Owned by: {', '.join(owners)})" if owners else ""
                return {
                    "matched_intent": "CDR_COMMUNICATION_LOOKUP",
                    "query_interpreted": f"Find all CDR communications involving phone {target_phone}{owner_str}",
                    "total_results": len(connected_nodes),
                    "results": connected_nodes,
                    "explanation": f"Found {len(connected_nodes)} CDR call records for line {target_phone}{owner_str}."
                }

        # --------------------------------------------------------------------
        # 4. Crime Category / Head search (e.g. Cyber Crime, Narcotics, Extortion, Arms)
        # --------------------------------------------------------------------
        heads = {
            "cyber": "Cyber Crime",
            "narcotic": "Narcotics",
            "drugs": "Narcotics",
            "extort": "Extortion",
            "arms": "Arms & Explosives",
            "hawala": "Hawala & Money Laundering",
            "organized": "Organized Crime"
        }
        for token, head_name in heads.items():
            if token in q:
                matching_firs = []
                for node, data in G.nodes(data=True):
                    if data.get("label") == "FIR":
                        fir_head = data.get("crime_head", "")
                        if token in fir_head.lower():
                            accused = [G.nodes[u].get("name", u) for u, _, d in G.in_edges(node, data=True) if d.get("type") == "ACCUSED_IN"]
                            matching_firs.append({
                                "id": node,
                                "crime_no": data.get("crime_no"),
                                "case_no": data.get("case_no"),
                                "crime_head": fir_head,
                                "station": data.get("station"),
                                "registered_date": data.get("registered_date"),
                                "accused": accused
                            })
                if matching_firs:
                    return {
                        "matched_intent": "CRIME_CATEGORY_SEARCH",
                        "query_interpreted": f"Identify all registered FIR cases categorized under '{head_name}'",
                        "total_results": len(matching_firs),
                        "results": matching_firs,
                        "explanation": f"Found {len(matching_firs)} case(s) categorized under {head_name} in the Karnataka Police register."
                    }

        # --------------------------------------------------------------------
        # 5. Entity / Person / Alias lookup (Ego network expansion)
        # --------------------------------------------------------------------
        for node, data in G.nodes(data=True):
            name = data.get("name", "").lower()
            alias = data.get("alias", "").lower()
            node_id_lower = node.lower()

            is_match = False
            if len(name) >= 3 and (name in q or any(tok in name.split() for tok in q.split() if len(tok) >= 4)):
                is_match = True
            elif len(alias) >= 3 and alias in q:
                is_match = True
            elif len(q) >= 4 and q in node_id_lower:
                is_match = True

            if is_match:
                neighbors = list(G.neighbors(node))
                in_neighbors = [u for u, _ in G.in_edges(node)]
                all_connected = list(set(neighbors + in_neighbors))

                neighbor_details = []
                for n in all_connected:
                    n_data = G.nodes.get(n, {})
                    rels = []
                    for _, _, d in G.edges([node, n], data=True):
                        rels.append(d.get("type", "CONNECTED_TO"))
                    for _, _, d in G.edges([n, node], data=True):
                        rels.append(d.get("type", "CONNECTED_TO"))

                    neighbor_details.append({
                        "id": n,
                        "name": n_data.get("name", n),
                        "type": n_data.get("label", "Entity"),
                        "relationship": ", ".join(list(set(rels))) or "ASSOCIATED"
                    })

                return {
                    "matched_intent": "ENTITY_ASSOCIATION_EXPANSION",
                    "query_interpreted": f"Extract intelligence association perimeter around entity '{data.get('name')}' ({data.get('label', 'Entity')})",
                    "total_results": len(neighbor_details),
                    "results": neighbor_details,
                    "explanation": f"Entity '{data.get('name')}' ({data.get('label')}) has {len(neighbor_details)} immediate links in the knowledge graph."
                }

        # --------------------------------------------------------------------
        # 6. Fallback Semantic / Keyword Search across all Graph Nodes
        # --------------------------------------------------------------------
        stop_words = {"who", "what", "where", "when", "how", "is", "are", "the", "in", "to", "for", "and", "of", "with", "show", "get", "find", "list", "all"}
        tokens = [t for t in re.findall(r'[a-zA-Z0-9]+', q) if len(t) >= 3 and t not in stop_words]

        semantic_matches = []
        for node, data in G.nodes(data=True):
            score = 0
            n_text = f"{node} {data.get('name', '')} {data.get('alias', '')} {data.get('station', '')} {data.get('crime_head', '')} {data.get('phone', '')}".lower()
            for t in tokens:
                if t in n_text:
                    score += 1
            if score > 0:
                deg = G.degree(node)
                semantic_matches.append({
                    "id": node,
                    "name": data.get("name", node),
                    "type": data.get("label", "Entity"),
                    "relevance_score": score,
                    "degree": deg,
                    "preview": f"{data.get('label', 'Entity')} with {deg} connection(s)"
                })

        if semantic_matches:
            semantic_matches.sort(key=lambda x: (x["relevance_score"], x["degree"]), reverse=True)
            top_matches = semantic_matches[:10]
            return {
                "matched_intent": "SEMANTIC_ENTITY_SEARCH",
                "query_interpreted": f"Semantic entity keyword search for terms: {', '.join(tokens)}",
                "total_results": len(top_matches),
                "results": top_matches,
                "explanation": f"Identified {len(top_matches)} matching entities across the knowledge graph."
            }

        return {
            "matched_intent": "GENERAL_GRAPH_SEARCH",
            "query_interpreted": f"Semantic query: '{query_text}'",
            "total_results": 0,
            "results": [],
            "explanation": "No direct matches found. Try asking: 'Who called 9886012345?', 'Transactions above 200000', 'Who is connected to Vikram Malhotra?', 'Crime No. 104430006202600001', or 'Account 987654321004'."
        }
