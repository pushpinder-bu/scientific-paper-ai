"""Assess whether the comprehensive backend is ready for structured queries."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from .query_normalization import canonical_claim_id, canonical_relationship_graph, normalized_labels

ASSAY_TERMS=("scrna","rna-seq","rna sequencing","cut&run","cut_and_run","edu","immunofluorescence","microscopy","electron microscopy","pip-fucci","flow cytometry")
def _load(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def _dimension(experiments,field): return sorted({label for exp in experiments for item in exp.get(field,[]) for label in normalized_labels(item)})
def _check(status,detail,blocking=False): return {"status":status,"detail":detail,"blocking":blocking}
def similarity_text(a,b):
    tokens=lambda value:{x for x in __import__('re').findall(r"[a-z0-9]+",str(value or '').lower()) if len(x)>2}
    left,right=tokens(a),tokens(b)
    return len(left&right)/max(1,len(left|right))

def assay_as_factor_errors(experiments):
    errors=[]
    for exp in experiments:
        for factor in exp.get("experimental_factors",[]):
            label=factor.get("factor",{}); text=" ".join(normalized_labels(label)).lower()
            matched=sorted({x for x in ASSAY_TERMS if x in text})
            if matched: errors.append({"experiment_id":exp.get("experiment_id"),"factor":label,"matched_assay_terms":matched,"warning":"Likely assay represented as an experimental factor."})
    return errors

def build_query_readiness(claims,experiments_package,finding_map,public_resources,analysis_policy="off",evidence=None):
    experiments=experiments_package.get("experiments",[])
    claim_records=claims.get("claims",[])
    claim_ids={canonical_claim_id(x.get("claim_id")) for x in claim_records if x.get("claim_id")}
    claim_to_experiments_raw,experiment_to_claims_raw,link_provenance=canonical_relationship_graph(experiments,claim_records)
    experiment_to_claims={eid:set(ids) for eid,ids in experiment_to_claims_raw.items()}
    claim_to_experiments={cid:claim_to_experiments_raw.get(cid,[]) for cid in claim_ids}
    explicit_unmapped={canonical_claim_id(x.get("claim_id")):x.get("experiment_mapping_reason") for x in claim_records if x.get("experiment_mapping_reason")}
    linked={c for ids in experiment_to_claims.values() for c in ids}
    finding_records=finding_map.get("findings",[])
    findings={canonical_claim_id(x.get("finding_id")) for x in finding_records}
    comparisons=sorted({c for x in experiments for f in x.get("experimental_factors",[]) for c in f.get("comparisons",[])})
    perturbations=sorted({label for x in experiments for p in x.get("perturbations",[]) for label in normalized_labels(p.get("name",p))})
    linked_resources={(r.get("repository"),r.get("identifier")) for x in experiments for r in x.get("public_resources",[]) if r.get("identifier")}
    resources=public_resources.get("resources",[])
    data_resources=[r for r in resources if r.get("resource_class")=="data_repository" or r.get("resource_type") in {"omics_data","processed_object","raw_data","metadata","source_data","image_data"}]
    repositories={r.get("repository") for r in data_resources if r.get("repository")}
    indexed={(r.get("repository"),r.get("identifier") or r.get("accession")) for r in resources}
    subfindings=[s for f in finding_map.get("findings",[]) for s in f.get("structured_subfindings",[])]
    semantic=assay_as_factor_errors(experiments)
    paper_type=((evidence or {}).get("paper_metadata") or {}).get("paper_type","other")
    experiment_applicable=paper_type!="review"
    unlinked=claim_ids-linked-set(explicit_unmapped)
    reverse_mismatches=[]; title_mismatches=[]
    for finding in finding_records:
        cid=canonical_claim_id(finding.get("finding_id")); expected=claim_to_experiments.get(cid,[])
        if sorted(finding.get("experiment_ids",[]))!=expected: reverse_mismatches.append(cid)
        if similarity_text(finding.get("finding"),finding.get("paper_claim"))<.25: title_mismatches.append(cid)
    graph_mismatches=[]
    for eid,cids in experiment_to_claims.items():
        for cid in cids:
            if eid not in claim_to_experiments.get(cid,[]): graph_mismatches.append({"experiment_id":eid,"claim_id":cid,"direction":"experiment_to_claim"})
    for cid,eids in claim_to_experiments.items():
        for eid in eids:
            if cid not in experiment_to_claims.get(eid,set()): graph_mismatches.append({"experiment_id":eid,"claim_id":cid,"direction":"claim_to_experiment"})
    relationship_ok=not unlinked and not reverse_mismatches and not graph_mismatches
    checks={
      "claims_retained":_check("PASS" if claim_ids<=findings else "FAIL",f"{len(claim_ids & findings)}/{len(claim_ids)} claims retained",True),
      "experiment_records":_check("PASS" if experiments else ("FAIL" if experiment_applicable else "NOT_APPLICABLE"),f"{len(experiments)} experiment records",experiment_applicable),
      "claim_experiment_links":_check("PASS" if relationship_ok else "FAIL",f"{len(claim_ids & linked)}/{len(claim_ids)} claims linked; {len(explicit_unmapped)} explicitly not mapped; {len(reverse_mismatches)} finding-map mismatches; {len(graph_mismatches)} relationship graph mismatches",True),
      "finding_internal_consistency":_check("PASS" if not title_mismatches and not reverse_mismatches else "FAIL",f"{len(title_mismatches)} title/claim mismatches; {len(reverse_mismatches)} claim/experiment mismatches",True),
      "important_comparisons_retained":_check("PASS" if comparisons else "NOT_APPLICABLE",f"{len(comparisons)} paper-derived comparisons"),
      "important_subfindings_retained":_check("PASS" if subfindings else "NOT_APPLICABLE","Structured subfindings retained when identified"),
      "experimental_factors_retained":_check("PASS" if any(x.get("experimental_factors") for x in experiments) else "NOT_APPLICABLE","Factors are applicable only when deliberately varied"),
      "factor_assay_separation":_check("PASS" if not semantic else "FAIL",f"{len(semantic)} semantic conflicts",True),
      "replicate_information":_check("PASS" if any(x.get("biological_replicates") is not None for x in experiments) else ("WARNING" if experiments else "NOT_APPLICABLE"),"Unknown remains explicit; absence is non-blocking"),
      "public_resources":_check("PASS" if data_resources else "NOT_APPLICABLE",f"{len(data_resources)} public data resources; {len(resources)-len(data_resources)} non-data external resources"),
      "analysis_policy":_check("PASS",analysis_policy),
    }
    ready=not any(v["blocking"] and v["status"]=="FAIL" for v in checks.values())
    dimensions={k:_dimension(experiments,k) for k in ("species","cell_types","tissues","assays","readouts","protocols")}
    dimensions.update({
        "biological_models_or_systems":sorted({label for x in experiments for label in normalized_labels(x.get("biological_model_or_system") or x.get("experimental_model"))}),
        "experimental_platforms_or_constructs":sorted({label for x in experiments for label in normalized_labels(x.get("experimental_platform_or_construct"))}),
        "experimental_factors":sorted({label for x in experiments for f in x.get("experimental_factors",[]) for label in normalized_labels(f.get("factor"))}),
        "groups":sorted({label for x in experiments for f in x.get("experimental_factors",[]) for g in f.get("groups",[]) for label in normalized_labels(g)}),
        "comparisons":comparisons,"perturbations":perturbations,"repositories":sorted(repositories)
    })
    return {"schema_version":"2.2","paper_id":experiments_package.get("paper_id"),"analysis_policy":analysis_policy,"ready_for_query":ready,"checks":checks,"claim_experiment_graph":{"claim_to_experiments":claim_to_experiments,"experiment_to_claims":{k:sorted(v) for k,v in experiment_to_claims.items()},"explicitly_unmapped_claims":explicit_unmapped,"relationship_provenance":link_provenance,"relationship_graph_mismatches":graph_mismatches,"mismatch_reason":"relationship_graph_mismatch" if graph_mismatches else None},"semantic_warnings":semantic,"counts":{"claims":len(claim_ids),"experiments":len(experiments),**{k:len(v) for k,v in dimensions.items()},"indexed_public_resources":len(indexed),"public_data_resources":len(data_resources),"external_non_data_resources":len(resources)-len(data_resources)},"query_dimensions":dimensions,"missing_claim_ids":sorted(claim_ids-findings),"unlinked_indexed_resources":sorted([list(x) for x in indexed-linked_resources if all(x)]),"notes":["PASS/FAIL checks marked blocking control ready_for_query.","WARNING and NOT_APPLICABLE are non-blocking.","Reports select from this backend and are not canonical evidence storage."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--claims",required=True); p.add_argument("--experiments",required=True); p.add_argument("--finding-map",required=True); p.add_argument("--public-resources",required=True); p.add_argument("--evidence"); p.add_argument("--analysis-policy",choices=["off","selective","full"],default="off"); p.add_argument("--output",required=True)
    a=p.parse_args(); ev=_load(a.evidence) if a.evidence else None
    result=build_query_readiness(_load(a.claims),_load(a.experiments),_load(a.finding_map),_load(a.public_resources),a.analysis_policy,ev.get("evidence",ev) if ev else None)
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2)+"\n"); print(f"Saved query-readiness validation: {out}")
if __name__=="__main__": main()
