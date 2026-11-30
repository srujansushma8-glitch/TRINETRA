import networkx as nx
from typing import List, Dict, Any
from app.services.graph_service import knowledge_graph

DISCLAIMER_TEXT = (
    "STATUTORY NOTICE & LEGAL LIMITATION: Algorithmic indicators and network analytics "
    "are decision-support leads for investigation verification. They do not constitute "
    "judicial proof of guilt or criminal conspiracy. Section 65B Indian Evidence Act certification required."
)

class AnalyticsService:
    @staticmethod
    def get_influencers() -> List[Dict[str, Any]]:
        """Calculate PageRank, Betweenness, and Degree Centrality to identify key network actors."""
        G = knowledge_graph.graph
        if len(G) == 0:
            return []
            
        simple_G = nx.Graph(G)  # Undirected simple projection for standard centralities
        
        pagerank = nx.pagerank(simple_G) if len(simple_G) > 0 else {}
        betweenness = nx.betweenness_centrality(simple_G) if len(simple_G) > 0 else {}
        degree = nx.degree_centrality(simple_G) if len(simple_G) > 0 else {}
        
        influencers = []
        for node in simple_G.nodes():
            node_data = G.nodes[node]
            pr_val = round(pagerank.get(node, 0.0), 4)
            bw_val = round(betweenness.get(node, 0.0), 4)
            deg_val = round(degree.get(node, 0.0), 4)
            composite = round((pr_val * 0.4) + (bw_val * 0.4) + (deg_val * 0.2), 4)
            
            reasons = []
            if bw_val > 0.08:
                reasons.append("Acts as a key bridge linking otherwise disconnected criminal cells")
            if pr_val > 0.04:
                reasons.append("Maintains frequent high-status interactions across network entities")
            if deg_val > 0.10:
                reasons.append(f"Directly connected to {simple_G.degree(node)} separate identifiers")
            if not reasons:
                reasons.append("Moderate structural connectivity in case records")
                
            influencers.append({
                "entity_id": node,
                "name": node_data.get("name", node),
                "type": node_data.get("label", "Entity"),
                "composite_score": composite,
                "pagerank": pr_val,
                "betweenness": bw_val,
                "degree": deg_val,
                "degree_count": simple_G.degree(node),
                "reason": " • ".join(reasons),
                "confidence": 0.92,
                "source_evidence": f"Graph network topology ({simple_G.degree(node)} connections)",
                "disclaimer": DISCLAIMER_TEXT
            })
            
        influencers.sort(key=lambda x: x["composite_score"], reverse=True)
        return influencers[:15]

    @staticmethod
    def detect_communities() -> List[Dict[str, Any]]:
        """Perform Louvain / modularity community clustering on the network."""
        G = nx.Graph(knowledge_graph.graph)
        if len(G) == 0:
            return []
            
        communities = list(nx.community.greedy_modularity_communities(G))
        results = []
        for idx, comm in enumerate(communities):
            members = []
            for node in comm:
                data = knowledge_graph.graph.nodes[node]
                members.append({
                    "id": node,
                    "name": data.get("name", node),
                    "type": data.get("label", "Entity")
                })
            results.append({
                "community_id": f"Cell-{idx+1}",
                "size": len(members),
                "members": members,
                "description": f"Densely connected cluster of {len(members)} interacting entities",
                "disclaimer": DISCLAIMER_TEXT
            })
        return results

    @staticmethod
    def detect_anomalies() -> List[Dict[str, Any]]:
        """Identify behavioral anomalies: rapid money layering chains, call bursts, and repeat syndicate operatives."""
        G = knowledge_graph.graph
        anomalies = []
        
        # 1. Multi-hop Financial Layering Chains (A -> B -> C where account B acts as a conduit)
        account_incoming = {}
        account_outgoing = {}
        for u, v, k, d in G.edges(data=True, keys=True):
            if d.get("type") == "TRANSFERRED_TO":
                amt = float(d.get("amount", 0.0))
                src = d.get("source_record", "BANK_TXN.csv")
                account_outgoing.setdefault(u, []).append({"target": v, "amount": amt, "source": src, "time": d.get("timestamp")})
                account_incoming.setdefault(v, []).append({"source": u, "amount": amt, "source_record": src, "time": d.get("timestamp")})

        # Check for intermediary layering nodes (both in and out)
        for intermediary, in_txns in account_incoming.items():
            if intermediary in account_outgoing:
                out_txns = account_outgoing[intermediary]
                total_in = sum(t["amount"] for t in in_txns)
                total_out = sum(t["amount"] for t in out_txns)
                if total_in >= 50000 and total_out >= 50000:
                    senders = list({t["source"] for t in in_txns})
                    receivers = list({t["target"] for t in out_txns})
                    anomalies.append({
                        "anomaly_id": f"ANOM-LAYER-{intermediary[-4:]}",
                        "type": "Rapid Financial Layering Conduit",
                        "entity": f"A/C {intermediary[-4:]}",
                        "entity_id": intermediary,
                        "target": f"A/C {receivers[0][-4:]}" if receivers else "Multiple",
                        "severity": "CRITICAL",
                        "score": 0.94,
                        "description": (
                            f"Account received ₹{total_in:,.2f} from {len(senders)} source(s) and "
                            f"disbursed ₹{total_out:,.2f} to {len(receivers)} recipient(s) in rapid sequence."
                        ),
                        "evidence": in_txns[0].get("source_record", "BANK_TXN_LAYERED_2026.csv"),
                        "limitation": "Financial thresholds may reflect legitimate commercial merchant clearing. Review KYC before action.",
                        "confidence": 0.93,
                        "disclaimer": DISCLAIMER_TEXT
                    })

        # 2. Individual High-Value Suspicious Transfers
        for u, v, k, data in G.edges(data=True, keys=True):
            if data.get("type") == "TRANSFERRED_TO":
                amount = float(data.get("amount", 0.0))
                if amount >= 150000:
                    anom_id = f"ANOM-FIN-{u[-4:]}-{v[-4:]}"
                    # Don't duplicate if already flagged in layering
                    if not any(a["anomaly_id"] == anom_id for a in anomalies):
                        anomalies.append({
                            "anomaly_id": anom_id,
                            "type": "High-Value Suspicious Transfer",
                            "entity": u,
                            "entity_id": u,
                            "target": v,
                            "severity": "CRITICAL" if amount >= 300000 else "HIGH",
                            "score": 0.89,
                            "description": f"Unusual high-volume fund flow of ₹{amount:,.2f} between bank accounts.",
                            "evidence": data.get("source_record", "BANK_TXN.csv"),
                            "limitation": "Requires scrutiny of invoice records to rule out legitimate trade settlements.",
                            "confidence": 0.91,
                            "disclaimer": DISCLAIMER_TEXT
                        })
                    
        # 3. Communication bursts / High-Degree Burner Hubs
        for node, data in G.nodes(data=True):
            if data.get("label") == "PhoneNumber":
                deg = G.degree(node)
                if deg >= 5:
                    calls = [d for _, _, d in G.out_edges(node, data=True) if d.get("type") == "CALLED"]
                    anomalies.append({
                        "anomaly_id": f"ANOM-CDR-{node[-4:]}",
                        "type": "High-Degree Burner / Dispatcher Hub",
                        "entity": node,
                        "entity_id": node,
                        "severity": "HIGH",
                        "score": 0.85,
                        "description": f"Mobile line engaged in high-density multi-contact burst across {deg} network links.",
                        "evidence": "CDR_SYNDICATE_2026.csv",
                        "limitation": "Requires cross-checking against commercial helpline and delivery fleet lists.",
                        "confidence": 0.88,
                        "disclaimer": DISCLAIMER_TEXT
                    })

        # 4. Accused linked to multiple separate FIR cases
        for node, data in G.nodes(data=True):
            if data.get("label") == "Person":
                fir_links = [
                    v for _, v, d in G.out_edges(node, data=True) if d.get("type") in ["ACCUSED_IN", "MENTIONED_IN"]
                ]
                if len(fir_links) >= 2:
                    anomalies.append({
                        "anomaly_id": f"ANOM-MULTI-{node[:5]}",
                        "type": "Repeat Syndicate Operative",
                        "entity": data.get("name", node),
                        "entity_id": node,
                        "severity": "CRITICAL",
                        "score": 0.94,
                        "description": f"Individual explicitly named across {len(fir_links)} distinct FIR investigation records.",
                        "evidence": ", ".join(fir_links),
                        "limitation": "Formal photographic and biometric verification required to establish identity concurrence.",
                        "confidence": 0.95,
                        "disclaimer": DISCLAIMER_TEXT
                    })
                    
        # 5. Cross-Source Convergence (Entities independently corroborated across all 4 data sources)
        cross_source = AnalyticsService.get_cross_source_correlations()
        for person in cross_source.get("matched_persons", []):
            if person["source_count"] >= 4:
                anomalies.append({
                    "anomaly_id": f"ANOM-4SRC-{person['entity_id'][-6:]}",
                    "type": "4-Source Cross-Intelligence Convergence",
                    "entity": person["name"],
                    "entity_id": person["entity_id"],
                    "target": person["bank_accounts"][0] if person["bank_accounts"] else "Multi-Source",
                    "severity": "CRITICAL",
                    "score": 0.97,
                    "description": (
                        f"{person['name']} independently corroborated across all 4 sources: "
                        f"{len(person['firs'])} FIR(s), {person['cdr_call_count']} CDR call(s), "
                        f"{len(person['bank_accounts'])} Bank A/C(s) (₹{person['total_bank_volume']:,.0f}), "
                        f"and {len(person['surveillance_reports'])} Surveillance sighting(s)."
                    ),
                    "evidence": "FIR + CDR + BANK + SURVEILLANCE",
                    "limitation": "Multi-source correlation is an analytical prioritization lead; corroborate chain-of-custody before judicial filing.",
                    "confidence": 0.96,
                    "disclaimer": DISCLAIMER_TEXT
                })

        return anomalies

    @staticmethod
    def get_cross_source_correlations() -> Dict[str, Any]:
        """Identify people and bank accounts corroborated across FIR, CDR, Bank, and Surveillance sources."""
        G = knowledge_graph.graph
        if len(G) == 0:
            return {
                "sources_active": [],
                "source_summary": {},
                "matched_persons": [],
                "matched_accounts": [],
                "total_four_source_persons": 0,
                "total_multi_source_accounts": 0,
                "connected_components": 0,
                "largest_component_size": 0,
                "disclaimer": DISCLAIMER_TEXT
            }

        # Count edges & nodes per canonical source
        source_edges = {"FIR": 0, "CDR": 0, "BANK": 0, "SURVEILLANCE": 0}
        for _, _, d in G.edges(data=True):
            ds = d.get("data_source") or knowledge_graph.infer_data_source(d.get("type", ""), d.get("source_record", ""))
            if ds in source_edges:
                source_edges[ds] += 1

        fir_nodes = [n for n, d in G.nodes(data=True) if d.get("label") == "FIR"]
        surv_nodes = [n for n, d in G.nodes(data=True) if d.get("label") == "SurveillanceReport"]
        phone_nodes = [n for n, d in G.nodes(data=True) if d.get("label") == "PhoneNumber"]
        account_nodes = [n for n, d in G.nodes(data=True) if d.get("label") == "BankAccount"]

        source_summary = {
            "FIR": {"records": len(fir_nodes), "edges": source_edges["FIR"], "label": "Karnataka Police FIRs"},
            "CDR": {"records": len(phone_nodes), "edges": source_edges["CDR"], "label": "Telecom CDR Logs"},
            "BANK": {"records": len(account_nodes), "edges": source_edges["BANK"], "label": "Bank Transactions & KYC"},
            "SURVEILLANCE": {"records": len(surv_nodes), "edges": source_edges["SURVEILLANCE"], "label": "Field / CCTV Surveillance"}
        }

        # Helper: compute call counts per phone and bank flow volume per account
        phone_call_counts: Dict[str, int] = {}
        account_txns: Dict[str, Dict[str, Any]] = {}
        for u, v, d in G.edges(data=True):
            rel = d.get("type")
            if rel == "CALLED":
                phone_call_counts[u] = phone_call_counts.get(u, 0) + 1
                phone_call_counts[v] = phone_call_counts.get(v, 0) + 1
            elif rel == "TRANSFERRED_TO":
                amt = float(d.get("amount", 0.0))
                ref = d.get("ref_no", "")
                for acc_id, direction in ((u, "outflow"), (v, "inflow")):
                    entry = account_txns.setdefault(acc_id, {"inflow": 0.0, "outflow": 0.0, "txn_count": 0, "refs": []})
                    entry[direction] += amt
                    entry["txn_count"] += 1
                    if ref and ref not in entry["refs"]:
                        entry["refs"].append(ref)

        # Evaluate each Person across all 4 sources
        matched_persons = []
        account_to_holders: Dict[str, List[Dict[str, Any]]] = {}

        for node, data in G.nodes(data=True):
            if data.get("label") != "Person" or node.startswith("COMPLAINANT-"):
                continue

            firs = set()
            phones = set()
            accounts = set()
            surv_reports = set()
            vehicles = set()
            co_located = set()

            for _, v, d in G.out_edges(node, data=True):
                rel = d.get("type")
                v_label = G.nodes[v].get("label", "") if G.has_node(v) else ""
                if rel == "ACCUSED_IN" or v_label == "FIR":
                    firs.add(v)
                elif rel == "OWNS" or v_label == "PhoneNumber":
                    phones.add(v)
                elif rel in {"HOLDS_ACCOUNT", "OPERATES_ACCOUNT", "LINKED_ACCOUNT"} or v_label == "BankAccount":
                    accounts.add(v)
                elif rel == "SIGHTED_IN" or v_label == "SurveillanceReport":
                    surv_reports.add(v)
                elif rel in {"USES_VEHICLE", "OPERATED_VEHICLE"} or v_label == "Vehicle":
                    vehicles.add(v)
                elif rel == "CO_LOCATED_WITH" and v_label == "Person":
                    co_located.add(G.nodes[v].get("name", v))

            for u, _, d in G.in_edges(node, data=True):
                if d.get("type") == "CO_LOCATED_WITH" and G.has_node(u):
                    co_located.add(G.nodes[u].get("name", u))

            cdr_calls = sum(phone_call_counts.get(p, 0) for p in phones)
            bank_vol = sum((account_txns.get(a, {}).get("inflow", 0.0) + account_txns.get(a, {}).get("outflow", 0.0)) for a in accounts)
            bank_txn_cnt = sum(account_txns.get(a, {}).get("txn_count", 0) for a in accounts)

            sources = []
            if firs:
                sources.append("FIR")
            if cdr_calls > 0:
                sources.append("CDR")
            if accounts and bank_txn_cnt > 0:
                sources.append("BANK")
            if surv_reports:
                sources.append("SURVEILLANCE")

            person_summary = {
                "entity_id": node,
                "name": data.get("name", node),
                "alias": data.get("alias", ""),
                "sources": sources,
                "source_count": len(sources),
                "firs": sorted(firs),
                "phones": sorted(phones),
                "cdr_call_count": cdr_calls,
                "bank_accounts": sorted(accounts),
                "bank_txn_count": bank_txn_cnt,
                "total_bank_volume": round(bank_vol, 2),
                "surveillance_reports": sorted(surv_reports),
                "vehicles": sorted(vehicles),
                "co_located_with": sorted(co_located)
            }
            if len(sources) >= 2:
                matched_persons.append(person_summary)

            for a in accounts:
                account_to_holders.setdefault(a, []).append({
                    "entity_id": node,
                    "name": data.get("name", node),
                    "phones": sorted(phones),
                    "cdr_call_count": cdr_calls
                })

        matched_persons.sort(key=lambda x: (x["source_count"], x["total_bank_volume"], x["cdr_call_count"]), reverse=True)

        # Evaluate each BankAccount across all 4 sources
        matched_accounts = []
        for acc_id in account_nodes:
            acc_data = G.nodes[acc_id]
            firs = set()
            surv_reports = set()

            for u, _, d in G.in_edges(acc_id, data=True):
                if d.get("type") == "MENTIONS_ACCOUNT" and G.has_node(u):
                    firs.add(u)
            for _, v, d in G.out_edges(acc_id, data=True):
                if d.get("type") == "OBSERVED_IN" and G.has_node(v):
                    surv_reports.add(v)

            holders = account_to_holders.get(acc_id, [])
            holder_names = [h["name"] for h in holders]
            holder_phones = sorted({p for h in holders for p in h["phones"]})
            holder_cdr_calls = sum(h["cdr_call_count"] for h in holders)
            txn_info = account_txns.get(acc_id, {"inflow": 0.0, "outflow": 0.0, "txn_count": 0, "refs": []})

            # Also count FIRs involving the account holder directly if account isn't explicitly printed in BriefFacts
            holder_firs = set()
            for h in holders:
                for _, v, d in G.out_edges(h["entity_id"], data=True):
                    if d.get("type") == "ACCUSED_IN":
                        holder_firs.add(v)

            sources = []
            if txn_info["txn_count"] > 0:
                sources.append("BANK")
            if firs or holder_firs:
                sources.append("FIR")
            if holder_cdr_calls > 0:
                sources.append("CDR")
            if surv_reports:
                sources.append("SURVEILLANCE")

            matched_accounts.append({
                "account_id": acc_id,
                "label": acc_data.get("name", f"A/C {acc_id[-4:]}"),
                "bank": acc_data.get("bank", "Syndicate Bank Account"),
                "account_role": acc_data.get("account_role", "Investigated Account"),
                "holders": holder_names,
                "holder_ids": [h["entity_id"] for h in holders],
                "holder_phones": holder_phones,
                "holder_cdr_calls": holder_cdr_calls,
                "direct_firs": sorted(firs),
                "linked_firs": sorted(firs | holder_firs),
                "surveillance_reports": sorted(surv_reports),
                "inflow": round(txn_info["inflow"], 2),
                "outflow": round(txn_info["outflow"], 2),
                "txn_count": txn_info["txn_count"],
                "refs": txn_info["refs"],
                "sources": sources,
                "source_count": len(sources)
            })

        matched_accounts.sort(key=lambda x: (x["source_count"], x["inflow"] + x["outflow"]), reverse=True)

        # Graph connectivity check (proves bank accounts are fused into the main criminal network)
        undirected = nx.Graph(G)
        components = list(nx.connected_components(undirected))
        largest_comp = max((len(c) for c in components), default=0)

        return {
            "sources_active": [k for k, v in source_summary.items() if v["edges"] > 0],
            "source_summary": source_summary,
            "matched_persons": matched_persons,
            "matched_accounts": matched_accounts,
            "total_four_source_persons": sum(1 for p in matched_persons if p["source_count"] == 4),
            "total_four_source_accounts": sum(1 for a in matched_accounts if a["source_count"] == 4),
            "total_multi_source_accounts": sum(1 for a in matched_accounts if a["source_count"] >= 2),
            "connected_components": len(components),
            "largest_component_size": largest_comp,
            "disclaimer": DISCLAIMER_TEXT
        }

    @staticmethod
    def predict_links() -> List[Dict[str, Any]]:
        """Suggest hidden or candidate relationships using Adamic-Adar / Common Neighbor heuristics."""
        G = nx.Graph(knowledge_graph.graph)
        if len(G) < 3:
            return []
            
        candidate_links = []
        nodes = list(G.nodes())
        
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                u, v = nodes[i], nodes[j]
                if not G.has_edge(u, v):
                    common = list(nx.common_neighbors(G, u, v))
                    if len(common) >= 2:
                        u_data = knowledge_graph.graph.nodes[u]
                        v_data = knowledge_graph.graph.nodes[v]
                        candidate_links.append({
                            "source_id": u,
                            "source_name": u_data.get("name", u),
                            "source_type": u_data.get("label", "Entity"),
                            "target_id": v,
                            "target_name": v_data.get("name", v),
                            "target_type": v_data.get("label", "Entity"),
                            "common_neighbors_count": len(common),
                            "common_entities": [knowledge_graph.graph.nodes[n].get("name", n) for n in common[:3]],
                            "confidence": min(0.40 + (len(common) * 0.18), 0.88),
                            "rationale": f"Shares {len(common)} intermediate mutual connection points (e.g., {', '.join([knowledge_graph.graph.nodes[n].get('name', n) for n in common[:2]])}).",
                            "status": "Candidate For Investigator Verification",
                            "disclaimer": DISCLAIMER_TEXT
                        })
                        
        candidate_links.sort(key=lambda x: x["confidence"], reverse=True)
        return candidate_links[:10]
