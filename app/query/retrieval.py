"""Deterministic structured retrieval without a vector database."""
from __future__ import annotations
import json,re
from .filters import apply_filters
from .library import evidence_payload, resource_class, unique
from .capabilities import CAPABILITY_PATTERNS,record_is_answer_compatible
from app.query_normalization import normalized_labels

STOP={"which","what","where","when","were","with","that","this","from","have","used","show","each","papers","paper","studies","study","selected","across","major","main","the","and","for","are","does"}

def text(value):
    if value is None:return ""
    if isinstance(value,str):return value
    if isinstance(value,(list,tuple,set)):return " ".join(text(x) for x in value)
    if isinstance(value,dict):return " ".join(text(x) for x in value.values())
    return str(value)
def labels(items): return unique(x for item in items or [] for x in normalized_labels(item))
def tokens(value):
    normalized=re.sub(r"[_\-/]+"," ",text(value).lower())
    result={x for x in re.findall(r"[a-z0-9]+",normalized) if len(x)>2 and x not in STOP}
    if result & {"sequencing","seq"}: result.update({"sequencing","seq"})
    if result & {"scrna","snrna"}: result.update({"single","rna","sequencing","seq"})
    if "single" in result and result & {"sequencing","seq"}: result.update({"rna","scrna","snrna","nucleus"})
    return result

def _common(record,index):
    return {"paper_id":index.get("paper_id"),"canonical_id":index.get("canonical_id"),"paper_display_name":index.get("display_name") or index.get("paper_id"),"paper_title":index.get("title"),"year":index.get("year"),"journal":index.get("journal"),"paper_type":index.get("paper_type"),"query_ready":index.get("query_ready"),"independent_analysis_available":index.get("independent_analysis_available"),
            "query_capabilities":index.get("query_capabilities") or {},
            **{k:index.get(k,[]) for k in ("species","biological_models_or_systems","cell_types","tissues","assays","experimental_factors","comparisons","perturbations")},**record}

def records_from_backend(backend):
    index=backend.get("paper_index",{}); evidence=evidence_payload(backend.get("paper_evidence",{}))
    claims=backend.get("scientific_claims",{}).get("claims",[]); experiments=backend.get("experiments",{}).get("experiments",[]); experiment_by_id={x.get("experiment_id"):x for x in experiments}
    findings={x.get("finding_id"):x for x in backend.get("paper_finding_evidence_map",{}).get("findings",[])}
    graph=backend.get("query_readiness",{}).get("claim_experiment_graph",{})
    result=[]
    result.append(_common({"record_type":"paper","record_id":index.get("paper_id"),"title":index.get("title"),"content":text([index,evidence.get("scientific_objective"),evidence.get("quick_read")]),"public_data_available":index.get("public_data_available"),"public_code_available":index.get("public_code_available")},index))
    for claim in claims:
        cid=claim.get("claim_id"); finding=findings.get(cid,{})
        sources=unique(x.get("source") for x in claim.get("supporting_evidence",[]) if x.get("source"))
        linked_ids=graph.get("claim_to_experiments",{}).get(cid,finding.get("experiment_ids",[])); linked=[experiment_by_id[x] for x in linked_ids if x in experiment_by_id]
        contrasts=claim.get("experimental_contrasts",[])
        result.append(_common({"record_type":"claim","record_id":cid,"claim_id":cid,"title":claim.get("claim"),"content":text(claim),"importance":claim.get("claim_importance"),"evidence_strength":claim.get("evidence_strength"),"associated_experiments":linked_ids,"assays":labels([a for exp in linked for a in exp.get("assays",[])]),"experimental_factors":labels([f.get("factor") for exp in linked for f in exp.get("experimental_factors",[])]),"comparisons":unique(c for exp in linked for f in exp.get("experimental_factors",[]) for c in f.get("comparisons",[])),"experimental_contrasts":contrasts,"contrast_classes":unique(x.get("contrast_class") for x in contrasts),"attribution_scope":unique(y for x in contrasts for y in x.get("attribution_scope",[])),"potential_alternative_attributions":[y for x in contrasts for y in x.get("potential_alternative_attributions",[])],"perturbations":labels([p.get("name",p) for exp in linked for p in exp.get("perturbations",[])]),"figure_or_source":sources,"supporting_evidence":claim.get("supporting_evidence",[]),"alternative_interpretations":claim.get("alternative_interpretations",[]),"missing_evidence":claim.get("missing_evidence",[]),"independent_validation_status":finding.get("independent_validation_result") or finding.get("independent_validation_status"),"public_resources":claim.get("public_data",[])},index))
    for exp in experiments:
        factors=exp.get("experimental_factors",[])
        result.append(_common({"record_type":"experiment","record_id":exp.get("experiment_id"),"experiment_id":exp.get("experiment_id"),"title":exp.get("name"),"content":text(exp),"purpose":exp.get("scientific_purpose"),"model_system":normalized_labels(exp.get("biological_model_or_system") or exp.get("experimental_model")),"species":labels(exp.get("species")),"cell_types":labels(exp.get("cell_types")),"tissues":labels(exp.get("tissues")),"experimental_factors":labels([x.get("factor") for x in factors]),"groups":labels([g for x in factors for g in x.get("groups",[])]),"comparisons":unique(c for x in factors for c in x.get("comparisons",[])),"perturbations":labels([x.get("name",x) for x in exp.get("perturbations",[])]),"controls":labels(exp.get("controls")),"protocols":labels(exp.get("protocols")),"timepoints":labels(exp.get("timepoints")),"assays":labels(exp.get("assays")),"readouts":labels(exp.get("readouts")),"replicate_structure":{"biological":exp.get("biological_replicates"),"technical":exp.get("technical_replicates"),"unit_of_inference":exp.get("unit_of_inference")},"figure_or_source":exp.get("figure_panels",[]),"associated_claims":graph.get("experiment_to_claims",{}).get(exp.get("experiment_id"),exp.get("associated_claim_ids",[])),"statistics":exp.get("statistics",[]),"public_resources":exp.get("public_resources",[])},index))
    limitations=evidence.get("limitations") or []
    if limitations: result.append(_common({"record_type":"limitation","record_id":"limitations","title":"Major limitations","content":text(limitations),"limitations":limitations},index))
    # Paper-level workflow_steps/controls/experimental_design (distinct
    # from any per-experiment controls/protocols above -- a paper can have
    # these even with no experiments.json at all, e.g. Kim_NatureComm) sat
    # entirely unindexed until now: no record type carried them, so a
    # methodology question about such a paper had nothing to find even
    # though paper_evidence.json plainly has the answer.
    methods=evidence.get("methods") or []
    workflow_steps=evidence.get("workflow_steps") or []
    paper_level_controls=evidence.get("controls") or []
    experimental_design=evidence.get("experimental_design") or []
    if methods or workflow_steps or paper_level_controls or experimental_design:
        result.append(_common({"record_type":"method","record_id":"methods","title":"Methods, workflow, and controls","content":text([methods,workflow_steps,paper_level_controls,experimental_design]),"methods":methods,"workflow_steps":workflow_steps,"paper_level_controls":paper_level_controls,"experimental_design":experimental_design},index))
    for resource in backend.get("public_resources",{}).get("resources",[]):
        result.append(_common({"record_type":"resource","record_id":resource.get("resource_id") or resource.get("identifier"),"title":f"{resource.get('repository','')} {resource.get('identifier','')}".strip(),"content":text(resource),"resource_class":resource_class(resource),"resource":resource},index))
    for number,item in enumerate(backend.get("analysis_results",[]),1):
        data=item.get("data",{})
        result.append(_common({"record_type":"analysis_result","record_id":f"analysis-{number}","title":data.get("claim_id") or data.get("validation_result") or "Independent analysis result","content":text(data),"analysis_result":data,"source_path":item.get("path"),"claim_id":data.get("claim_id")},index))
    for entity in backend.get("entities",{}).get("entities",[]):
        result.append(_common({"record_type":"entity","record_id":entity.get("entity_id"),"title":entity.get("canonical_symbol"),"content":text([entity.get("canonical_symbol"),entity.get("aliases"),entity.get("roles_summary")]),"canonical_symbol":entity.get("canonical_symbol"),"aliases":entity.get("aliases",[]),"entity_type":entity.get("entity_type"),"roles_summary":entity.get("roles_summary"),"mentions":entity.get("mentions",[])},index))
    return result

def searchable_records(backends): return [record for backend in backends for record in records_from_backend(backend)]

def _intent_boost(question,record):
    q=question.lower(); kind=record.get("record_type"); boost=0
    if any(x in q for x in ("experiment","study design","experimental design")) and kind=="experiment": boost+=5
    if "claim" in q or "evidence support" in q or "what evidence" in q:
        if kind=="claim": boost+=5
    if "limitation" in q and kind=="limitation": boost+=10
    if any(x in q for x in ("publicly available","public data","reusable data")):
        if kind=="resource" and record.get("resource_class")=="data_repository": boost+=12
        if kind=="paper" and record.get("public_data_available"): boost+=8
    if "compare" in q and kind in {"paper","experiment"}: boost+=4
    if "perturbation" in q and kind=="experiment": boost+=4
    # Methodology questions ("what controls were used", "tell me the
    # workflow/protocol") name a field an experiment record actually
    # carries (controls/protocols), but neither the field name itself nor
    # a generic keyword-overlap pass over free text reliably surfaces it --
    # e.g. a control literally labeled "WT" never contains the word
    # "control". Boost directly on the field being both requested and
    # populated, the same pattern already used above for public data and
    # limitations.
    if any(x in q for x in ("control","controls")) and ((kind=="experiment" and record.get("controls")) or (kind=="method" and record.get("paper_level_controls"))): boost+=12
    if any(x in q for x in ("workflow","protocol","protocols","procedure")) and ((kind=="experiment" and record.get("protocols")) or (kind=="method" and record.get("workflow_steps"))): boost+=12
    if "method" in q and kind in {"method","experiment"}: boost+=6
    if "design" in q and kind=="method" and record.get("experimental_design"): boost+=8
    return boost

def _modality_compatibility(intent,record):
    requested=getattr(intent,"requested_assays_or_modalities",[]) if intent else []
    if not requested:return 0
    hay=text([record.get("assays"),record.get("readouts"),record.get("content")]).casefold().replace("_"," ")
    matched=0
    for capability in requested:
        if any(pattern in hay for pattern in CAPABILITY_PATTERNS.get(capability,())): matched+=1
    return matched

def retrieve(question,backends,filters=None,record_types=None,limit=None,intent=None):
    records=apply_filters(searchable_records(backends),filters or {})
    if intent and intent.paper_scope:
        allowed=set(intent.paper_scope); records=[x for x in records if x.get("paper_id") in allowed]
    if intent and intent.requested_assays_or_modalities:
        required=set(intent.requested_assays_or_modalities)
        records=[x for x in records if all(x.get("query_capabilities",{}).get(capability,False) for capability in required)]
    if intent and (intent.required_capabilities or intent.requested_measurement):
        records=[x for x in records if record_is_answer_compatible(intent,x)]
    if record_types: records=[x for x in records if x.get("record_type") in set(record_types)]
    else:
        # Entity records are a canonicalization index over claim/finding text
        # (see app/entity_index.py, app/query/grounding.py's ground_entity),
        # not narrative evidence in their own right -- their content
        # duplicates claim/experiment text, so leaving them in default
        # free-text retrieval would let a gene-heavy roles_summary outrank
        # or crowd out the actual evidence records a question is asking
        # about. They are reached explicitly instead: via ground_entity, or
        # by passing record_types=["entity"].
        records=[x for x in records if x.get("record_type")!="entity"]
    qlower=question.lower()
    if intent and intent.query_type=="cross_paper_inventory" and not (intent.required_capabilities or intent.requested_measurement) and any(x in qlower for x in ("which papers","which paper","which studies","which study")):
        records=[x for x in records if x.get("record_type")=="paper"]
    if intent and "primary_outcome" in intent.requested_fields:
        records=[x for x in records if x.get("record_type") in {"claim","experiment"} and "primary" in text([x.get("title"),x.get("purpose"),x.get("content")]).casefold()]
    if "experimental perturbation" in qlower or "which experiments" in qlower: records=[x for x in records if x.get("record_type")=="experiment"]
    if "limitation" in qlower: records=[x for x in records if x.get("record_type")=="limitation"]
    public_intent=any(x in qlower for x in ("publicly available","public data","reusable data"))
    if public_intent:
        records=[x for x in records if (x.get("record_type")=="resource" and x.get("resource_class")=="data_repository") or (x.get("record_type")=="paper" and x.get("public_data_available"))]
    single_seq="single" in qlower and any(x in qlower for x in ("sequencing","seq"))
    query_tokens=tokens(question); ranked=[]
    for record in records:
        # Scoring must see every field a methodology question could
        # plausibly ask about (controls, protocols, readouts, groups, the
        # model system, ...), not just title/content/assays/perturbations/
        # comparisons -- otherwise a term like "workflow" or "controls"
        # never overlaps with an experiment record that literally has that
        # data, because the field's own values don't happen to repeat the
        # field's name in prose.
        hay=tokens([record.get("title"),record.get("content"),record.get("assays"),record.get("perturbations"),record.get("comparisons"),record.get("controls"),record.get("protocols"),record.get("groups"),record.get("readouts"),record.get("model_system"),record.get("cell_types"),record.get("tissues"),record.get("workflow_steps"),record.get("paper_level_controls"),record.get("experimental_design")])
        if single_seq and not ("single" in hay and bool(hay & {"sequencing","seq"})): continue
        overlap=len(query_tokens & hay)
        # "the controls used" vs. a control literally labeled "wild-type
        # control" never share the token "controls" (plural vs singular --
        # tokens() does no stemming), so a pure token-overlap gate would
        # discard the record before _intent_boost's field-aware boost below
        # ever runs. Methodology-question keywords join the existing
        # broad-intent bypass list for the same reason "limitation" and
        # "public data" already do.
        broad_intent=any(x in qlower for x in ("compare","each paper","limitation","publicly available","public data","reusable data","control","controls","workflow","protocol","protocols","procedure"))
        if overlap==0 and not broad_intent: continue
        compatibility=_modality_compatibility(intent,record)
        score=compatibility*20+overlap*2+_intent_boost(question,record)
        if score>0: ranked.append({**record,"retrieval_score":score,"matched_keywords":sorted(query_tokens&hay)})
    ranked=sorted(ranked,key=lambda x:(-x["retrieval_score"],x.get("paper_id","") or "",x.get("record_id","") or ""))
    if any(x in qlower for x in ("which papers","which paper","which studies","which study","each paper","compare","across the selected")):
        first=[]; seen=set()
        for item in ranked:
            if item.get("paper_id") not in seen: first.append(item); seen.add(item.get("paper_id"))
        ranked=first+[x for x in ranked if x not in first]
    cross=bool(getattr(intent,"cross_paper",False)) or any(x in qlower for x in ("which papers","which paper","which studies","which study","each paper","compare","across the selected","across all"))
    budget=limit if limit is not None else (20 if cross else 8)
    if cross:
        balanced=[]; per_paper={}
        for item in ranked:
            pid=item.get("paper_id"); count=per_paper.get(pid,0)
            if count<4: balanced.append(item); per_paper[pid]=count+1
        ranked=balanced
    return ranked[:budget]
