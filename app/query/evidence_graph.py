"""Canonical claim/experiment navigation and provenance formatting."""
from __future__ import annotations

def graph_from_backend(backend):
    readiness=backend.get("query_readiness",{})
    graph=readiness.get("claim_experiment_graph",{})
    return {"claim_to_experiments":graph.get("claim_to_experiments",{}),"experiment_to_claims":graph.get("experiment_to_claims",{})}

def provenance(record):
    return {
        "paper":record.get("paper_id"),
        "canonical_id":record.get("canonical_id"),
        "paper_display_name":record.get("paper_display_name") or record.get("paper_id"),
        "claim_id":record.get("claim_id"),
        "experiment_id":record.get("experiment_id"),
        "resource_id":record.get("record_id") if record.get("record_type")=="resource" else None,
        "figure_or_source":record.get("figure_or_source") or [],
        "record_type":record.get("record_type"),
    }

def provenance_label(item):
    parts=[item.get("paper_display_name") or item.get("paper")]
    if item.get("claim_id"): parts.append(f"Claim {item['claim_id']}")
    if item.get("experiment_id"): parts.append(f"Experiment {item['experiment_id']}")
    if item.get("resource_id"): parts.append(f"Resource {item['resource_id']}")
    source=item.get("figure_or_source") or []
    if source: parts.append(", ".join(source if isinstance(source,list) else [source]))
    return " · ".join(x for x in parts if x)
