#!/usr/bin/env python3
"""Run the offline deterministic QUERY regression and optional scale benchmark."""
from __future__ import annotations

import argparse,copy,json,sys,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))

from app.query.conversation import ConversationState,run_conversation_turn
from app.query.filters import apply_filters
from app.query.library import discover_library,load_paper_backend
from app.query.intent import parse_query_intent
from app.query.retrieval import retrieve
from app.query.grounding import record_supports_entity


def evaluate(case,turn,previous_turn=None):
    actual=set(turn["paper_ids"]); expected=set(case.get("expected_papers") or [])
    records=turn["records"]; record_papers={x["paper_id"] for x in records}
    answer=turn["answer"]["answer"].casefold()
    checks={
        "paper_scope":actual==expected,
        "forbidden_leakage":not (record_papers & set(case.get("forbidden_papers") or [])),
        "answerability":turn["answerability"]["status"]==case.get("expected_answerability"),
        "claim_recall":set(case.get("expected_claim_ids") or [])<=set(turn["claim_ids"]),
        "experiment_recall":set(case.get("expected_experiment_ids") or [])<=set(turn["experiment_ids"]),
        "required_concepts":all(x.casefold() in answer for x in case.get("required_concepts") or []),
        "forbidden_concepts":not any(x.casefold() in answer for x in case.get("forbidden_concepts") or []),
        "provenance":all((x.get("paper") in record_papers) for x in turn["answer"].get("provenance") or []),
        "unsupported_answer":not (case.get("expected_answerability")=="NOT_ANSWERABLE" and "cannot be answered" not in answer),
        "followup_reference":not case.get("requires_reference") or bool(turn["intent"].get("referenced_turn_id")),
        "followup_intent":not case.get("expected_query_type") or turn["query_type"]==case.get("expected_query_type"),
        "evidence_continuity":not case.get("requires_previous_claim_overlap") or bool(previous_turn and set(turn["claim_ids"]) & set(previous_turn["claim_ids"])),
        "record_types":not ({x["record_type"] for x in records}&set(case.get("forbidden_record_types") or [])) and set(case.get("required_record_types") or [])<={x["record_type"] for x in records},
        "entity_grounding":not case.get("expected_entity_status") or turn["intent"].get("entity_grounding_status")==case.get("expected_entity_status"),
        "unsupported_entity_substitution":not turn["intent"].get("entity_grounding_required") or not records or all(record_supports_entity(x,turn["intent"].get("target_entity")) for x in records),
        "zero_result":not case.get("expect_zero_records") or not records,
        "similarity_precision":case.get("category")!="similarity_followup" or turn["query_type"]!="similarity_followup" or (not records or all(x.get("similarity_rationale") for x in records)),
    }
    return checks


def run_cases(cases,category=None):
    library=discover_library(ROOT/"outputs"); backends=[load_paper_backend(x) for x in library]
    conversations={}; results=[]
    for case in cases:
        if category and case.get("category")!=category:continue
        cid=case.get("conversation_id") or case["id"]
        selected=case.get("ui_scope") or [x["paper_id"] for x in library]
        state=conversations.setdefault(cid,ConversationState(selected_paper_ids=selected))
        state.selected_paper_ids=selected
        previous_turn=state.turns[-1] if state.turns else None
        turn=run_conversation_turn(case["question"],state,library,backends)
        checks=evaluate(case,turn,previous_turn)
        results.append({"id":case["id"],"category":case.get("category"),"is_followup":bool(case.get("previous_turn_id")),"continuity_expected":bool(case.get("requires_previous_claim_overlap")),"entity_expected":bool(case.get("expected_entity_status")),"zero_expected":bool(case.get("expect_zero_records")),"similarity_expected":case.get("category")=="similarity_followup" and case.get("expected_query_type")=="similarity_followup","passed":all(checks.values()),"checks":checks,"actual_papers":turn["paper_ids"],"actual_answerability":turn["answerability"]["status"]})
    return results


def scale_test(size):
    start=time.perf_counter(); base=discover_library(ROOT/"outputs"); base_backends=[load_paper_backend(x) for x in base]
    library=[]; backends=[]
    for n in range(size):
        source=base[n%len(base)]; item=copy.deepcopy(source); pid=f"SCALE_{n:04d}"; item["paper_id"]=pid; item["aliases"]=[pid]; library.append(item)
        backend=copy.deepcopy(base_backends[n%len(base_backends)]); backend["paper_id"]=pid; backend["paper_index"]["paper_id"]=pid; backends.append(backend)
    load_seconds=time.perf_counter()-start
    start=time.perf_counter(); apply_filters(library,{"species":["Homo sapiens"]}); filter_seconds=time.perf_counter()-start
    intent=parse_query_intent("Which papers contain single-cell RNA sequencing?",library); intent.paper_scope=[x["paper_id"] for x in library]
    start=time.perf_counter(); retrieve("Which papers contain single-cell RNA sequencing?",backends,intent=intent); retrieval_seconds=time.perf_counter()-start
    return {"papers":size,"load_seconds":load_seconds,"filter_seconds":filter_seconds,"retrieval_seconds":retrieval_seconds}


def metrics(results):
    def rate(key):return sum(x["checks"][key] for x in results)/len(results) if results else 0
    followups=[x for x in results if x["is_followup"]]; continuity=[x for x in results if x["continuity_expected"]]; conversations=[x for x in results if x["category"] in {"conversation","similarity_followup"}]; entities=[x for x in results if x["entity_expected"]]; zeros=[x for x in results if x["zero_expected"]]; similarities=[x for x in results if x["similarity_expected"]]
    return {"tests":len(results),"passed":sum(x["passed"] for x in results),"paper_scope_accuracy":rate("paper_scope"),"answerability_accuracy":rate("answerability"),"forbidden_paper_leakage_rate":1-rate("forbidden_leakage"),"claim_retrieval_recall":rate("claim_recall"),"experiment_retrieval_recall":rate("experiment_recall"),"provenance_accuracy":rate("provenance"),"unsupported_answer_rate":1-rate("unsupported_answer"),"conversation_scope_accuracy":sum(x["checks"]["paper_scope"] for x in conversations)/max(1,len(conversations)),"followup_reference_accuracy":sum(x["checks"]["followup_reference"] for x in followups)/max(1,len(followups)),"followup_intent_accuracy":sum(x["checks"]["followup_intent"] for x in followups)/max(1,len(followups)),"evidence_continuity_accuracy":sum(x["checks"]["evidence_continuity"] for x in continuity)/max(1,len(continuity)),"conversation_paper_leakage_rate":1-sum(x["checks"]["forbidden_leakage"] for x in conversations)/max(1,len(conversations)),"entity_grounding_accuracy":sum(x["checks"]["entity_grounding"] for x in entities)/max(1,len(entities)),"unsupported_entity_substitution_rate":1-sum(x["checks"]["unsupported_entity_substitution"] for x in entities)/max(1,len(entities)),"similarity_precision":sum(x["checks"]["similarity_precision"] for x in similarities)/max(1,len(similarities)),"zero_result_accuracy":sum(x["checks"]["zero_result"] for x in zeros)/max(1,len(zeros)),"cross_paper_retrieval_accuracy":sum(x["checks"]["paper_scope"] for x in results if x["category"] in {"comparison","cross_paper_filtering"})/max(1,sum(x["category"] in {"comparison","cross_paper_filtering"} for x in results))}


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--category"); parser.add_argument("--scale",type=int,action="append"); args=parser.parse_args()
    cases=json.loads((ROOT/"tests/query_benchmark.json").read_text())
    results=run_cases(cases,args.category); report={"metrics":metrics(results),"failures":[x["id"] for x in results if not x["passed"]],"results":results,"scale":[]}
    for size in args.scale or []:report["scale"].append(scale_test(size))
    output=ROOT/"outputs/query_benchmark/report.json"; output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(report,indent=2)+"\n")
    m=report["metrics"]; print("QUERY BENCHMARK"); print(f"Tests: {m['tests']} ({m['passed']} passed)")
    for label,key in (("Paper scope accuracy","paper_scope_accuracy"),("Answerability accuracy","answerability_accuracy"),("Forbidden-paper leakage","forbidden_paper_leakage_rate"),("Provenance accuracy","provenance_accuracy"),("Conversation scope accuracy","conversation_scope_accuracy"),("Follow-up reference accuracy","followup_reference_accuracy"),("Follow-up intent accuracy","followup_intent_accuracy"),("Evidence continuity accuracy","evidence_continuity_accuracy"),("Conversation paper leakage","conversation_paper_leakage_rate"),("Entity grounding accuracy","entity_grounding_accuracy"),("Unsupported entity substitution","unsupported_entity_substitution_rate"),("Similarity precision","similarity_precision"),("Zero-result accuracy","zero_result_accuracy"),("Cross-paper retrieval accuracy","cross_paper_retrieval_accuracy")):print(f"{label+':':34} {m[key]:.1%}")
    print("Failures:",", ".join(report["failures"]) or "none"); print("Report:",output)
    raise SystemExit(bool(report["failures"]))

if __name__=="__main__":main()
