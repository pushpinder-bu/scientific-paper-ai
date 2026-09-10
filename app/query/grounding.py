"""Entity grounding and structured scientific-relationship similarity."""
from __future__ import annotations

import re

from .retrieval import searchable_records,text


SUPPORTED_ENTITY_RECORD_TYPES={"claim","experiment","analysis_result"}


def _norm(value):return re.sub(r"[^a-z0-9]+"," ",str(value or "").casefold()).strip()


def _contains_entity(value,entity):
    hay=f" {_norm(value)} "; needle=_norm(entity)
    return bool(needle and f" {needle} " in hay)


def entity_record_text(record):
    return text([record.get("title"),record.get("purpose"),record.get("readouts"),record.get("perturbations"),record.get("experimental_factors"),record.get("cell_types"),record.get("supporting_evidence"),record.get("analysis_result")])


def record_supports_entity(record,entity):
    return record.get("record_type") in SUPPORTED_ENTITY_RECORD_TYPES and _contains_entity(entity_record_text(record),entity)


def _entity_index_matches(records,entity):
    """Resolve a queried name against this library's canonicalized entity
    index (record_type == "entity", built by app/entity_index.py), so a
    query for "EPCR" can be recognized against a paper that only ever
    writes "PROCR" or "CD201". Plain substring matching below cannot close
    this gap on its own -- it only ever sees the literal string asked for.
    """
    needle=_norm(entity)
    matches=[]
    for record in records:
        if record.get("record_type")!="entity":continue
        names=[record.get("canonical_symbol")]+list(record.get("aliases") or [])
        if any(_norm(name)==needle for name in names if name):
            matches.append(record)
    return matches


def _mentioned_claim_records(records,index_matches):
    """The entity index already recorded which claims discuss each entity
    (an LLM read the claim text once, at index-build time); reuse that
    instead of re-deriving it from a second substring pass.

    Claim ids are only unique *within* a paper (every paper numbers its own
    claims C001, C002, ...), so the lookup must be keyed by
    (paper_id, record_id) -- keying by record_id alone would let a claim id
    collision silently resolve an entity's mentions to a same-numbered
    claim in a completely different paper."""
    claim_by_key={(r.get("paper_id"),r.get("record_id")):r for r in records if r.get("record_type")=="claim"}
    result=[]
    for match in index_matches:
        paper_id=match.get("paper_id")
        for mention in match.get("mentions") or []:
            if mention.get("source_type")=="claim":
                record=claim_by_key.get((paper_id,mention.get("source_id")))
                if record is not None:result.append(record)
    return result


def _dedup_records(records):
    seen=set();result=[]
    for record in records:
        key=id(record)
        if key in seen:continue
        seen.add(key);result.append(record)
    return result


def ground_entity(backends,entity):
    records=searchable_records(backends)
    index_matches=_entity_index_matches(records,entity)
    terms=[entity]
    for match in index_matches:
        terms.append(match.get("canonical_symbol"))
        terms.extend(match.get("aliases") or [])
    terms=[t for t in dict.fromkeys(t for t in terms if t)]
    supported=[x for x in records if any(record_supports_entity(x,term) for term in terms)]
    supported=_dedup_records(supported+_mentioned_claim_records(records,index_matches))
    if supported:return "ENTITY_SUPPORTED",supported
    mentioned=[x for x in records if any(_contains_entity(text([x.get("title"),x.get("content"),x.get("methods")]),term) for term in terms)]
    if not mentioned and index_matches:mentioned=index_matches
    return ("ENTITY_MENTION_ONLY" if mentioned else "ENTITY_ABSENT"),[]


RELATIONSHIP_DIMENSIONS={
    "genetic_perturbation":("knockout","knock out","loss","deficien","deletion","crispr","excision","genetic perturbation"),
    "regulatory_chromatin":("chromatin","regulatory","enhancer","accessibility","dorc","peak gene"),
    "transcriptional_program":("transcription","gene expression","rna sequencing","rna-seq","scrna","transcriptom"),
    "differentiation_lineage":("differentiation","lineage","cell state","cell identity","ciliogenesis","reprogramming","fate"),
    "timing_progression":("timing","progression","trajectory","pseudotime","earlier","delayed","accelerated"),
    "functional_phenotype":("phenotype","functional","morphology","cilia","engraftment","colony","marker intensity"),
    "clinical_intervention":("clinical trial","patient","talc","placebo","pleurodesis","mortality","quality of life"),
}


def relationship_dimensions(value):
    source=_norm(value)
    return [name for name,terms in RELATIONSHIP_DIMENSIONS.items() if any(_norm(term) in source for term in terms)]


def finding_context(previous=None,current=None):
    previous=previous or {}; current=current or {}
    source=text([current.get("asserted_findings"),current.get("resolved_perturbations"),[x.get("title") for x in current.get("records",[])],previous.get("source_text")])
    dimensions=list(dict.fromkeys((previous.get("dimensions") or [])+relationship_dimensions(source)))
    perturbations=list(dict.fromkeys((previous.get("perturbation_or_driver") or [])+(current.get("resolved_perturbations") or [])))
    molecular=[x for x in dimensions if x in {"regulatory_chromatin","transcriptional_program"}]
    process=[x for x in dimensions if x in {"differentiation_lineage","timing_progression"}]
    phenotype=[x for x in dimensions if x=="functional_phenotype"]
    return {"dimensions":dimensions,"source_text":source,"perturbation_or_driver":perturbations,"driver_type":"genetic perturbation" if "genetic_perturbation" in dimensions else None,"molecular_effect":molecular,"cellular_process":process,"phenotype":phenotype,"relationship_type":" -> ".join(x.replace("_"," ") for x in dimensions if x!="clinical_intervention")}


def similar_relationship_records(backends,context,min_shared_dimensions=2):
    target=set(context.get("dimensions") or [])-{"clinical_intervention"}
    results=[]
    for record in searchable_records(backends):
        if record.get("record_type") not in {"claim","experiment","analysis_result"}:continue
        dimensions=set(relationship_dimensions(entity_record_text(record)))
        shared=sorted(target&dimensions)
        # Generic intervention/outcome similarity is never sufficient.
        driver=bool(set(shared)&{"genetic_perturbation","regulatory_chromatin"})
        consequence=bool(set(shared)&{"differentiation_lineage","timing_progression","functional_phenotype"})
        if len(shared)<min_shared_dimensions or not (driver and consequence):continue
        rationale=" -> ".join(x.replace("_"," ") for x in shared)
        results.append({**record,"similarity_dimensions":shared,"similarity_rationale":rationale,"retrieval_score":len(shared)*25,"matched_keywords":shared})
    results.sort(key=lambda x:(-x["retrieval_score"],x.get("paper_id") or "",x.get("record_id") or ""))
    selected=[]; per_paper={}
    for item in results:
        pid=item.get("paper_id"); count=per_paper.get(pid,0)
        if count<3:selected.append(item);per_paper[pid]=count+1
    return selected[:12]
