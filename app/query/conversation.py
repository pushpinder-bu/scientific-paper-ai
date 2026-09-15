"""Deterministic multi-turn state and evidence re-retrieval for QUERY v0.2."""
from __future__ import annotations

from dataclasses import asdict,dataclass,field
import re
import uuid

from .answer import deterministic_answer,llm_answer
from .capabilities import assess_answerability,finalize_answerability,perturbation_present
from .filters import apply_filters
from .intent import MEASUREMENT_CAPABILITY_ONTOLOGY,parse_query_intent
from .retrieval import retrieve,searchable_records
from .grounding import finding_context,ground_entity,similar_relationship_records
from .capabilities import Answerability


@dataclass
class ConversationState:
    conversation_id: str = field(default_factory=lambda:str(uuid.uuid4()))
    selected_paper_ids: list[str] = field(default_factory=list)
    active_paper_scope: list[str] = field(default_factory=list)
    active_entities: list[str] = field(default_factory=list)
    active_experiments: list[str] = field(default_factory=list)
    active_claims: list[str] = field(default_factory=list)
    active_filters: dict = field(default_factory=dict)
    previous_result_papers: list[str] = field(default_factory=list)
    previous_result_claims: list[str] = field(default_factory=list)
    previous_result_experiments: list[str] = field(default_factory=list)
    turns: list[dict] = field(default_factory=list)
    active_finding_context: dict = field(default_factory=dict)

    def to_dict(self):return asdict(self)

    def clear_scope(self):
        self.active_paper_scope=[]; self.active_entities=[]; self.active_experiments=[]; self.active_claims=[]
        self.previous_result_papers=[]; self.previous_result_claims=[]; self.previous_result_experiments=[]
        self.active_finding_context={}


def _unique(values):return list(dict.fromkeys(x for x in values if x))


def _followup_scope(question,state,library,intent=None):
    q=question.casefold(); previous=state.previous_result_papers
    if re.search(r"\bonly\s+(?:the\s+)?(human|mouse)\s+(studies|papers|ones)\b",q) and previous:return previous,"previous_results_filter"
    if re.search(r"\b(first one|first paper|first study)\b",q):return previous[:1],"previous_first"
    if re.search(r"\b(first two|first 2)\b",q):return previous[:2],"previous_first_two"
    if re.search(r"\b(that|this|it|those|these|them|the finding|the result|that result|that conclusion|those results|the studies|the papers|of them|their|they)\b",q) and previous:return previous,"previous_results"
    if "clinical study" in q and previous:
        clinical=[x["paper_id"] for x in library if x["paper_id"] in previous and x.get("publication_type")=="clinical_trial"]
        return clinical,"previous_clinical"
    # "Which paper(s)/study/studies ..." is a request to search across the
    # whole library, not a continuation of whatever paper a prior turn
    # happened to land on. Without this, a standalone question like "Which
    # paper talks about lung development?" asked right after an unrelated
    # single-paper entity question silently inherited that paper's narrow
    # scope via the active_conversation fallback below -- searching only
    # one irrelevant paper and never finding an answer that was actually in
    # the library, without any indication the question had been mis-scoped.
    if re.search(r"\b(?:which|what)\s+(papers?|studies|study)\b",q):
        return state.selected_paper_ids,"library_wide_search"
    # A standalone question that resolves its own target entity (via a
    # phrase pattern or the library's entity_vocabulary -- see
    # app.query.intent.parse_query_intent) is a fresh, self-contained
    # topic, not a continuation of whatever paper a *different* prior
    # question happened to land on. Explicit reference words ("that",
    # "those", "which paper", ...) are checked above and still win, so a
    # genuine follow-up about the same topic is unaffected.
    if intent is not None and intent.entity_grounding_required and intent.target_entity:
        return state.selected_paper_ids,"new_entity_question"
    # Default posture: search the full selected library, not whatever
    # paper the previous, possibly unrelated question happened to land on.
    # A real bug motivated this: "What are different types of cells in
    # lung?" asked right after an unrelated single-paper question (no gene
    # name, no reference word -- nothing to anchor it) silently inherited
    # that paper's narrow scope via an "active_conversation" fallback that
    # used to sit here, returning only that one paper's evidence as if it
    # were a complete answer. Every genuine continuation signal (a
    # pronoun, "first one", "which paper", a same-question entity match)
    # is already handled above and returns before reaching here, so this
    # is reached only when the question gives no reason at all to narrow
    # -- and in that case, full-library search is the safer default. A
    # real multi-turn drill-down that wants to stay narrow without
    # re-naming the paper each time should say "that"/"it"/"those".
    return state.selected_paper_ids,"ui_selection"


def resolve_conversation_intent(question,state,library):
    intent=parse_query_intent(question,library)
    selected=state.selected_paper_ids or [x["paper_id"] for x in library]
    if intent.paper_scope:
        requested=list(intent.paper_scope); intent.paper_scope=[x for x in selected if x in requested]
        intent.scope_source="explicit_current_question"
    else:
        intent.paper_scope,intent.scope_source=_followup_scope(question,state,library,intent)
        intent.paper_scope=[x for x in intent.paper_scope if x in selected]
    # intent.cross_paper is set inside parse_query_intent from the current
    # question's OWN text/paper mentions alone -- it has no way to see that
    # _followup_scope just carried forward a multi-paper scope from a
    # previous turn (e.g. "Which of those used single-cell data?" naming no
    # paper itself, resolved against 3 papers narrowed by an earlier turn).
    # retrieve() (app/query/retrieval.py) uses cross_paper to decide whether
    # to balance its result budget across papers instead of letting
    # whichever paper scores highest fill the whole budget -- without this,
    # a real match in a second qualifying paper (e.g. Kang2025's scRNA-seq
    # experiments) could be silently crowded out by a first paper's many
    # strong matches (e.g. KMT2D_CarlyG's own single-cell profiling work),
    # even though the question is unambiguously asking about all of them.
    if len(intent.paper_scope)>1: intent.cross_paper=True
    q=question.casefold()
    filters=dict(state.active_filters)
    if re.search(r"\b(?:only\s+(?:the\s+)?)?human (studies|papers|ones)\b",q):filters["species"]=["Homo sapiens"]
    if re.search(r"\b(?:only\s+(?:the\s+)?)?mouse (studies|papers|ones)\b",q):filters["species"]=["Mus musculus"]
    reference_patterns=("that conclusion","that result","those results","the finding","those papers","those studies","the first one","the second one","the first two","this","that","it","they","them","their")
    intent.conversation_reference=next((x for x in reference_patterns if re.search(rf"\b{re.escape(x)}\b",q)),None)
    prior=state.turns[-1].get("intent",{}) if state.turns else {}
    if intent.conversation_reference and state.turns:
        intent.referenced_turn_id=state.turns[-1]["turn_id"]
    if intent.scope_source!="explicit_current_question" and intent.conversation_reference and not intent.biological_entities:
        intent.requested_perturbation=prior.get("requested_perturbation")
        intent.biological_entities=list(prior.get("biological_entities") or state.active_entities)
    if intent.requested_measurement=="expression" and not intent.entity_type:intent.entity_type="gene"
    if re.search(r"\bmacrophages?\b",q) and not intent.requested_measurement:
        intent.target_entity="macrophage"; intent.entity_type="cell_type"; intent.requested_measurement="abundance"
    required=MEASUREMENT_CAPABILITY_ONTOLOGY.get((intent.entity_type,intent.requested_measurement))
    if required and required not in intent.required_capabilities:intent.required_capabilities=[required]
    return intent,filters


def _continuity_records(backends,previous_turn):
    """Re-read direct evidence connected to the previous asserted findings."""
    claim_ids=set(previous_turn.get("resolved_claims") or previous_turn.get("claim_ids") or [])
    experiment_ids=set(previous_turn.get("resolved_experiments") or previous_turn.get("experiment_ids") or [])
    result=[]
    for record in searchable_records(backends):
        kind=record.get("record_type")
        related=(kind=="claim" and record.get("claim_id") in claim_ids) or (kind=="experiment" and (record.get("experiment_id") in experiment_ids or claim_ids & set(record.get("associated_claims") or []))) or (kind=="analysis_result" and record.get("claim_id") in claim_ids)
        if related:result.append({**record,"retrieval_score":100,"matched_keywords":["previous finding"]})
    order={"claim":0,"experiment":1,"analysis_result":2}
    return sorted(result,key=lambda x:(order.get(x.get("record_type"),9),x.get("record_id") or ""))[:12]


def _canonicalize_reason(answerability,library):
    names={x["paper_id"]:x.get("display_name") or x["paper_id"] for x in library}
    for paper_id in sorted(names,key=len,reverse=True):answerability.reason=answerability.reason.replace(paper_id,names[paper_id])


def run_conversation_turn(question,state,library,backends,use_llm=False):
    """Resolve context, then retrieve fresh structured evidence for one turn."""
    intent,filters=resolve_conversation_intent(question,state,library)
    scoped_indexes=[x for x in library if x["paper_id"] in intent.paper_scope]
    scoped_indexes=apply_filters(scoped_indexes,filters)
    effective_ids=[x["paper_id"] for x in scoped_indexes]
    explicit_scope=intent.scope_source=="explicit_current_question"
    library_broadening=bool(re.search(r"\b(other papers|other studies|across (?:my|the) library|in my library)\b",question.casefold()))
    if library_broadening:
        prior=set(state.previous_result_papers); effective_ids=[x for x in state.selected_paper_ids if x not in prior]
        intent.scope_source="explicit_library_broadening"; intent.cross_paper=True
        # "other papers"/"other studies" is ambiguous: it can mean "search
        # the rest of MY library" (the original, pre-existing sense here)
        # or -- caught live, alongside the equivalent "other publications"
        # phrasing -- "what EXTERNAL literature engages with this claim".
        # parse_query_intent() already disambiguates via the surrounding
        # verb ("...that have used X" / "...that talk about X" -> external
        # literature); only fall back to the library-wide inventory reading
        # when it did not already recognize that more specific phrasing.
        if intent.query_type!="external_literature":
            intent.query_type="cross_paper_inventory"
    similarity_followup=bool(re.search(r"\b(something similar|anything similar|show similar|similar relationship)\b",question.casefold())) and bool(state.active_finding_context)
    if similarity_followup:
        prior=set(state.previous_result_papers); effective_ids=[x for x in state.selected_paper_ids if x not in prior]
        intent.scope_source="explicit_similarity_broadening"; intent.cross_paper=True; intent.query_type="similarity_followup"; intent.paper_scope=effective_ids
    intent.paper_scope=effective_ids
    scoped_backends=[x for x in backends if x["paper_id"] in effective_ids]
    if intent.requested_perturbation and not explicit_scope and not library_broadening:
        scoped_backends=[x for x in scoped_backends if perturbation_present(x,intent.requested_perturbation)]
        effective_ids=[x["paper_id"] for x in scoped_backends]; intent.paper_scope=effective_ids
    grounded_records=None
    # A comparison question can name entities that live in different papers
    # ("Compare the role of KMT2D and NKX2-1", where KMT2D is in
    # KMT2D_CarlyG and NKX2-1 is in Kang2025). The single-target_entity
    # grounding path below only ever checks intent.target_entity (the first
    # identifier the phrase-pattern parser picked out), so the second
    # entity's paper and evidence were silently dropped -- confidently
    # answering only about the first entity even though scope had already
    # correctly broadened to the full library. Ground every named entity
    # independently for this case instead, and union whatever is supported.
    multi_entity_comparison=intent.query_type=="cross_paper_comparison" and len(intent.biological_entities)>=2
    if multi_entity_comparison:
        per_entity_status={}
        grounded_records=[]
        for entity in intent.biological_entities:
            status,records=ground_entity(scoped_backends,entity)
            per_entity_status[entity]=status
            if status=="ENTITY_SUPPORTED":grounded_records.extend(records)
        supported=[e for e,s in per_entity_status.items() if s=="ENTITY_SUPPORTED"]
        unsupported=[e for e in intent.biological_entities if e not in supported]
        intent.entity_grounding_status=(
            "ENTITY_SUPPORTED" if not unsupported
            else "ENTITY_PARTIALLY_SUPPORTED" if supported
            else "ENTITY_ABSENT" if all(per_entity_status[e]=="ENTITY_ABSENT" for e in unsupported)
            else "ENTITY_MENTION_ONLY"
        )
        if grounded_records:
            effective_ids=sorted({r.get("paper_id") for r in grounded_records if r.get("paper_id")})
            intent.paper_scope=effective_ids
            scoped_backends=[x for x in scoped_backends if x["paper_id"] in effective_ids]
            if unsupported:
                answerability=Answerability("PARTIALLY_ANSWERABLE",f"Supported indexed evidence was found for {', '.join(supported)}, but not for {', '.join(unsupported)} within the currently selected paper library.",effective_ids,[],{})
            else:
                answerability=assess_answerability(intent,scoped_backends)
        else:
            labels={e:("mentioned but not directly investigated" if per_entity_status[e]=="ENTITY_MENTION_ONLY" else "not represented") for e in unsupported}
            answerability=Answerability("NOT_ANSWERABLE","; ".join(f"{e} is {label} in supported indexed evidence within the currently selected paper library." for e,label in labels.items()),effective_ids,[],{})
    elif intent.entity_grounding_required and intent.target_entity:
        intent.entity_grounding_status,grounded_records=ground_entity(scoped_backends,intent.target_entity)
        if intent.entity_grounding_status!="ENTITY_SUPPORTED":
            label="mentioned but not directly investigated" if intent.entity_grounding_status=="ENTITY_MENTION_ONLY" else "not represented"
            answerability=Answerability("NOT_ANSWERABLE",f"{intent.target_entity} is {label} in supported indexed evidence within the currently selected paper library.",effective_ids,[],{})
        else:answerability=assess_answerability(intent,scoped_backends)
    elif intent.entity_grounding_required:
        answerability=Answerability("NOT_ANSWERABLE",f"{intent.target_entity} is not represented in supported indexed evidence within the currently selected paper library.",effective_ids,[],{})
    else:answerability=assess_answerability(intent,scoped_backends)
    filter_followup=bool(re.search(r"\bonly\s+(?:the\s+)?(human|mouse)\s+(studies|papers|ones)\b",question.casefold()))
    record_types=["paper"] if filter_followup else (["external_evidence"] if intent.query_type=="external_literature" else None)
    previous_turn=state.turns[-1] if state.turns else None
    if answerability.status in {"NOT_ANSWERABLE","REQUIRES_ADDITIONAL_ANALYSIS"}:matches=[]
    elif intent.query_type=="similarity_followup":matches=similar_relationship_records(scoped_backends,state.active_finding_context)
    elif intent.query_type=="supporting_evidence" and previous_turn:matches=_continuity_records(scoped_backends,previous_turn)
    else:matches=retrieve(question,scoped_backends,filters,record_types=record_types,intent=intent)
    if intent.entity_grounding_required and intent.entity_grounding_status in {"ENTITY_SUPPORTED","ENTITY_PARTIALLY_SUPPORTED"}:
        # ground_entity() already resolved target_entity against the scoped
        # backends' canonicalized entity index (app/entity_index.py) -- e.g.
        # a query for "EPCR" against a paper that only ever writes "PROCR"
        # or "CD201" -- and returned exactly the right evidence in
        # grounded_records. Re-filtering the keyword-retrieved `matches` by
        # a literal substring test on the raw target_entity (the previous
        # behavior here) would silently undo that alias resolution and lose
        # the evidence again, right after ground_entity found it.
        matches=grounded_records or []
    if intent.query_type=="factual" and intent.requested_perturbation and intent.biological_entities:
        matches=[x for x in matches if x.get("record_type") in {"claim","experiment","analysis_result"}]
    if intent.query_type=="causal_evidence":matches=[x for x in matches if x.get("record_type") in {"claim","experiment","limitation","analysis_result"}]
    answerability=finalize_answerability(intent,answerability,matches)
    if intent.query_type=="similarity_followup" and not matches:
        answerability.status="NOT_ANSWERABLE"; answerability.reason="I did not find another indexed study with sufficiently similar evidence."
    if answerability.status in {"NOT_ANSWERABLE","REQUIRES_ADDITIONAL_ANALYSIS"}:matches=[]
    _canonicalize_reason(answerability,library)
    answer=llm_answer(question,matches,intent,answerability) if use_llm else deterministic_answer(question,matches,intent,answerability)
    papers=_unique(x.get("paper_id") for x in matches) or effective_ids
    claims=_unique(x.get("claim_id") for x in matches)
    experiments=_unique(x.get("experiment_id") for x in matches)
    state.active_paper_scope=papers
    state.active_entities=_unique(state.active_entities+intent.biological_entities+intent.selected_entities)
    state.active_claims=claims; state.active_experiments=experiments; state.active_filters=filters
    state.previous_result_papers=papers; state.previous_result_claims=claims; state.previous_result_experiments=experiments
    findings=_unique(x.get("title") for x in matches if x.get("record_type")=="claim")
    turn_id=f"{state.conversation_id}:T{len(state.turns)+1}"
    turn={"turn_id":turn_id,"turn_number":len(state.turns)+1,"question":question,"answer":answer,"answerability":answerability.to_dict(),"intent":intent.to_dict(),"paper_ids":papers,"claim_ids":claims,"experiment_ids":experiments,"records":matches,
          "resolved_papers":papers,"resolved_entities":_unique(intent.biological_entities+intent.selected_entities),"resolved_perturbations":[intent.requested_perturbation] if intent.requested_perturbation else [],"resolved_claims":claims,"resolved_experiments":experiments,"asserted_findings":findings,"evidence_records":[{"paper_id":x.get("paper_id"),"record_type":x.get("record_type"),"record_id":x.get("record_id")} for x in matches],"query_type":intent.query_type}
    state.turns.append(turn)
    if intent.query_type!="similarity_followup":state.active_finding_context=finding_context(state.active_finding_context,turn)
    turn["finding_context"]=dict(state.active_finding_context)
    return turn
