"""Per-paper entity index: canonicalized genes/markers/pathways/compounds.

QUERY's existing grounding (app/query/grounding.py: ground_entity) can only
tell whether a paper "supports" or merely "mentions" an entity by testing
literal substring containment against claim/experiment free text. That
means asking about "EPCR" returns nothing useful for a paper that only ever
writes "PROCR" or "CD201" -- the same limitation that made confound search
expansion need its own alias-splitting helper (see
literature_context._confound_entity_variants). This module builds a
per-paper index that resolves that: one canonical entity per
gene/protein/marker/pathway/compound, its known aliases as used IN THIS
PAPER, and where in the paper's already-extracted claims and findings it is
discussed and in what role.

This is a post-hoc index over BUILD's existing output, in the same spirit
as app.query.library.generate_paper_index: it reads already-extracted
scientific_claims.json and paper_evidence.json (never the raw PDF) and adds
one new artifact, entities.json, alongside them. Unlike paper_index.json's
pure deterministic aggregation, identifying and canonicalizing entities
this way needs actual reading comprehension -- the same reason
literature_context asks an LLM what might confound a comparison rather than
pattern-matching the claim text -- so this makes one LLM call per paper.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .llm import LLMClient

ENTITY_INDEX_SCHEMA_VERSION = "1.0"
# This bounds the JSON schema's maxItems, so it is a hard ceiling the model
# cannot exceed even if a paper genuinely discusses more distinct entities
# (observed with a cytokine/marker-dense paper that hit exactly 40 and
# dropped a real, claim-cited entity as a result). 60 gives real headroom
# above every paper indexed so far (max observed: 40, i.e. this same paper
# once truncated) without unbounded growth.
ENTITY_MAX_COUNT = 60
ENTITY_MAX_ALIASES = 6
ENTITY_MAX_MENTIONS = 8

ENTITY_TYPES = [
    "gene_or_protein",
    "cell_surface_marker",
    "pathway_or_process",
    "drug_or_compound",
    "other_molecular_entity",
]

MENTION_ROLES = [
    "measured_marker",
    "perturbation_target",
    "regulator",
    "comparator_marker",
    "pathway_context",
    "biomarker_readout",
    "other",
]

ENTITY_INDEX_EXTRACTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "entities": {
            "type": "array",
            "maxItems": ENTITY_MAX_COUNT,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "canonical_symbol": {"type": "string"},
                    "aliases": {
                        "type": "array",
                        "maxItems": ENTITY_MAX_ALIASES,
                        "items": {"type": "string"},
                    },
                    "entity_type": {"type": "string", "enum": ENTITY_TYPES},
                    "roles_summary": {"type": "string"},
                    "mentions": {
                        "type": "array",
                        "maxItems": ENTITY_MAX_MENTIONS,
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {
                                "source_type": {"type": "string", "enum": ["claim", "finding"]},
                                "source_id": {"type": "string"},
                                "role": {"type": "string", "enum": MENTION_ROLES},
                                "context": {"type": "string"},
                            },
                            "required": ["source_type", "source_id", "role", "context"],
                        },
                    },
                },
                "required": ["canonical_symbol", "aliases", "entity_type", "roles_summary", "mentions"],
            },
        },
    },
    "required": ["entities"],
}


def _load_json(path):
    path = Path(path)
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _claims_digest(claims_doc):
    """Render each claim's own text plus its supporting-evidence results and
    contrast group labels -- the free text where entity names actually
    appear -- as one block per claim_id, for the LLM to read."""
    blocks = []
    for claim in (claims_doc or {}).get("claims", []):
        claim_id = claim.get("claim_id")
        if not claim_id:
            continue
        lines = [f"[{claim_id}] {claim.get('claim', '')}"]
        for item in claim.get("supporting_evidence", []) or []:
            result = item.get("result")
            if result:
                lines.append(f"  evidence ({item.get('source', '')}): {result}")
        for label in ("models", "conditions"):
            values = claim.get(label) or []
            if values:
                lines.append(f"  {label}: {'; '.join(str(v) for v in values)}")
        for contrast in claim.get("experimental_contrasts", []) or []:
            for side in ("group_a", "group_b"):
                group = contrast.get(side) or {}
                focal = group.get("focal_variable") or group.get("label")
                if focal:
                    lines.append(f"  {side}: {focal}")
        for interp in claim.get("alternative_interpretations", []) or []:
            lines.append(f"  alternative interpretation: {interp}")
        blocks.append("\n".join(lines))
    return blocks


def _findings_digest(evidence_doc):
    """Same idea as _claims_digest, over paper_evidence.json's major_findings
    -- the quantitative_summary text is where gene-level results (fold
    changes, marker panels) tend to be spelled out explicitly."""
    evidence = (evidence_doc or {}).get("evidence", evidence_doc) if isinstance(evidence_doc, dict) else {}
    blocks = []
    for finding in (evidence or {}).get("major_findings", []) or []:
        finding_id = finding.get("finding_id")
        if not finding_id:
            continue
        lines = [f"[{finding_id}] {finding.get('finding', '')}"]
        if finding.get("quantitative_summary"):
            lines.append(f"  quantitative: {finding['quantitative_summary']}")
        if finding.get("biological_interpretation"):
            lines.append(f"  interpretation: {finding['biological_interpretation']}")
        blocks.append("\n".join(lines))
    return blocks


def _build_prompt(paper_id, claims_blocks, findings_blocks):
    return (
        f"Below are the already-extracted claims and major findings for paper '{paper_id}'. "
        "Identify every specific gene, protein, cell-surface marker, signaling pathway, or "
        "drug/compound/cytokine that is explicitly named in this text -- the concrete molecular "
        "entities a researcher would want to look up across their paper library, not generic "
        "biological terms, not cell types or tissues, not assay/technique names.\n\n"
        "Each entity you return must be CANONICALIZED: if the same entity appears under more than "
        "one name in this text (e.g. a gene and its protein's common alias, such as PROCR and EPCR "
        "and CD201 for the same gene), return it ONCE with one canonical_symbol (prefer the "
        "official gene/protein symbol) and the other names listed under aliases -- never as "
        "separate entities. Likewise do not split one entity into near-duplicates over casing or "
        "punctuation.\n\n"
        "For each entity, list every claim or finding ID where it is discussed, with a role "
        "(measured_marker: its level/expression was measured as a readout; perturbation_target: it "
        "was knocked out/down, inhibited, or overexpressed; regulator: implicated as an upstream "
        "driver of the effect; comparator_marker: used to define/sort a comparison group; "
        "pathway_context: named as mechanistic context without being directly measured; "
        "biomarker_readout: a clinical/diagnostic readout; other) and a short quoted-or-paraphrased "
        "context snippet (under ~20 words) grounding that mention.\n\n"
        "Only include an entity that is explicitly named in the text below -- do not infer "
        "additional entities that are not mentioned. If nothing qualifies, return an empty list.\n\n"
        "=== Claims ===\n" + ("\n\n".join(claims_blocks) or "(none)") + "\n\n"
        "=== Major findings ===\n" + ("\n\n".join(findings_blocks) or "(none)")
    )


def _entity_variants(canonical_symbol, aliases):
    """Token set used to detect two LLM-returned entities that are really
    the same thing, mirroring literature_context._confound_entity_variants
    (comma/slash/paren/" or " splitting) plus the alias list itself."""
    names = [canonical_symbol] + list(aliases or [])
    tokens = set()
    for name in names:
        tokens |= {p.strip().casefold() for p in re.split(r"[,/()]+| or ", str(name or "")) if p.strip()}
    return tokens


def _merge_duplicate_entities(raw_entities):
    """Best-effort safety net: even with the canonicalization instruction
    above, merge any entities the LLM still split apart, the same way
    literature_context._confound_candidates clusters independent samples."""
    clusters = []
    for entity in raw_entities:
        symbol = str(entity.get("canonical_symbol", "")).strip()
        if not symbol:
            continue
        aliases = [str(a).strip() for a in entity.get("aliases", []) if str(a).strip()]
        tokens = _entity_variants(symbol, aliases)
        if not tokens:
            continue
        cluster = next((c for c in clusters if c["tokens"] & tokens), None)
        if cluster is None:
            clusters.append({
                "tokens": tokens,
                "canonical_symbol": symbol,
                "aliases": list(dict.fromkeys(aliases)),
                "entity_type": entity.get("entity_type") or "other_molecular_entity",
                "roles_summary": [entity.get("roles_summary", "")] if entity.get("roles_summary") else [],
                "mentions": list(entity.get("mentions", [])),
            })
            continue
        cluster["tokens"] |= tokens
        if symbol.casefold() != cluster["canonical_symbol"].casefold() and symbol not in cluster["aliases"]:
            cluster["aliases"].append(symbol)
        for alias in aliases:
            if alias.casefold() != cluster["canonical_symbol"].casefold() and alias not in cluster["aliases"]:
                cluster["aliases"].append(alias)
        if entity.get("roles_summary"):
            cluster["roles_summary"].append(entity["roles_summary"])
        cluster["mentions"].extend(entity.get("mentions", []))

    merged = []
    for cluster in clusters:
        seen_mentions = set()
        mentions = []
        for mention in cluster["mentions"]:
            key = (mention.get("source_type"), mention.get("source_id"), mention.get("role"))
            if key in seen_mentions:
                continue
            seen_mentions.add(key)
            mentions.append(mention)
        merged.append({
            "canonical_symbol": cluster["canonical_symbol"],
            "aliases": cluster["aliases"][:ENTITY_MAX_ALIASES],
            "entity_type": cluster["entity_type"],
            "roles_summary": " ".join(cluster["roles_summary"][:2]),
            "mentions": mentions[:ENTITY_MAX_MENTIONS],
            "mention_count": len(mentions),
        })
    merged.sort(key=lambda e: (-e["mention_count"], e["canonical_symbol"].casefold()))
    return merged


def extract_entities(paper_id, claims_doc, evidence_doc, model=None):
    """One LLM call: read already-extracted claims + major findings for one
    paper and return its canonicalized entity list (no entity_id yet).

    Returns [] if there is nothing to read from (no claims and no findings)
    -- there is deliberately no silent except-and-return-[] here, unlike the
    best-effort confound-candidate expansion: this is invoked explicitly by
    scripts/generate_entity_index.py against one paper at a time, so a real
    failure (bad API key, network, malformed response) should surface to
    the caller rather than quietly produce an empty index.
    """
    claims_blocks = _claims_digest(claims_doc)
    findings_blocks = _findings_digest(evidence_doc)
    if not claims_blocks and not findings_blocks:
        return []

    parsed, _usage, _response_id = LLMClient().generate_structured(
        system_prompt="",
        user_prompt=_build_prompt(paper_id, claims_blocks, findings_blocks),
        schema=ENTITY_INDEX_EXTRACTION_SCHEMA,
        schema_name="entity_index",
        model=model,
        reasoning_effort=None,
        task="entity_index_extraction",
    )
    return _merge_duplicate_entities(parsed.get("entities", []))


def generate_entity_index(paper_dir, output=None, model=None):
    """Build entities.json for one paper directory from its existing
    scientific_claims.json and paper_evidence.json, mirroring
    app.query.library.generate_paper_index's write-if-output-given shape."""
    paper_dir = Path(paper_dir)
    paper_id = paper_dir.name
    claims_doc = _load_json(paper_dir / "scientific_claims.json")
    evidence_doc = _load_json(paper_dir / "paper_evidence.json")
    entities = extract_entities(paper_id, claims_doc, evidence_doc, model=model)
    for position, entity in enumerate(entities, 1):
        entity["entity_id"] = f"E{position:03d}"
    index = {
        "schema_version": ENTITY_INDEX_SCHEMA_VERSION,
        "paper_id": paper_id,
        "entities": entities,
    }
    if output:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return index
