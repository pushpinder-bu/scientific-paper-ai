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
        # An external_evidence record's provenance is an outside paper, not
        # a figure/panel inside the BUILD paper itself -- callers (the
        # Streamlit "Supporting evidence" expander, provenance_label below)
        # need the citation and its DOI to show *which* external paper is
        # being cited, not just which claim in the BUILD paper it attaches to.
        "external_citation":record.get("citation_label") if record.get("record_type")=="external_evidence" else None,
        "external_doi":record.get("doi") if record.get("record_type")=="external_evidence" else None,
        "temporal_relationship":record.get("temporal_relationship") if record.get("record_type")=="external_evidence" else None,
        "relationship_class":record.get("relationship_class") if record.get("record_type")=="external_evidence" else None,
    }

def provenance_label(item):
    parts=[item.get("paper_display_name") or item.get("paper")]
    if item.get("claim_id"): parts.append(f"Claim {item['claim_id']}")
    if item.get("experiment_id"): parts.append(f"Experiment {item['experiment_id']}")
    if item.get("resource_id"): parts.append(f"Resource {item['resource_id']}")
    if item.get("external_citation"):
        parts.append(f"External: {item['external_citation']}")
        tag=", ".join(x for x in (item.get("temporal_relationship"),item.get("relationship_class")) if x)
        if tag: parts.append(f"[{tag}]")
    source=item.get("figure_or_source") or []
    if source: parts.append(", ".join(source if isinstance(source,list) else [source]))
    return " · ".join(x for x in parts if x)
