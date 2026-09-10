"""Create a paper-generic finding backend from claims and evidence."""
import argparse, json, re
from pathlib import Path
from .query_normalization import canonical_claim_id, canonical_relationship_graph

def tokens(text): return {x for x in re.findall(r"[a-z0-9]+",(text or "").lower()) if len(x)>3}
def similarity(a,b):
    x,y=tokens(a),tokens(b); return len(x&y)/max(1,len(x|y))

def build(claims,evidence,experiments,resource_map=None):
    major=evidence.get("major_findings",[]); exps=experiments.get("experiments",[])
    claim_to_experiments,_,link_provenance=canonical_relationship_graph(exps,claims.get("claims",[]))
    resources={x.get("claim_id"):x for x in (resource_map or {}).get("claims",[])}
    findings=[]
    for claim in claims.get("claims",[]):
        cid=canonical_claim_id(claim.get("claim_id")); match=max(major,key=lambda x:similarity(claim.get("claim"),x.get("finding")),default={})
        if similarity(claim.get("claim"),match.get("finding"))<.03: match={}
        evidence_items=claim.get("supporting_evidence",[])
        linked=claim_to_experiments.get(cid,[])
        # The canonical claim is the only safe title source: fuzzy major-finding
        # matches may retrieve a biologically related but different experiment.
        finding={"finding_id":cid,"experiment_ids":linked,"structured_subfindings":match.get("structured_subfindings",[]),"finding":claim.get("claim"),"paper_claim":claim.get("claim"),"experimental_contrasts":claim.get("experimental_contrasts",[]),"paper_evidence_types":sorted({x.get("evidence_type") for x in evidence_items if x.get("evidence_type")}),"paper_evidence":evidence_items,"paper_figures":match.get("supporting_figures",[]),"independent_validation_status":"not_requested","independent_validation_result":"NOT TESTED","independent_validation_summary":"Independent reanalysis was not requested under analysis_policy=off.","untested_components":(claim.get("external_validation") or {}).get("untestable_components",[]),"claim_resource_eligibility":resources.get(cid,{})}
        findings.append(finding)
    return {"schema_version":"2.1","paper_id":claims.get("paper_id"),"report_organization":"major_scientific_findings","interpretation_rule":"Paper evidence is canonical; independent evidence is optional and additive.","relationship_provenance":link_provenance,"findings":findings}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--claims",required=True); p.add_argument("--evidence",required=True); p.add_argument("--experiments",required=True); p.add_argument("--resource-map"); p.add_argument("--output",required=True); a=p.parse_args()
    load=lambda x:json.loads(Path(x).read_text()); raw=load(a.evidence); result=build(load(a.claims),raw.get("evidence",raw),load(a.experiments),load(a.resource_map) if a.resource_map and Path(a.resource_map).exists() else None)
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n"); print(f"Mapped {len(result['findings'])} findings: {out}")
if __name__=="__main__": main()
