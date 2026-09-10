#!/usr/bin/env python3
"""Run the resumable BUILD pipeline for a scientific publication."""
from __future__ import annotations
import argparse, hashlib, json, os, re, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[1]; VERSION="5.1"
def now(): return datetime.now(timezone.utc).isoformat()
def digest(paths):
    h=hashlib.sha256()
    for p in paths:
        p=Path(p); h.update(str(p).encode())
        if p.is_file(): h.update(p.read_bytes())
        elif p.is_dir():
            for f in sorted(x for x in p.rglob("*") if x.is_file()): h.update(str(f.relative_to(p)).encode()); h.update(f.read_bytes())
    return h.hexdigest()
def valid(path):
    p=Path(path)
    if p.is_dir(): return any(p.iterdir())
    if not p.is_file() or p.stat().st_size==0:return False
    if p.suffix==".json":
        try: json.loads(p.read_text())
        except Exception:return False
    return True
def current_evidence(path):
    if not valid(path): return False
    raw=json.loads(Path(path).read_text()); evidence=raw.get("evidence",raw)
    return isinstance(evidence.get("experimental_context"),dict) and isinstance(evidence.get("experiments"),list) and all("structured_subfindings" in x for x in evidence.get("major_findings",[]))
def safe_id(path,override=None):
    raw=override or Path(path).stem; value=re.sub(r"[^A-Za-z0-9_-]+","_",raw).strip("_-")
    if not value: raise ValueError("paper_id is empty after sanitization")
    return value
def run(command,dry=False,verbose=False):
    print("$ "+" ".join(map(str,command)))
    if not dry: subprocess.run(list(map(str,command)),cwd=ROOT,check=True,stdout=None if verbose else None)

def paths(root,pid):
    p=root/pid; pub=p/"public_data"; reports=p/"reports"
    return {"root":p,"summary":p/"summary/paper_summary.md","text":p/"summary/extracted_text.txt","registry":p/"layout_debug/figure_registry.json","rendered":p/"layout_debug/rendered","figures":p/"figures","figure_analysis":p/"figure_analysis","evidence":p/"paper_evidence.json","evidence_manifest":p/"paper_evidence_manifest.json","claims":p/"scientific_claims.json","claim_context":p/"claim_context.json","literature_cache":p/"literature_context/provider_cache","retrieval_manifest":p/"literature_context/retrieval_manifest.json","context":p/"experimental_context.json","experiments":p/"experiments.json","resources":pub/"public_resources.json","inventory":pub/"resource_inventory.json","resource_map":pub/"claim_resource_map.json","download_plan":pub/"resource_download_plan.json","finding_map":p/"paper_finding_evidence_map.json","readiness":p/"query_readiness.json","decision":p/f"analysis_decision.json","manifest":p/"pipeline_manifest.json","quick":reports/"quick_review.pdf","deep":reports/"deep_review.pdf","qc":reports/"report_qc.json"}

class Build:
    def __init__(self,pdf,args):
        self.pdf=pdf; self.a=args; self.pid=safe_id(pdf,args.paper_id); self.p=paths(args.output_root,self.pid); self.old=json.loads(self.p["manifest"].read_text()) if valid(self.p["manifest"]) else {}; self.records=[]; self.warnings=[]; self.errors=[]
    def stage(self,name,kind,inputs,outputs,command,force=False,optional=False):
        ih=digest(inputs); previous=next((x for x in self.old.get("stages",[]) if x.get("stage")==name),{})
        cached=not force and all(valid(x) for x in outputs) and (not previous or previous.get("input_hash")==ih)
        action="SKIP" if cached else "RUN"; print(f"[{action}] {name}")
        rec={"stage":name,"class":kind,"status":"cached" if cached else "planned" if self.a.dry_run else "running","input_hash":ih,"outputs":[str(Path(x).relative_to(self.p['root'])) for x in outputs],"timestamp":now()}; self.records.append(rec)
        if cached or self.a.dry_run:return
        try: run(command,False,self.a.verbose); rec["status"]="completed"; rec["completed_at"]=now()
        except Exception as e:
            rec["status"]="failed"; rec["error"]=str(e); (self.warnings if optional else self.errors).append(f"{name}: {e}")
            if not optional: self.save("failed"); raise
    def save(self,status="completed"):
        if self.a.dry_run:return
        self.p["root"].mkdir(parents=True,exist_ok=True)
        literature=json.loads(self.p["claim_context"].read_text()) if valid(self.p["claim_context"]) else {}
        data={"paper_id":self.pid,"source_pdf":str(self.pdf),"pipeline_version":VERSION,"visual_policy":self.a.visual_policy,"schema_versions":{"scientific_claims":"1.1","experimental_contrasts":"1.0","experiments":"2.1","finding_map":"2.1","query_readiness":"2.2","public_resources":"1.1","claim_context":"1.1"},"analysis_policy":self.a.analysis_policy,"literature_context_policy":self.a.literature_context,"literature_context_status":literature.get("status","not_run"),"retrieval_date":literature.get("retrieval_date"),"claims_contextualized":len(literature.get("claims",[])),"sources_retrieved":sum(len(c.get("current_context",{}).get("all_sources",[])) for c in literature.get("claims",[])),"status":status,"source_pdf_hash":digest([self.pdf]),"stages":self.records,"warnings":self.warnings+literature.get("warnings",[]),"errors":self.errors,"updated_at":now()}
        self.p["manifest"].write_text(json.dumps(data,indent=2)+"\n")
    def execute(self):
        p=self.p; py=sys.executable; force=self.a.force
        print(f"\nPaper ID: {self.pid}\nAnalysis policy: {self.a.analysis_policy}\nLiterature context: {self.a.literature_context}\n\nPlanned stages:")
        self.stage("PDF extraction, figure extraction, and scientific summary","CORE",[self.pdf],[p["summary"],p["text"],p["registry"]],[py,"-m","app.main",self.pdf,"--output-dir",self.a.output_root,"--paper-id",self.pid,"--figure-dpi",self.a.dpi],force)
        self.stage("figure interpretation","CORE",[p["registry"],p["rendered"]],[p["figure_analysis"]],[py,"-m","app.figure_batch_test","--all","--mode","legend","--registry",p["registry"],"--rendered-dir",p["rendered"],"--figure-dir",p["figures"],"--analysis-dir",p["figure_analysis"],"--dpi",self.a.dpi,"--model",self.a.figure_model,"--reasoning",self.a.reasoning],force)
        self.stage("paper evidence","CORE",[p["summary"],p["text"],p["figure_analysis"]],[p["evidence"]],[py,"-m","app.paper_evidence","--summary",p["summary"],"--pdf",self.pdf,"--full-text",p["text"],"--figure-analysis-dir",p["figure_analysis"],"--output",p["evidence"],"--manifest",p["evidence_manifest"],"--paper-type",self.a.paper_type,"--model",self.a.evidence_model,"--reasoning",self.a.reasoning],force)
        self.stage("experimental metadata and experiment records","CORE",[p["evidence"]],[p["context"],p["experiments"]],[py,"-m","app.evidence_backend","--evidence",p["evidence"],"--paper-id",self.pid,"--context-output",p["context"],"--experiments-output",p["experiments"]],force)
        self.stage("scientific claims and subfindings","CORE",[p["evidence"],p["summary"],p["figure_analysis"],p["experiments"],p["context"],ROOT/"app/experimental_contrast.py"],[p["claims"]],[py,"-m","app.scientific_claims","--evidence",p["evidence"],"--summary",p["summary"],"--figure-analysis-dir",p["figure_analysis"],"--experiments",p["experiments"],"--experimental-context",p["context"],"--output",p["claims"],"--model",self.a.evidence_model,"--reasoning",self.a.reasoning],force)
        if self.a.skip_public_resources:
            if not self.a.dry_run:
                p["resources"].parent.mkdir(parents=True,exist_ok=True); p["resources"].write_text(json.dumps({"schema_version":"1.0","paper_id":self.pid,"resources":[]},indent=2)+"\n"); shutil.copy2(p["resources"],p["inventory"])
            print("[SKIP] public resource stages — explicitly disabled")
        else:
            rf=force or self.a.refresh_resources
            self.stage("public resource discovery","OPTIONAL",[p["text"],p["claims"],p["evidence"]],[p["resources"]],[py,"-m","app.omics.public_data_discovery","--full-text",p["text"],"--claims",p["claims"],"--evidence",p["evidence"],"--output",p["resources"]],rf,True)
            self.stage("resource inventory","OPTIONAL",[p["resources"]],[p["inventory"]],[py,"-m","app.omics.resource_inspector","--resources",p["resources"],"--output",p["inventory"]],rf,True)
            if not self.a.dry_run and valid(p["inventory"]):
                inventory=json.loads(p["inventory"].read_text()); total=len(inventory.get("resources",[])); inspected=sum(x.get("inspection_status")=="inspected" for x in inventory.get("resources",[]))
                if total and inspected==0: self.warnings.append(f"Resource metadata inspection was unavailable for all {total} indexed resources; discovery records were retained.")
        if not self.a.dry_run and not valid(p["resources"]): p["resources"].parent.mkdir(parents=True,exist_ok=True); p["resources"].write_text(json.dumps({"schema_version":"1.0","paper_id":self.pid,"resources":[]},indent=2)+"\n")
        if not self.a.dry_run and not valid(p["inventory"]): shutil.copy2(p["resources"],p["inventory"])
        self.stage("claim-resource mapping","OPTIONAL",[p["claims"],p["inventory"]],[p["resource_map"]],[py,"-m","app.omics.data_resource_resolver","--claims",p["claims"],"--inventory",p["inventory"],"--output",p["resource_map"]],force or self.a.refresh_resources,True)
        self.stage("resource download planning","OPTIONAL",[p["resource_map"]],[p["download_plan"]],[py,"-m","app.omics.resource_download_plan","--claim-resource-map",p["resource_map"],"--output",p["download_plan"]],force or self.a.refresh_resources,True)
        self.stage("finding evidence map","CORE",[p["claims"],p["evidence"],p["experiments"],p["resource_map"]],[p["finding_map"]],[py,"-m","app.finding_evidence_map","--claims",p["claims"],"--evidence",p["evidence"],"--experiments",p["experiments"],"--resource-map",p["resource_map"],"--output",p["finding_map"]],force)
        self.stage("targeted literature context","OPTIONAL",[p["claims"],p["evidence"],p["text"],ROOT/"app/experimental_contrast.py",ROOT/"app/literature_context.py",ROOT/"app/literature_retrieval.py"],[p["claim_context"],p["retrieval_manifest"]],[py,"-m","app.literature_context","--claims",p["claims"],"--evidence",p["evidence"],"--full-text",p["text"],"--policy",self.a.literature_context,"--cache-dir",p["literature_cache"],"--manifest-output",p["retrieval_manifest"],"--output",p["claim_context"]],force or self.a.refresh_literature or self.old.get("literature_context_policy")!=self.a.literature_context,True)
        self.stage("query-readiness QC","CORE",[p["claims"],p["experiments"],p["finding_map"],p["resources"]],[p["readiness"]],[py,"-m","app.query_readiness","--claims",p["claims"],"--experiments",p["experiments"],"--finding-map",p["finding_map"],"--public-resources",p["resources"],"--evidence",p["evidence"],"--analysis-policy",self.a.analysis_policy,"--output",p["readiness"]],force)
        print(f"Independent analysis: {'SKIPPED — policy=off' if self.a.analysis_policy=='off' else 'No new modality runner added in this milestone; eligible existing results may be reused.'}")
        report_force=force or self.a.force_report or self.old.get("visual_policy")!=self.a.visual_policy
        quick_budget,deep_budget={"none":(1,1),"curated":(2,3),"full":(4,8)}[self.a.visual_policy]
        self.stage("Quick Review and Deep Review","CORE",[p["evidence"],p["finding_map"],p["context"],p["experiments"],p["readiness"],p["claim_context"],ROOT/"app/report_generator.py"],[p["quick"],p["deep"],p["qc"]],[py,"-m","app.report_generator","--evidence",p["evidence"],"--finding-map",p["finding_map"],"--experimental-context",p["context"],"--experiments",p["experiments"],"--claim-context",p["claim_context"],"--analysis-policy",self.a.analysis_policy,"--report-architecture","v4","--standard-output-names","--pdf-only","--presentation-mode","--demo-mode","--visual-policy",self.a.visual_policy,"--quick-max-visuals",quick_budget,"--deep-max-visuals",deep_budget],report_force or self.a.refresh_literature)
        if not self.a.dry_run:
            reports=p["quick"].parent
            for stale in (reports/f"quick_review_v4_{self.a.analysis_policy}.pdf",reports/f"quick_review_v4_{self.a.analysis_policy}.md",reports/f"deep_review_v4_{self.a.analysis_policy}.pdf",reports/f"deep_review_v4_{self.a.analysis_policy}.md",reports/"report_qc_v4.json"):
                if stale.is_file(): stale.unlink()
            self.save("completed_with_warnings" if self.warnings else "completed")
        return p

class HelpFormatter(argparse.RawDescriptionHelpFormatter,argparse.ArgumentDefaultsHelpFormatter):
    pass


def parser():
    description=("Process a scientific PDF through the resumable BUILD pipeline. BUILD creates structured "
                 "evidence and claim artifacts, can discover public data/code, can use eligible independent "
                 "analyses, optionally retrieves claim-level external literature context, and generates Quick "
                 "and Deep Review reports. Existing valid stage outputs are reused unless a refresh or force "
                 "option requests recomputation.")
    epilog="""Examples:
  Standard recommended run
    python scripts/generate_paper_reports.py paper.pdf \\
      --paper-id Smith2026 --analysis-policy selective \\
      --literature-context targeted --visual-policy curated

  No independent analysis
    python scripts/generate_paper_reports.py paper.pdf \\
      --paper-id Smith2026 --analysis-policy off

  Refresh literature context and dependent reports only
    python scripts/generate_paper_reports.py paper.pdf \\
      --paper-id Smith2026 --refresh-literature

  Regenerate reports from existing structured artifacts
    python scripts/generate_paper_reports.py paper.pdf \\
      --paper-id Smith2026 --force-report
"""
    p=argparse.ArgumentParser(description=description,epilog=epilog,formatter_class=HelpFormatter)
    io=p.add_argument_group("Input and output")
    io.add_argument("pdf",type=Path,help="Path to the scientific paper PDF to process.")
    io.add_argument("--paper-id",metavar="ID",help="Stable, short, filesystem-safe identifier for the paper output directory and artifacts (for example Choksi2024, KMT2D_CarlyG, or Smith2026). If omitted, BUILD uses the PDF filename stem, replaces runs of non-alphanumeric/underscore/hyphen characters with underscores, and strips leading/trailing underscores or hyphens.")
    io.add_argument("--output-root",type=Path,default=Path("outputs"),metavar="DIR",help="Root directory for BUILD outputs; each paper is written beneath DIR/<paper-id>/. Relative paths are resolved from the current working directory.")

    policies=p.add_argument_group("Analysis policies")
    policies.add_argument("--analysis-policy",choices=["off","selective","full"],default="off",help="Independent public-data analysis policy: off skips independent re-analysis but still runs parsing, evidence extraction, and reports; selective marks only supported, useful analyses for important claims as eligible and may reuse existing results; full marks every applicable supported analysis as eligible and may be more data/compute intensive. This entry point currently does not launch new modality-specific analysis runners. Default is off.")
    policies.add_argument("--literature-context",choices=["off","targeted","full","deep"],default="targeted",help="External claim-level literature policy: off skips retrieval; targeted (recommended/default) searches major or high-value claims with precision-focused context; full searches all eligible claims more broadly and may be slower or more verbose; deep is a backward-compatible alias for full (prefer full in new commands). Produces claim_context.json and literature_context/retrieval_manifest.json.")
    policies.add_argument("--visual-policy",choices=["none","curated","full"],default="curated",help="Report visual policy: none requests no extracted-paper figures in reports; curated (recommended/default) selects high-value figures/evidence regions and avoids duplication; full permits the broader available visual set for detailed inspection or debugging and may lengthen reports.")
    policies.add_argument("--paper-type",choices=["auto","basic_science","clinical_trial","bioinformatics","methods","review","observational","other"],default="auto",help="Paper classification used by evidence/review logic: auto infers the type (recommended); basic_science is a mechanistic laboratory study; clinical_trial is interventional; bioinformatics is computational/data-analysis centered; methods covers tools/platforms; review covers synthesis papers; observational covers non-interventional human/cohort studies; other is the fallback.")

    cache=p.add_argument_group("Refresh and cache control")
    cache.add_argument("--refresh-resources",action="store_true",help="Rerun public-resource discovery, resource inspection, claim-resource mapping, and download planning. This refreshes indexed public data/code metadata and leaves unrelated upstream stages cached where their inputs remain valid.")
    cache.add_argument("--refresh-literature",action="store_true",help="Rerun external claim-level literature retrieval, refresh claim_context.json and retrieval_manifest.json, and regenerate dependent Quick/Deep reports without forcing unrelated stages.")
    cache.add_argument("--force",action="store_true",help="Rerun every BUILD stage command regardless of valid stage outputs, including parsing, figures, evidence, claims, public-resource stages, literature context, QC, and reports. It does not delete or clear lower-level provider/download caches, so those caches may still be reused.")
    cache.add_argument("--force-report",action="store_true",help="Regenerate Quick and Deep Review reports from current structured artifacts without forcing upstream parsing, retrieval, resource, or analysis stages.")
    cache.add_argument("--dry-run",action="store_true",help="Resolve the paper ID and stage inputs, inspect existing outputs/input hashes, and print which stages would RUN or SKIP without executing stage commands or writing BUILD artifacts. The input PDF must still exist.")
    cache.add_argument("--skip-public-resources",action="store_true",help="Skip public data/code discovery and write empty public-resource and inventory artifacts. Resource-dependent mapping or independent validation will therefore have no discovered public resources; other BUILD stages continue.")

    models=p.add_argument_group("Models and reasoning (advanced)")
    models.add_argument("--figure-model",default="gpt-5.6-terra",metavar="MODEL",help="Model used for figure and visual interpretation. Most users should leave this unchanged.")
    models.add_argument("--evidence-model",default="gpt-5",metavar="MODEL",help="Model used for scientific evidence extraction and claim synthesis. Most users should leave this unchanged.")
    models.add_argument("--reasoning",choices=["none","low","medium","high","xhigh"],default="medium",help="Reasoning effort for model calls where supported: none is minimal/fastest; low is light; medium is balanced; high is deeper and slower/more expensive; xhigh is maximum effort and cost for difficult cases. Higher is not automatically better for every paper.")

    rendering=p.add_argument_group("Rendering and diagnostics (advanced)")
    rendering.add_argument("--dpi",type=int,default=150,metavar="N",help="DPI used for PDF page and figure extraction. Higher values can improve image detail but increase runtime, memory, and storage; most users should keep the default.")
    rendering.add_argument("--verbose",action="store_true",help="Compatibility/reserved diagnostics flag. Subprocess progress currently streams in both modes, so this flag does not otherwise change execution.")

    compatibility=p.add_argument_group("Compatibility aliases")
    compatibility.add_argument("--full-visuals",action="store_true",help="Backward-compatible alias for --visual-policy full. Prefer --visual-policy full in new commands.")
    compatibility.add_argument("--output-dir",type=Path,dest="output_root",help=argparse.SUPPRESS)
    return p
def main():
    load_dotenv(ROOT/".env"); a=parser().parse_args(); a.visual_policy="full" if a.full_visuals else a.visual_policy; a.literature_context="full" if a.literature_context=="deep" else a.literature_context; a.pdf=a.pdf.resolve(); a.output_root=a.output_root.resolve()
    if not a.pdf.is_file(): raise SystemExit(f"PDF not found: {a.pdf}")
    if not a.dry_run and not os.getenv("OPENAI_API_KEY") and (a.force or not valid(paths(a.output_root,safe_id(a.pdf,a.paper_id))["evidence"])): raise SystemExit("OPENAI_API_KEY is required for uncached evidence generation")
    result=Build(a.pdf,a).execute(); print(f"\nBUILD complete: {result['root']}\nQuick: {result['quick']}\nDeep: {result['deep']}")
if __name__=="__main__": main()
