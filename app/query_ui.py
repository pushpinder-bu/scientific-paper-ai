"""Scientific Paper AI QUERY v0.1 local Streamlit application."""
from pathlib import Path
import os
import streamlit as st

# Every other entry point in this project (app/main.py, app/llm.py, ...)
# loads .env before reading OPENAI_API_KEY; this one didn't, so the
# "Use configured LLM synthesis" toggle below stayed permanently disabled
# even with a valid key in .env, because os.getenv("OPENAI_API_KEY") never
# saw it in Streamlit's process environment.
from dotenv import load_dotenv
load_dotenv()

from app.query.answer import deterministic_answer,llm_answer
from app.query.capabilities import assess_answerability,available_evidence_labels,finalize_answerability
from app.query.conversation import ConversationState,run_conversation_turn
from app.query.evidence_graph import provenance_label
from app.query.filters import FILTER_FIELDS,apply_filters,filter_options
from app.query.intent import effective_paper_scope,parse_query_intent
from app.query.library import discover_library,load_paper_backend
from app.query.retrieval import records_from_backend,retrieve

ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Scientific Paper AI — QUERY",layout="wide")
st.title("Scientific Paper AI — QUERY v0.2")
st.caption("Local exploration of structured BUILD evidence. QUERY does not run independent biological analysis.")

library=discover_library(ROOT/"outputs")
if not library:
    st.error("No paper_index.json files found. Run: python scripts/generate_paper_index.py --all")
    st.stop()

labels={x["paper_id"]:f"{x.get('display_name') or x['paper_id']} — {x.get('title') or 'Title unavailable'}" for x in library}
st.session_state.setdefault("query_conversation",ConversationState(selected_paper_ids=[x["paper_id"] for x in library]))
conversation=st.session_state.query_conversation
with st.sidebar:
    st.header("Paper library")
    selected_ids=st.multiselect("Papers",list(labels),default=list(labels),format_func=lambda x:labels[x])
    conversation.selected_paper_ids=selected_ids
    selected_indexes=[x for x in library if x["paper_id"] in selected_ids]
    for paper in selected_indexes:
        status="Query-ready" if paper.get("query_ready") else "QC warning"
        st.markdown(f"**{paper.get('first_author') or 'Unknown author'} et al.**")
        st.caption(f"{paper.get('journal') or 'Journal unavailable'} · {paper.get('year') or 'Year unavailable'} · {status}\n\n{paper.get('title') or 'Title unavailable'}")
    options=filter_options(library,selected_ids)
    st.header("Filters")
    active_filters={}
    for field in FILTER_FIELDS:
        chosen=st.multiselect(field.replace("_"," ").capitalize(),options[field],key=f"filter_{field}")
        if chosen: active_filters[field]=chosen
    if st.button("Clear all filters",icon=":material/filter_alt_off:"):
        for field in FILTER_FIELDS: st.session_state.pop(f"filter_{field}",None)
        st.rerun()
    with st.container(horizontal=True):
        if st.button("New conversation",icon=":material/add_comment:"):
            st.session_state.query_conversation=ConversationState(selected_paper_ids=selected_ids); st.rerun()
        if st.button("Clear scientific scope",icon=":material/restart_alt:"):
            conversation.clear_scope(); st.rerun()

filtered_indexes=apply_filters(selected_indexes,active_filters)
backends=[load_paper_backend(x) for x in filtered_indexes]
if any(not x.get("query_ready") for x in selected_indexes):
    st.warning("One or more selected papers did not pass query-readiness QC. Browsing is allowed, but relationships may be incomplete.")

active_summary=[f"Selected papers: {len(filtered_indexes)}",f"Species: {', '.join(active_filters.get('species',[])) or 'All'}",f"Assay: {', '.join(active_filters.get('assays',[])) or 'All'}",f"Model: {', '.join(active_filters.get('biological_models_or_systems',[])) or 'All'}"]
st.info(" · ".join(active_summary),icon=":material/filter_alt:")

chat,explore,details,overview=st.tabs(["Chat","Explore","Paper Details","Library Overview"])

def show_record(record):
    label=f"{record.get('paper_id')} · {record.get('record_id')} · {record.get('title') or record.get('record_type')}"
    with st.expander(label):
        hidden={"content","retrieval_score","matched_keywords","paper_dir","index_path"}
        for key,value in record.items():
            if key in hidden or value in (None,"",[],{}): continue
            st.markdown(f"**{key.replace('_',' ').title()}:**")
            st.write(value)

with explore:
    record_kind=st.radio("Browse",["Experiments","Claims","External Evidence"],horizontal=True)
    kind_key={"Experiments":"experiment","Claims":"claim","External Evidence":"external_evidence"}[record_kind]
    records=[r for b in backends for r in records_from_backend(b) if r["record_type"]==kind_key]
    records=apply_filters(records,active_filters)
    if record_kind=="Experiments":
        rows=[{"Paper":r["paper_id"],"Experiment":r.get("experiment_id"),"Purpose":r.get("purpose"),"Model/System":", ".join(r.get("model_system",[])),"Factor":", ".join(r.get("experimental_factors",[])),"Groups":", ".join(r.get("groups",[])),"Assays":", ".join(r.get("assays",[])),"Readouts":", ".join(r.get("readouts",[])),"Associated Claims":", ".join(r.get("associated_claims",[]))} for r in records]
    elif record_kind=="Claims":
        rows=[{"Paper":r["paper_id"],"Claim":r.get("claim_id"),"Text":r.get("title"),"Importance":r.get("importance"),"Evidence Strength":r.get("evidence_strength"),"Associated Experiments":", ".join(r.get("associated_experiments",[])),"Figure/Source":", ".join(r.get("figure_or_source",[]))} for r in records]
    else:
        # One row per retained external source (BUILD's claim_context.json,
        # app/literature_context.py) -- the same historical/subsequent
        # literature the generated report's "Context Within the Field"
        # section draws on, now browseable directly in QUERY.
        rows=[{"Paper":r["paper_id"],"Claim":r.get("claim_id"),"Citation":r.get("citation_label"),"Year":r.get("year"),"Temporal":r.get("temporal_relationship"),"Relationship":r.get("relationship_class"),"DOI":r.get("doi"),"Summary":r.get("relevant_excerpt_or_summary")} for r in records]
    st.dataframe(rows,width="stretch",hide_index=True)
    for record in records: show_record(record)

with chat:
    use_llm=st.toggle("Use configured LLM synthesis",value=False,disabled=not bool(os.getenv("OPENAI_API_KEY")))
    for turn in conversation.turns:
        with st.chat_message("user"):st.write(turn["question"])
        with st.chat_message("assistant"):
            st.write(turn["answer"]["answer"])
            mode=turn["answer"].get("mode","deterministic")
            fallback=turn["answer"].get("llm_fallback_reason")
            mode_label="\U0001f916 LLM-synthesized" if mode=="llm" else "\U0001f4cb Template"+(f" (LLM skipped: {fallback})" if fallback else "")
            st.caption(turn["answerability"]["status"].replace("_"," ")+" · "+mode_label)
            with st.expander("How this was scoped",icon=":material/troubleshoot:"):
                # Surfaces exactly the internal state that otherwise takes a
                # round trip to diagnose (scope_source, resolved entity,
                # grounding status, ...) -- lets an odd-looking answer be
                # checked in one glance instead of guessed at.
                intent_dict=turn.get("intent",{})
                st.write(f"- **Scope source:** `{intent_dict.get('scope_source')}`")
                st.write(f"- **Papers searched:** {', '.join(intent_dict.get('paper_scope') or []) or '(none)'}")
                if intent_dict.get("target_entity"):
                    st.write(f"- **Target entity:** {intent_dict['target_entity']} ({intent_dict.get('entity_type') or 'type unknown'})")
                    st.write(f"- **Entity grounding status:** `{intent_dict.get('entity_grounding_status')}`")
                st.write(f"- **Query type:** `{intent_dict.get('query_type')}`")
                st.write(f"- **Papers answer drew from:** {', '.join(turn.get('paper_ids') or []) or '(none)'}")
            with st.expander("Supporting evidence",icon=":material/source:"):
                if turn["answer"].get("provenance"):
                    for item in turn["answer"]["provenance"]:st.write("- "+provenance_label(item))
                else:st.write(turn["answerability"]["reason"])
    if question:=st.chat_input("Ask about the selected scientific evidence",submit_mode="disable"):
        conversation.active_filters=active_filters
        run_conversation_turn(question,conversation,library,[load_paper_backend(x) for x in library],use_llm=use_llm)
        st.rerun()

with details:
    chosen=st.selectbox("Paper",[x["paper_id"] for x in filtered_indexes],format_func=lambda x:labels[x]) if filtered_indexes else None
    if chosen:
        index=next(x for x in library if x["paper_id"]==chosen)
        st.json({k:v for k,v in index.items() if k not in {"paper_dir","index_path"}})
        readiness=load_paper_backend(index).get("query_readiness",{})
        if not readiness.get("ready_for_query"): st.warning("This paper is browseable but is not Query-ready.")
        st.subheader("Query-readiness checks"); st.json(readiness.get("checks",{}))

with overview:
    st.subheader("Library overview")
    species_groups={}
    study_groups={}
    for paper in library:
        species_label=" + ".join(paper.get("species") or ["Not indexed"])
        species_groups[species_label]=species_groups.get(species_label,0)+1
        study_label=(paper.get("paper_type") or "Not indexed").replace("_"," ")
        study_groups[study_label]=study_groups.get(study_label,0)+1
    left,right=st.columns(2)
    with left:
        st.markdown("**Species summary**")
        st.dataframe([{"Species":name,"Papers":count} for name,count in sorted(species_groups.items())],hide_index=True,width="stretch")
    with right:
        st.markdown("**Study-type summary**")
        st.dataframe([{"Study type":name,"Papers":count} for name,count in sorted(study_groups.items())],hide_index=True,width="stretch")
    overview_species=st.multiselect("Filter overview by species",filter_options(library)["species"],key="overview_species")
    overview_papers=apply_filters(library,{"species":overview_species} if overview_species else {})
    rows=[]
    for paper in overview_papers:
        rows.append({
            "Paper":paper.get("title") or paper["paper_id"],"Year":paper.get("year"),"Paper type":(paper.get("paper_type") or "—").replace("_"," "),
            "Species":"; ".join(paper.get("species") or []) or "—","Biological model/system":"; ".join(paper.get("biological_models_or_systems") or []) or "—",
            "Cell types":"; ".join(paper.get("cell_types") or []) or "—","Tissues":"; ".join(paper.get("tissues") or []) or "—","Main assays":"; ".join(paper.get("assays") or []) or "—",
            "Claims":paper.get("claim_count",0),"Experiments":paper.get("experiment_count",0),"Query ready":"Yes" if paper.get("query_ready") else "No",
            "Public data":"Yes" if paper.get("public_data_available") else "No","Independent analysis":"Yes" if paper.get("independent_analysis_available") else "No",
        })
    st.dataframe(rows,hide_index=True,width="stretch")
