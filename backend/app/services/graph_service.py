import json
import networkx as nx
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models import GraphNode, GraphEdge

class GraphService:
    def __init__(self):
        # MultiDiGraph supporting rich nodes, directed edges, and provenance metadata
        self.graph = nx.MultiDiGraph()
        
    def clear(self):
        self.graph.clear()

    @staticmethod
    def infer_data_source(rel_type: str = "", source_record: str = "") -> Optional[str]:
        """Classify a graph relationship or evidence record into one of the four intelligence pillars."""
        src = (source_record or "").upper()
        rel = (rel_type or "").upper()
        if "SURV" in src or rel in {"SIGHTED_IN", "SIGHTED_AT", "CO_LOCATED_WITH", "INTERCEPTED_IN", "OBSERVED_IN", "RECORDED_AT", "OPERATED_VEHICLE"}:
            return "SURVEILLANCE"
        if "CDR" in src or rel in {"CALLED", "PINGED_ZONE"}:
            return "CDR"
        if "BANK" in src or "KYC" in src or "TXN" in src or rel in {"TRANSFERRED_TO", "HOLDS_ACCOUNT"}:
            return "BANK"
        if "FIR" in src or rel in {"ACCUSED_IN", "FILED_FIR", "OCCURRED_IN", "MENTIONS_ACCOUNT", "MENTIONS_VEHICLE", "OPERATES_ACCOUNT", "USES_VEHICLE", "OWNS"}:
            return "FIR"
        if "SUPERVISOR" in src or rel == "RESOLVED_IDENTITY_MERGE":
            return "RESOLUTION"
        return None

    def _merge_list_field(self, existing_val, incoming_val) -> List[str]:
        merged = []
        for item in (existing_val if isinstance(existing_val, list) else ([existing_val] if existing_val else [])):
            if item and item not in merged:
                merged.append(item)
        for item in (incoming_val if isinstance(incoming_val, list) else ([incoming_val] if incoming_val else [])):
            if item and item not in merged:
                merged.append(item)
        return merged

    def add_entity(
        self,
        entity_id: str,
        label: str,
        name: str,
        metadata: Dict[str, Any] = None,
        db: Optional[Session] = None
    ):
        """Add or enrich node in graph with type and merged provenance metadata, persisted to DB."""
        incoming_meta = dict(metadata or {})
        existing_data = dict(self.graph.nodes[entity_id]) if self.graph.has_node(entity_id) else {}

        # Preserve specific entity label if already classified more specifically than generic "Entity"
        resolved_label = label
        if existing_data.get("label") and existing_data.get("label") != "Entity" and label == "Entity":
            resolved_label = existing_data["label"]

        # Prefer human-readable name over raw ID if an existing node already has a richer name
        resolved_name = name
        if existing_data.get("name") and name == entity_id and existing_data["name"] != entity_id:
            resolved_name = existing_data["name"]

        # Accumulate data_sources and source_records across all ingested datasets
        existing_sources = existing_data.get("data_sources", [])
        incoming_sources = []
        if "data_source" in incoming_meta and incoming_meta["data_source"]:
            incoming_sources.append(incoming_meta.pop("data_source"))
        if "data_sources" in incoming_meta and incoming_meta["data_sources"]:
            ds_val = incoming_meta.pop("data_sources")
            incoming_sources.extend(ds_val if isinstance(ds_val, list) else [ds_val])
        merged_sources = self._merge_list_field(existing_sources, incoming_sources)

        existing_records = existing_data.get("source_records", [])
        incoming_records = []
        if incoming_meta.get("source"):
            incoming_records.append(incoming_meta["source"])
        if incoming_meta.get("source_record"):
            incoming_records.append(incoming_meta["source_record"])
        if incoming_meta.get("source_records"):
            sr_val = incoming_meta.pop("source_records")
            incoming_records.extend(sr_val if isinstance(sr_val, list) else [sr_val])
        merged_records = self._merge_list_field(existing_records, incoming_records)

        # Merge metadata without wiping previously known non-empty attributes
        merged_meta = {k: v for k, v in existing_data.items() if k not in {"id", "label", "name"}}
        for k, v in incoming_meta.items():
            if v not in (None, "", []):
                merged_meta[k] = v
            elif k not in merged_meta:
                merged_meta[k] = v
        if merged_sources:
            merged_meta["data_sources"] = merged_sources
        if merged_records:
            merged_meta["source_records"] = merged_records

        attrs = {
            "id": entity_id,
            "label": resolved_label,
            "name": resolved_name,
            **merged_meta
        }
        self.graph.add_node(entity_id, **attrs)

        # Persistent storage in relational database
        if db is not None:
            try:
                node = db.query(GraphNode).filter(GraphNode.id == entity_id).first()
                clean_meta = {k: v for k, v in merged_meta.items() if not k.startswith("_")}
                if not node:
                    node = GraphNode(
                        id=entity_id,
                        label=resolved_label,
                        name=resolved_name,
                        metadata_json=json.dumps(clean_meta)
                    )
                    db.add(node)
                else:
                    node.label = resolved_label
                    node.name = resolved_name
                    node.metadata_json = json.dumps(clean_meta)
                db.commit()
            except Exception:
                db.rollback()

    def add_relationship(
        self,
        source_id: str,
        target_id: str,
        rel_type: str,
        source_record: str = "SYNTHETIC",
        confidence: float = 1.0,
        metadata: Dict[str, Any] = None,
        db: Optional[Session] = None
    ):
        """Add edge between entities with provenance and confidence.
        Deduplicates evidence relationships to prevent duplicates.
        """
        meta = dict(metadata or {})
        inferred_source = meta.get("data_source") or self.infer_data_source(rel_type, source_record)
        if inferred_source:
            meta["data_source"] = inferred_source

        # Ensure endpoints exist in graph and accumulate cross-source provenance tags
        if not self.graph.has_node(source_id):
            self.add_entity(source_id, "Entity", source_id, metadata={"data_source": inferred_source, "source_record": source_record}, db=db)
        elif inferred_source:
            src_node = self.graph.nodes[source_id]
            self.add_entity(source_id, src_node.get("label", "Entity"), src_node.get("name", source_id), metadata={"data_source": inferred_source, "source_record": source_record}, db=db)

        if not self.graph.has_node(target_id):
            self.add_entity(target_id, "Entity", target_id, metadata={"data_source": inferred_source, "source_record": source_record}, db=db)
        elif inferred_source:
            tgt_node = self.graph.nodes[target_id]
            self.add_entity(target_id, tgt_node.get("label", "Entity"), tgt_node.get("name", target_id), metadata={"data_source": inferred_source, "source_record": source_record}, db=db)

        # Deterministic edge key to avoid clobbering distinct calls/transfers
        # while preventing duplicate ingestion of identical evidence rows
        ref = meta.get("ref_no") or meta.get("timestamp") or meta.get("designation") or meta.get("report_id") or ""
        edge_key = f"{rel_type}_{ref}".strip("_")
        edge_id = f"{source_id}->{rel_type}->{target_id}:{ref}:{source_record}"

        # Prevent duplicate identical relationship in graph
        if self.graph.has_edge(source_id, target_id, key=edge_key):
            existing_data = self.graph.get_edge_data(source_id, target_id, key=edge_key)
            if existing_data and existing_data.get("source_record") == source_record:
                # Identical edge already exists from same source, skip duplicate
                return

        attrs = {
            "type": rel_type,
            "source_record": source_record,
            "confidence": confidence,
            "evidence_sha256": meta.get("evidence_sha256") or meta.get("sha256"),
            **meta
        }
        self.graph.add_edge(source_id, target_id, key=edge_key, **attrs)

        # Persistent storage in database
        if db is not None:
            try:
                clean_meta = {k: v for k, v in meta.items() if not k.startswith("_")}
                edge_rec = db.query(GraphEdge).filter(GraphEdge.id == edge_id).first()
                if not edge_rec:
                    edge_rec = GraphEdge(
                        id=edge_id,
                        source_id=source_id,
                        target_id=target_id,
                        rel_type=rel_type,
                        source_record=source_record,
                        confidence=confidence,
                        evidence_sha256=meta.get("evidence_sha256") or meta.get("sha256"),
                        metadata_json=json.dumps(clean_meta)
                    )
                    db.add(edge_rec)
                    db.commit()
            except Exception:
                db.rollback()

    def persist_all_to_db(self, db: Session):
        """Save the entire in-memory graph to the database."""
        try:
            for node_id, data in self.graph.nodes(data=True):
                existing = db.query(GraphNode).filter(GraphNode.id == node_id).first()
                clean_meta = {k: v for k, v in data.items() if k not in ["id", "label", "name"]}
                if not existing:
                    node = GraphNode(
                        id=node_id,
                        label=data.get("label", "Entity"),
                        name=data.get("name", node_id),
                        metadata_json=json.dumps(clean_meta)
                    )
                    db.add(node)
                else:
                    existing.label = data.get("label", "Entity")
                    existing.name = data.get("name", node_id)
                    existing.metadata_json = json.dumps(clean_meta)
            db.commit()

            for u, v, k, d in self.graph.edges(data=True, keys=True):
                ref = d.get("ref_no") or d.get("timestamp") or d.get("designation") or d.get("report_id") or ""
                edge_id = f"{u}->{d.get('type', k)}->{v}:{ref}:{d.get('source_record', '')}"
                existing_e = db.query(GraphEdge).filter(GraphEdge.id == edge_id).first()
                if not existing_e:
                    clean_meta = {k2: v2 for k2, v2 in d.items() if k2 not in ["type", "source_record", "confidence", "evidence_sha256"]}
                    e_rec = GraphEdge(
                        id=edge_id,
                        source_id=u,
                        target_id=v,
                        rel_type=d.get("type", k),
                        source_record=d.get("source_record", "SYSTEM"),
                        confidence=d.get("confidence", 1.0),
                        evidence_sha256=d.get("evidence_sha256"),
                        metadata_json=json.dumps(clean_meta)
                    )
                    db.add(e_rec)
            db.commit()
        except Exception:
            db.rollback()

    def load_from_db(self, db: Session) -> Dict[str, int]:
        """Load persistent graph nodes and edges from SQLite into NetworkX."""
        db_nodes = db.query(GraphNode).all()
        db_edges = db.query(GraphEdge).all()

        nodes_loaded = 0
        edges_loaded = 0

        for n in db_nodes:
            meta = {}
            if n.metadata_json:
                try:
                    meta = json.loads(n.metadata_json)
                except Exception:
                    meta = {}
            self.graph.add_node(n.id, id=n.id, label=n.label, name=n.name, **meta)
            nodes_loaded += 1

        for e in db_edges:
            meta = {}
            if e.metadata_json:
                try:
                    meta = json.loads(e.metadata_json)
                except Exception:
                    meta = {}
            ref = meta.get("ref_no") or meta.get("timestamp") or meta.get("designation") or meta.get("report_id") or ""
            edge_key = f"{e.rel_type}_{ref}".strip("_")
            attrs = {
                "type": e.rel_type,
                "source_record": e.source_record,
                "confidence": e.confidence,
                "evidence_sha256": e.evidence_sha256,
                **meta
            }
            self.graph.add_edge(e.source_id, e.target_id, key=edge_key, **attrs)
            edges_loaded += 1

        return {"nodes_loaded": nodes_loaded, "edges_loaded": edges_loaded}

    def find_shortest_path(self, source_id: str, target_id: str) -> Dict[str, Any]:
        """Evidence-supported shortest path investigation between two network entities.
        Provides multi-hop evidence provenance, confidence chain, and narrative explanation.
        """
        source_clean = source_id.strip()
        target_clean = target_id.strip()

        # Check if endpoints exist in the graph
        if not self.graph.has_node(source_clean) or not self.graph.has_node(target_clean):
            return {
                "found": False,
                "source_id": source_clean,
                "target_id": target_clean,
                "total_hops": 0,
                "path_nodes": [],
                "path_edges": [],
                "narrative_explanation": f"One or both entities ('{source_clean}', '{target_clean}') do not exist in the intelligence knowledge graph.",
                "disclaimer": "DECISION-SUPPORT NOTICE: Algorithmic pathfinding reflects evidentiary graph topology. It does not prove direct criminal collaboration without corroborating case facts."
            }

        undirected_g = self.graph.to_undirected()
        if not nx.has_path(undirected_g, source_clean, target_clean):
            return {
                "found": False,
                "source_id": source_clean,
                "target_id": target_clean,
                "total_hops": 0,
                "path_nodes": [],
                "path_edges": [],
                "narrative_explanation": f"No connected evidentiary pathway exists between '{source_clean}' and '{target_clean}' in the recorded case files.",
                "disclaimer": "DECISION-SUPPORT NOTICE: Algorithmic pathfinding reflects evidentiary graph topology. It does not prove direct criminal collaboration without corroborating case facts."
            }

        node_path = nx.shortest_path(undirected_g, source_clean, target_clean)
        total_hops = len(node_path) - 1

        path_nodes = []
        for n in node_path:
            nd = self.graph.nodes[n]
            path_nodes.append({
                "id": n,
                "label": nd.get("label", "Entity"),
                "name": nd.get("name", n),
                "metadata": {k: v for k, v in nd.items() if k not in ["id", "label", "name"]}
            })

        path_edges = []
        narrative_steps = []

        for i in range(total_hops):
            u = node_path[i]
            v = node_path[i + 1]

            # Collect edges between u and v in either direction
            edge_data = None
            direction = "forward"
            if self.graph.has_edge(u, v):
                # Take highest confidence edge
                edges_uv = self.graph.get_edge_data(u, v)
                edge_data = max(edges_uv.values(), key=lambda d: d.get("confidence", 0.0))
                direction = "➔"
            elif self.graph.has_edge(v, u):
                edges_vu = self.graph.get_edge_data(v, u)
                edge_data = max(edges_vu.values(), key=lambda d: d.get("confidence", 0.0))
                direction = "⬅"

            rel_type = edge_data.get("type", "CONNECTED_TO") if edge_data else "LINKED"
            conf = edge_data.get("confidence", 1.0) if edge_data else 1.0
            src_rec = edge_data.get("source_record", "CASE_FILE") if edge_data else "UNKNOWN"
            sha256 = edge_data.get("evidence_sha256") or "N/A"

            u_name = self.graph.nodes[u].get("name", u)
            v_name = self.graph.nodes[v].get("name", v)

            details_list = []
            if edge_data:
                if "amount" in edge_data:
                    details_list.append(f"Amount: ₹{edge_data['amount']:,.2f}")
                if "duration_sec" in edge_data:
                    details_list.append(f"Duration: {edge_data['duration_sec']}s")
                if "timestamp" in edge_data:
                    details_list.append(f"Time: {edge_data['timestamp']}")

            step_desc = f"Hop {i + 1}: [{u_name}] {direction} ({rel_type}) {direction} [{v_name}] via {src_rec} (Confidence: {int(conf * 100)}%)"
            if details_list:
                step_desc += f" [{', '.join(details_list)}]"
            narrative_steps.append(step_desc)

            path_edges.append({
                "source": u,
                "target": v,
                "rel_type": rel_type,
                "direction": direction,
                "confidence": conf,
                "source_record": src_rec,
                "evidence_sha256": sha256,
                "metadata": edge_data or {}
            })

        narrative = f"Identified a verified {total_hops}-hop evidentiary connection chain from '{self.graph.nodes[source_clean].get('name', source_clean)}' to '{self.graph.nodes[target_clean].get('name', target_clean)}':\n\n" + "\n".join(narrative_steps)

        return {
            "found": True,
            "source_id": source_clean,
            "target_id": target_clean,
            "total_hops": total_hops,
            "path_nodes": path_nodes,
            "path_edges": path_edges,
            "narrative_explanation": narrative,
            "disclaimer": "DECISION-SUPPORT NOTICE: Algorithmic pathfinding reflects evidentiary graph topology. It does not prove direct criminal collaboration without corroborating case facts. Section 65B Indian Evidence Act certification required."
        }

    def get_subgraph(
        self,
        center_node: Optional[str] = None,
        depth: int = 2,
        entity_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """Extract nodes and edges formatted for Cytoscape.js visualization."""
        if center_node and self.graph.has_node(center_node):
            # Compute ego graph up to depth
            nodes_in_subgraph = nx.single_source_shortest_path_length(
                self.graph.to_undirected(), center_node, cutoff=depth
            ).keys()
            sub = self.graph.subgraph(nodes_in_subgraph)
        else:
            sub = self.graph

        cytoscape_elements = []
        
        for n, data in sub.nodes(data=True):
            if entity_filter and data.get("label") != entity_filter:
                continue
            cytoscape_elements.append({
                "data": {
                    "id": n,
                    "label": data.get("name", n),
                    "type": data.get("label", "Entity"),
                    **data
                }
            })

        for idx, (u, v, k, data) in enumerate(sub.edges(data=True, keys=True), start=1):
            cytoscape_elements.append({
                "data": {
                    "id": f"edge_{idx}_{u}_{v}_{k}",
                    "source": u,
                    "target": v,
                    "label": data.get("type", k),
                    "confidence": data.get("confidence", 1.0),
                    "source_record": data.get("source_record", "SYSTEM"),
                    "evidence_sha256": data.get("evidence_sha256", ""),
                    **data
                }
            })

        return {
            "elements": cytoscape_elements,
            "total_nodes": len(sub.nodes),
            "total_edges": len(sub.edges)
        }

# Global singleton graph instance
knowledge_graph = GraphService()
