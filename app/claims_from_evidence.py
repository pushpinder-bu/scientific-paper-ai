"""Migrate major findings from a valid legacy evidence file into claims."""
import argparse,json
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--evidence",required=True); p.add_argument("--paper-id",required=True); p.add_argument("--output",required=True); a=p.parse_args(); raw=json.loads(Path(a.evidence).read_text()); e=raw.get("evidence",raw); claims=[]
 for i,f in enumerate(e.get("major_findings",[]),1):
  evidence=[{"source":x,"evidence_type":"paper_figure","experiment":f.get("finding",""),"result":f.get("quantitative_summary",""),"supports_claim":"strongly" if f.get("confidence")=="high" else "partially"} for x in f.get("supporting_figures",[])]
  claims.append({"claim_id":f"C{i:03d}","claim":f.get("finding",""),"claim_type":"descriptive","claim_scope":"other","claim_importance":"major","authors_claim_strength":"moderate","evidence_strength":f.get("confidence","moderate"),"supporting_evidence":evidence,"contradictory_evidence":[],"required_evidence_modalities":[],"external_validation":{"status":"unclear","testable_components":[],"untestable_components":[],"required_data":[]},"limitations":["Migrated from a valid legacy evidence record; external testability was not reassessed."],"source_trace":{"summary":True,"figures":f.get("supporting_figures",[]),"evidence_record":f.get("finding_id")}})
 out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps({"paper_id":a.paper_id,"claims":claims},indent=2)+"\n"); print(f"Migrated {len(claims)} claims: {out}")
if __name__=="__main__":main()
