"""Evidence-grounded deterministic and optional LLM answers."""
from __future__ import annotations
import json,os
from .evidence_graph import provenance, provenance_label

def _answerability_value(answerability,key,default=None):
    if answerability is None:return default
    if isinstance(answerability,dict):return answerability.get(key,default)
    return getattr(answerability,key,default)

def deterministic_answer(question,records,intent=None,answerability=None):
    status=_answerability_value(answerability,"status")
    reason=_answerability_value(answerability,"reason")
    if status=="NOT_ANSWERABLE": return {"answer":f"This cannot be answered from the currently indexed evidence. {reason}","provenance":[],"answerability":status,"mode":"deterministic"}
    if status=="REQUIRES_ADDITIONAL_ANALYSIS": return {"answer":f"The indexed evidence does not contain this result directly. {reason} QUERY does not run that analysis automatically.","provenance":[],"answerability":status,"mode":"deterministic"}
    if not records:return {"answer":"Not available in the selected structured BUILD evidence.","provenance":[],"mode":"deterministic"}
    by_paper={}
    for record in records: by_paper.setdefault(record.get("paper_display_name") or record.get("paper_id"),[]).append(record)
    lines=[]
    for paper,items in by_paper.items():
        # A literature-evidence answer's whole point is enumerating the
        # external papers found, so it needs a longer list than the 4-item
        # cap other record types use for a readable prose summary.
        top=items[:10] if items and items[0].get("record_type")=="external_evidence" else items[:4]
        summaries=[]
        for item in top:
            if item["record_type"]=="experiment":
                detail=f"{item.get('experiment_id')}: {item.get('title') or item.get('purpose')}"
                # Surface the specific fields a methodology question
                # ("what controls", "what workflow/protocol") is actually
                # asking about -- the record carries this data (see
                # app/query/retrieval.py's records_from_backend), but
                # without printing it here the answer named the right
                # experiments while omitting the one detail the question
                # asked for.
                if item.get("controls"):detail+=" Controls: "+", ".join(item["controls"])+"."
                if item.get("protocols"):detail+=" Protocols: "+", ".join(item["protocols"])+"."
                # Same gap as controls/protocols above: replicate_structure
                # and sample_size_or_sequencing_depth (app/query/retrieval.py,
                # app/experiment_schema.py) are indexed per experiment --
                # sometimes with the paper's own literal reported count, e.g.
                # "9,604 cells per genotype retained after QC" -- but a
                # "how many samples were sequenced" question got only a
                # snippet list with the one number it actually needed
                # silently dropped.
                sample_size=item.get("sample_size_or_sequencing_depth")
                if sample_size:detail+=" Samples/sequencing: "+str(sample_size)+"."
                replicates=item.get("replicate_structure") or {}
                bio,tech,unit=replicates.get("biological"),replicates.get("technical"),replicates.get("unit_of_inference")
                if bio or tech:
                    parts=[]
                    if bio:parts.append(f"{bio} biological")
                    if tech:parts.append(f"{tech} technical")
                    detail+=" Replicates: "+" and ".join(parts)+((" ("+unit+")") if unit else "")+"."
                summaries.append(detail)
            elif item["record_type"]=="claim":
                reported=[x.get("result") for x in item.get("supporting_evidence",[]) if x.get("result")]
                summaries.append(f"{item.get('claim_id')}: {item.get('title')}"+(f" Reported result: {reported[0]}" if reported else ""))
            elif item["record_type"]=="external_evidence":
                direction=(item.get("temporal_relationship") or "").replace("_"," ").lower() or "undated"
                relation=(item.get("relationship_class") or "").replace("_"," ").lower()
                tag=", ".join(x for x in (direction,relation) if x)
                summary=item.get("relevant_excerpt_or_summary") or item.get("title") or ""
                citation=item.get("citation_label") or "Unknown source"
                line=f"{citation} [{tag}] (claim {item.get('claim_id')}): {summary}".rstrip()
                if item.get("doi"):line+=f" doi:{item['doi']}"
                summaries.append(line)
            elif item["record_type"]=="analysis_result": summaries.append(f"independent analysis: {item.get('title')} — {item.get('content')}")
            elif item["record_type"]=="limitation": summaries.append(str(item.get("content")))
            elif item["record_type"]=="method":
                # Paper-level workflow/controls/experimental-design data
                # (see records_from_backend) -- print the actual content
                # instead of falling through to the generic "title only"
                # branch below, which used to show just "Methods, workflow,
                # and controls" with none of the substance a methodology
                # question was actually asking for.
                parts=[]
                if item.get("workflow_steps"):
                    steps="; ".join(f"{s.get('step')}. {s.get('label')}: {s.get('description')}" for s in item["workflow_steps"] if isinstance(s,dict))
                    if steps:parts.append("Workflow: "+steps)
                if item.get("paper_level_controls"):
                    controls="; ".join(f"{c.get('control')} ({c.get('purpose')})" for c in item["paper_level_controls"] if isinstance(c,dict))
                    if controls:parts.append("Controls: "+controls)
                if item.get("experimental_design"):
                    parts.append("Design: "+"; ".join(str(x) for x in item["experimental_design"]))
                if item.get("methods"):
                    parts.append("Methods: "+"; ".join(f"{m.get('method')} ({m.get('purpose')})" if isinstance(m,dict) else str(m) for m in item["methods"]))
                summaries.append(" ".join(parts) if parts else "Methods indexed.")
            elif item["record_type"]=="resource": summaries.append(f"public {item.get('resource_class')}: {item.get('title')}")
            elif item["record_type"]=="paper" and item.get("public_data_available"): summaries.append(f"{item.get('title') or 'paper'} — public data are indexed")
            else: summaries.append(item.get("title") or "paper record")
            if item.get("similarity_rationale"):summaries[-1]+=" Similarity: "+item["similarity_rationale"]
        is_external_evidence_group=items and items[0].get("record_type")=="external_evidence"
        label=f"External literature engaging with {paper}'s claims" if is_external_evidence_group else paper
        lines.append(f"{label}: " + "; ".join(summaries))
    if records and all(x.get("record_type")=="external_evidence" for x in records):
        supporting_n=sum(1 for x in records if x.get("relationship_class") in {"DIRECT_SUPPORTING","RELATED_SUPPORTING"})
        contrasting_n=sum(1 for x in records if x.get("relationship_class") in {"DIRECT_CONTRASTING","RELATED_CONTRASTING"})
        subsequent_n=sum(1 for x in records if x.get("temporal_relationship")=="SUBSEQUENT")
        historical_n=sum(1 for x in records if x.get("temporal_relationship")=="HISTORICAL")
        literature_note=f" Found {len(records)} external source(s): {subsequent_n} published after this study, {historical_n} published before it ({supporting_n} supporting, {contrasting_n} contrasting)."
        caveat=(f"Partial answer: {reason} " if status=="PARTIALLY_ANSWERABLE" and reason else "")
        return {"answer":caveat+"\n".join(lines)+literature_note,"provenance":[provenance(x) for x in records],"answerability":status or "ANSWERABLE","mode":"deterministic"}
    independent=[x for x in records if str(x.get("independent_validation_status","")).upper() not in {"","NOT TESTED","NOT REQUESTED"}]
    available=sorted({x.get("paper_id") for x in records if x.get("independent_analysis_available")})
    if independent: note=" Independent analysis shows: " + "; ".join(f"{x.get('paper_id')} {x.get('claim_id')}: {x.get('independent_validation_status')}" for x in independent)
    elif available: note=" Independent analysis is available for " + ", ".join(available) + ", but no claim-level result was retrieved for this question."
    else: note=" Independent analysis: not available or not tested for these retrieved records."
    caveat=(f"Partial answer: {reason} " if status=="PARTIALLY_ANSWERABLE" and reason else "")
    if any(x.get("record_type")=="limitation" for x in records):caveat+="Indexed limitations: "
    return {"answer":caveat+"Paper reports: " + "\n".join(lines) + note,"provenance":[provenance(x) for x in records],"answerability":status or "ANSWERABLE","mode":"deterministic"}

def llm_answer(question,records,intent=None,answerability=None,model="gpt-5",client=None):
    """Like deterministic_answer, but composed by an LLM into flowing prose
    from the exact same gated/retrieved evidence. Falls back to
    deterministic_answer (tagging *why*, via llm_fallback_reason) rather
    than silently producing a different-looking answer with no
    explanation -- this surfaced a real point of confusion: with nothing
    distinguishing an LLM-composed answer from a template one in the
    returned data, there was no way to tell, after the fact, whether a
    given turn actually used LLM synthesis or silently fell back (e.g.
    because the toggle read as off for that specific turn, or the API key
    wasn't visible in that process)."""
    status=_answerability_value(answerability,"status")
    if status in {"NOT_ANSWERABLE","REQUIRES_ADDITIONAL_ANALYSIS"} or not records:
        result=deterministic_answer(question,records,intent,answerability)
        result["llm_fallback_reason"]="not_answerable_or_no_records"
        return result
    if client is None:
        if not os.getenv("OPENAI_API_KEY"):
            result=deterministic_answer(question,records)
            result["llm_fallback_reason"]="missing_openai_api_key"
            return result
        from openai import OpenAI
        client=OpenAI()
    compact=[{k:r.get(k) for k in ("paper_id","record_type","claim_id","experiment_id","title","purpose","content","controls","protocols","groups","readouts","model_system","figure_or_source","independent_validation_status")} for r in records]
    prompt="""Answer only the user's question from the supplied structured evidence. Respect the parsed paper scope. Do not summarize unrelated papers, substitute a related result for a missing requested result, infer gene-level results from clinical outcomes, or add outside facts. If evidence is insufficient, state that explicitly. Separate paper-reported evidence from independent analysis when both are present. Be concise.\nQuestion: """+question+"\nQueryIntent:\n"+json.dumps(intent.to_dict() if hasattr(intent,"to_dict") else intent or {},ensure_ascii=False)+"\nAnswerability:\n"+json.dumps(answerability.to_dict() if hasattr(answerability,"to_dict") else answerability or {},ensure_ascii=False)+"\nSelected evidence:\n"+json.dumps(compact,ensure_ascii=False)
    response=client.responses.create(model=model,input=prompt)
    return {"answer":response.output_text,"provenance":[provenance(x) for x in records],"answerability":status or "ANSWERABLE","mode":"llm"}

def formatted_provenance(records): return [provenance_label(provenance(x)) for x in records]
