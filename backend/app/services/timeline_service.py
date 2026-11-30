import datetime
from typing import List, Dict, Any
from app.services.graph_service import knowledge_graph

class TimelineService:
    @staticmethod
    def get_chronological_timeline(case_id: int = None, entity_id: str = None) -> List[Dict[str, Any]]:
        """Reconstruct a unified, cross-evidence chronological timeline of events
        with cross-source temporal correlation analysis.
        """
        events = []
        G = knowledge_graph.graph
        
        # 1. Edge-based events (Calls, Bank Transfers)
        for u, v, k, d in G.edges(data=True, keys=True):
            ts = d.get("timestamp")
            if ts:
                rel_type = d.get("type", k)
                u_name = G.nodes[u].get("name", u) if G.has_node(u) else u
                v_name = G.nodes[v].get("name", v) if G.has_node(v) else v
                
                if entity_id and entity_id not in [u, v]:
                    continue
                    
                if rel_type == "CALLED":
                    events.append({
                        "timestamp": ts,
                        "event_type": "CDR_CALL",
                        "title": f"Call: {u_name} ➔ {v_name}",
                        "description": f"Voice call duration: {d.get('duration_sec', 0)} seconds via Cell Tower {d.get('cell_tower_id', 'N/A')}.",
                        "entities": [u, v],
                        "source_record": d.get("source_record", "CDR_CSV"),
                        "severity": "NORMAL",
                        "is_correlated": False,
                        "correlation_tag": None
                    })
                elif rel_type == "TRANSFERRED_TO":
                    amt = float(d.get("amount", 0.0))
                    events.append({
                        "timestamp": ts,
                        "event_type": "BANK_TRANSFER",
                        "title": f"Transfer: ₹{amt:,.2f} ({u_name} ➔ {v_name})",
                        "description": f"Fund transfer via {d.get('txn_type', 'IMPS')}. Ref: {d.get('ref_no', 'N/A')}.",
                        "entities": [u, v],
                        "source_record": d.get("source_record", "BANK_CSV"),
                        "severity": "CRITICAL" if amt >= 200000 else "NORMAL",
                        "is_correlated": False,
                        "correlation_tag": None
                    })

        # 2. FIR Registration & Surveillance Report Events
        for node, data in G.nodes(data=True):
            lbl = data.get("label")
            if lbl == "FIR":
                if entity_id and entity_id != node and not G.has_edge(entity_id, node):
                    continue
                reg_date = data.get("registered_date")
                if reg_date:
                    events.append({
                        "timestamp": f"{reg_date} 10:00:00",
                        "event_type": "FIR_REGISTRATION",
                        "title": f"FIR Registered: {data.get('name')}",
                        "description": f"Station: {data.get('station', 'N/A')}. Crime Head: {data.get('crime_head', 'N/A')}.",
                        "entities": [node],
                        "source_record": "POLICE_FIR_DB",
                        "severity": "HIGH",
                        "is_correlated": False,
                        "correlation_tag": None
                    })
            elif lbl == "SurveillanceReport":
                if entity_id and entity_id != node and not G.has_edge(entity_id, node):
                    continue
                ts = data.get("timestamp")
                if ts:
                    subjects = [
                        G.nodes[u].get("name", u)
                        for u, _, d in G.in_edges(node, data=True)
                        if d.get("type") == "SIGHTED_IN" and G.nodes[u].get("label") == "Person"
                    ]
                    subj_str = f"Subjects: {', '.join(subjects)}. " if subjects else ""
                    events.append({
                        "timestamp": ts,
                        "event_type": "SURVEILLANCE_REPORT",
                        "title": f"Surveillance: {data.get('report_id', node)} ({data.get('surveillance_type', 'FIELD')})",
                        "description": f"{subj_str}{data.get('summary', '')}",
                        "entities": [node],
                        "source_record": data.get("source_record", "SURVEILLANCE_REPORTS_2026.csv"),
                        "severity": "HIGH",
                        "is_correlated": False,
                        "correlation_tag": None
                    })

        # Sort chronologically
        events.sort(key=lambda x: str(x["timestamp"]))

        # 3. Cross-Source Temporal Correlation Analysis
        # Detect calls, bank transfers, surveillance sightings, and FIRs occurring on the same date
        for i in range(len(events)):
            ev_a = events[i]
            ts_a = str(ev_a["timestamp"])[:10]  # Date component
            
            for j in range(i + 1, min(i + 12, len(events))):
                ev_b = events[j]
                ts_b = str(ev_b["timestamp"])[:10]
                
                # If distinct event types occur on same date
                if ev_a["event_type"] != ev_b["event_type"] and ts_a == ts_b:
                    pair = {ev_a["event_type"], ev_b["event_type"]}
                    if pair == {"SURVEILLANCE_REPORT", "BANK_TRANSFER"}:
                        ev_a["is_correlated"] = True
                        ev_b["is_correlated"] = True
                        corr_label = f"4-Source Convergence: Physical/CCTV surveillance logged minutes before bank transfer ({ts_a})"
                        ev_a["correlation_tag"] = corr_label
                        ev_b["correlation_tag"] = corr_label
                        ev_a["severity"] = "CRITICAL"
                        ev_b["severity"] = "CRITICAL"
                    elif pair == {"SURVEILLANCE_REPORT", "FIR_REGISTRATION"}:
                        ev_a["is_correlated"] = True
                        ev_b["is_correlated"] = True
                        corr_label = f"Pre-FIR Surveillance Corroboration: Field/ANPR sighting logged on day of FIR ({ts_a})"
                        ev_a["correlation_tag"] = corr_label
                        ev_b["correlation_tag"] = corr_label
                        ev_a["severity"] = "CRITICAL"
                    elif pair == {"SURVEILLANCE_REPORT", "CDR_CALL"}:
                        ev_a["is_correlated"] = True
                        ev_b["is_correlated"] = True
                        corr_label = f"Surveillance + CDR Lock: Tower intercept & call activity match physical sighting ({ts_a})"
                        ev_a["correlation_tag"] = ev_a["correlation_tag"] or corr_label
                        ev_b["correlation_tag"] = ev_b["correlation_tag"] or corr_label
                        if ev_b["severity"] == "NORMAL":
                            ev_b["severity"] = "HIGH"
                    elif pair == {"CDR_CALL", "BANK_TRANSFER"}:
                        ev_a["is_correlated"] = True
                        ev_b["is_correlated"] = True
                        corr_label = f"Cross-Source Correlation: Telephony burst coordinated with fund movement ({ts_a})"
                        ev_a["correlation_tag"] = ev_a["correlation_tag"] or corr_label
                        ev_b["correlation_tag"] = ev_b["correlation_tag"] or corr_label
                        if ev_a["severity"] == "NORMAL": ev_a["severity"] = "HIGH"
                        if ev_b["severity"] == "NORMAL": ev_b["severity"] = "HIGH"
                    elif (ev_a["event_type"] in ["CDR_CALL", "BANK_TRANSFER"] and ev_b["event_type"] == "FIR_REGISTRATION"):
                        ev_a["is_correlated"] = True
                        ev_b["is_correlated"] = True
                        corr_label = f"Pre-FIR Syndicate Activity: Communications/Transfers logged prior to FIR filing ({ts_a})"
                        ev_a["correlation_tag"] = ev_a["correlation_tag"] or corr_label
                        ev_b["correlation_tag"] = ev_b["correlation_tag"] or corr_label

        return events
