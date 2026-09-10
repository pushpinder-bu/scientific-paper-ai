"""Compatibility helpers for queryable labels in evidence records."""

from __future__ import annotations
import re


def normalized_labels(value):
    """Return safe, flattened labels from current or legacy labeled values."""
    if value is None:
        return []
    if isinstance(value, str):
        candidates = value.split(";") if ";" in value else [value]
    elif isinstance(value, (list, tuple, set)):
        candidates = []
        for item in value:
            candidates.extend(normalized_labels(item))
        return list(dict.fromkeys(candidates))
    elif isinstance(value, dict):
        if value.get("normalized_labels"):
            return normalized_labels(value["normalized_labels"])
        if value.get("normalized_label"):
            return normalized_labels(value["normalized_label"])
        return normalized_labels(value.get("raw_label") or value.get("name"))
    else:
        candidates = [str(value)]
    return list(dict.fromkeys(x.strip() for x in candidates if x and x.strip()))


def primary_label(value, default=""):
    labels = normalized_labels(value)
    return "; ".join(labels) if labels else default


def canonical_claim_id(value):
    """Normalize legacy claim1/C1 identifiers to the canonical C001 form."""
    text = str(value or "").strip()
    match = re.fullmatch(r"(?:claim|c)\s*0*(\d+)", text, re.I)
    return f"C{int(match.group(1)):03d}" if match else text


def resolve_associated_claim_ids(experiment, claims):
    """Resolve legacy declared links against the current canonical claims.

    Declared links are retained when semantically compatible. A strongly better
    current-paper claim repairs numbering drift without maintaining a second
    manually curated relationship table.
    """
    def tokens(value):
        return {x for x in re.findall(r"[a-z0-9]+", str(value or "").lower()) if len(x)>3}
    exp_tokens=tokens(experiment)
    scored={canonical_claim_id(c.get("claim_id")):len(exp_tokens & tokens(c.get("claim")))/max(1,len(tokens(c.get("claim")))) for c in claims}
    if not scored: return []
    best=max(scored,key=scored.get); best_score=scored[best]
    raw_declared=[str(x).strip() for x in experiment.get("associated_claim_ids",[]) if x]
    # Already-canonical links are authoritative. Semantic reconciliation is
    # reserved for legacy claim1/C1-style identifiers whose numbering may have
    # drifted when the canonical claims were later assembled.
    authoritative=[x for x in raw_declared if re.fullmatch(r"C\d{3,}",x,re.I) and canonical_claim_id(x) in scored]
    legacy=[canonical_claim_id(x) for x in raw_declared if not re.fullmatch(r"C\d{3,}",x,re.I) and canonical_claim_id(x) in scored]
    retained=list(dict.fromkeys(canonical_claim_id(x) for x in authoritative))
    retained.extend(x for x in legacy if best_score-scored[x] <= .15 and x not in retained)
    if not authoritative and best_score>=.20 and best not in retained: retained.append(best)
    return list(dict.fromkeys(retained))


def canonical_relationship_graph(experiments, claims):
    """Build both graph directions once from experiment-side associations.

    Strong paper-derived linkage is used only to attach otherwise-unlinked
    claims; every such addition is recorded rather than silently substituted.
    """
    claim_ids=[canonical_claim_id(x.get("claim_id")) for x in claims if x.get("claim_id")]
    experiment_to_claims={x.get("experiment_id"):resolve_associated_claim_ids(x,claims) for x in experiments}
    provenance=[]
    linked={c for values in experiment_to_claims.values() for c in values}
    def tokens(value): return {x for x in re.findall(r"[a-z0-9]+",str(value or "").lower()) if len(x)>3}
    for claim in claims:
        cid=canonical_claim_id(claim.get("claim_id"))
        if cid in linked: continue
        claim_tokens=tokens(claim.get("claim"))
        scored=[]
        for experiment in experiments:
            focused=" ".join([experiment.get("name", ""),experiment.get("scientific_purpose", ""),str(experiment.get("readouts",[])),str(experiment.get("statistics",[]))])
            score=len(claim_tokens & tokens(focused))/max(1,len(claim_tokens))
            scored.append((score,experiment.get("experiment_id")))
        score,eid=max(scored,default=(0,None))
        if eid and score>=.40:
            experiment_to_claims[eid].append(cid); linked.add(cid)
            provenance.append({"claim_id":cid,"experiment_id":eid,"method":"paper_evidence_overlap","score":round(score,3)})
    claim_to_experiments={cid:sorted(eid for eid,values in experiment_to_claims.items() if cid in values) for cid in claim_ids}
    return claim_to_experiments,{eid:sorted(dict.fromkeys(values)) for eid,values in experiment_to_claims.items()},provenance


def _identity(value):
    labels = normalized_labels(value)
    return tuple(sorted(re.sub(r"\s+", " ", x.strip().casefold()) for x in labels))


def deduplicate_labeled_entities(items):
    """Merge exact normalized identities while retaining raw labels/provenance."""
    merged = []
    positions = {}
    for item in items or []:
        key = _identity(item)
        if not key or key not in positions:
            copy = dict(item) if isinstance(item, dict) else item
            if isinstance(copy, dict):
                raws = copy.get("raw_labels", [])
                raw = copy.get("raw_label")
                copy["raw_labels"] = list(dict.fromkeys([*raws, *([raw] if raw else [])]))
            positions[key] = len(merged)
            merged.append(copy)
            continue
        existing = merged[positions[key]]
        if not isinstance(existing, dict) or not isinstance(item, dict):
            continue
        existing["raw_labels"] = list(dict.fromkeys([
            *existing.get("raw_labels", []),
            *item.get("raw_labels", []),
            *([item.get("raw_label")] if item.get("raw_label") else []),
        ]))
        if "source_evidence" in existing or "source_evidence" in item:
            existing["source_evidence"] = list(dict.fromkeys([
                *existing.get("source_evidence", []), *item.get("source_evidence", [])
            ]))
    return merged


def deduplicate_experiment_entities(experiment):
    """Deduplicate controlled entity collections after label normalization."""
    result = dict(experiment)
    for field in ("species", "cell_types", "tissues", "assays", "protocols", "readouts", "controls", "timepoints"):
        result[field] = deduplicate_labeled_entities(result.get(field, []))
    result["associated_claim_ids"] = list(dict.fromkeys(canonical_claim_id(x) for x in result.get("associated_claim_ids", []) if x))
    for factor in result.get("experimental_factors", []):
        factor["groups"] = deduplicate_labeled_entities(factor.get("groups", []))
        factor["comparisons"] = list(dict.fromkeys(factor.get("comparisons", [])))
    return result


def upgrade_labeled_values(value):
    """Recursively add normalized_labels without deleting legacy source fields."""
    if isinstance(value, list):
        return [upgrade_labeled_values(x) for x in value]
    if not isinstance(value, dict):
        return value
    upgraded = {k: upgrade_labeled_values(v) for k, v in value.items()}
    if "raw_label" in upgraded and "raw_labels" not in upgraded:
        upgraded["raw_labels"] = [upgraded["raw_label"]] if upgraded["raw_label"] else []
    if "raw_label" in upgraded and "normalized_labels" not in upgraded:
        upgraded["normalized_labels"] = normalized_labels(upgraded)
    return upgraded
