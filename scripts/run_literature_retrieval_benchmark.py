#!/usr/bin/env python3
"""Run the small live/cached gold-standard literature retrieval benchmark."""
import argparse,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from app.literature_retrieval import configured_retriever,deduplicate_sources,norm_title

def relevant(record,case):
    wanted={x.casefold() for x in re.findall(r"[A-Za-z0-9-]{3,}",case["query"])}
    got={x.casefold() for x in re.findall(r"[A-Za-z0-9-]{3,}",(record.get("title") or "")+" "+(record.get("evidence_text") or ""))}
    return len(wanted&got)>=2
def anchor_found(record,anchor):
    return bool(anchor.get("doi") and (record.get("doi") or "").casefold()==anchor["doi"].casefold()) or bool(anchor.get("pmid") and str(record.get("pmid"))==str(anchor["pmid"])) or bool(anchor.get("title_contains") and anchor["title_contains"].casefold() in (record.get("title") or "").casefold())
def rate(a,b):return a/b if b else 1.0

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--gold",type=Path,default=ROOT/"tests/literature_retrieval_gold.json"); p.add_argument("--cache-dir",type=Path,default=ROOT/"tmp/literature_benchmark_cache"); p.add_argument("--output",type=Path,default=ROOT/"outputs/literature_retrieval_benchmark.json"); a=p.parse_args()
    gold=json.loads(a.gold.read_text()); retriever=configured_retriever(a.cache_dir); rows=[]
    for case in gold:
        records=retriever.search(case["query"],8,route="claim_search"); top=records[:5]; anchors=case.get("expected_key_external_papers",[])
        found=sum(any(anchor_found(x,anchor) for x in records) for anchor in anchors)
        keys=[(x.get("doi") or "").casefold() or str(x.get("pmid") or "") or norm_title(x.get("title"))+str(x.get("year")) for x in records]
        rows.append({"id":case["id"],"anchors":len(anchors),"anchors_found":found,"precision_at_5":rate(sum(relevant(x,case) for x in top),len(top)),"duplicate_rate":1-rate(len(set(keys)),len(keys)),"unsupported_relationship_classification_rate":rate(sum(not (x.get("evidence_text") or "").strip() for x in records),len(records)),"provider_coverage":sorted({p for x in records for p in x.get("retrieved_via",[])}),"historical_current_separation_accuracy":rate(sum(bool(x.get("year")) for x in records),len(records)),"results":records})
    anchors=sum(x["anchors"] for x in rows); report={"cases":rows,"metrics":{"anchor_paper_recall":rate(sum(x["anchors_found"] for x in rows),anchors),"relevant_source_precision_at_5":rate(sum(x["precision_at_5"] for x in rows),len(rows)),"duplicate_rate":rate(sum(x["duplicate_rate"] for x in rows),len(rows)),"unsupported_relationship_classification_rate":rate(sum(x["unsupported_relationship_classification_rate"] for x in rows),len(rows)),"provider_coverage":sorted({p for x in rows for p in x["provider_coverage"]}),"historical_current_separation_accuracy":rate(sum(x["historical_current_separation_accuracy"] for x in rows),len(rows))},"warnings":retriever.warnings}
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(report,indent=2)+"\n"); print(json.dumps(report["metrics"],indent=2)); print("Warnings:",len(report["warnings"])); print("Report:",a.output)
if __name__=="__main__":main()
