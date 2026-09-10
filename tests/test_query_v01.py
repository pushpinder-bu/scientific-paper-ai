import json
from pathlib import Path

from app.query.answer import deterministic_answer,llm_answer
from app.query.capabilities import Answerability,assess_answerability,finalize_answerability
from app.query.evidence_graph import provenance
from app.query.filters import apply_filters,filter_options
from app.query.library import discover_library,generate_paper_index,load_paper_backend
from app.query.intent import QueryIntent,effective_paper_scope,parse_query_intent
from app.query.retrieval import records_from_backend,retrieve

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(data))

def paper(root,pid,ready=True,assay="RNA-seq",perturbation="genetic knockout"):
    p=root/pid
    evidence={"evidence":{"paper_metadata":{"title":f"Title {pid}","authors":["A"],"year":"2024","journal":"J","doi":None,"paper_type":"basic_science"},"limitations":["Small sample"],"methods":["Sequencing"]}}
    labeled=lambda x:{"raw_label":x,"raw_labels":[x],"normalized_labels":[x]}
    write(p/"paper_evidence.json",evidence)
    write(p/"experimental_context.json",{"species":[labeled("Homo sapiens")],"cell_types":[],"tissues":[],"assays":[labeled(assay)]})
    write(p/"experiments.json",{"experiments":[{"experiment_id":"E1","name":"Differentiation experiment","scientific_purpose":"Measure differentiation","associated_claim_ids":["C001"],"biological_model_or_system":labeled("organoid"),"experimental_model":labeled("organoid"),"species":[labeled("Homo sapiens")],"cell_types":[],"tissues":[],"experimental_factors":[{"factor":labeled("genotype"),"groups":[labeled("control"),labeled("knockout")],"comparisons":["control vs knockout"]}],"perturbations":[{"name":labeled(perturbation)}],"controls":[],"protocols":[],"timepoints":[],"assays":[labeled(assay)],"readouts":[labeled("differentiation")],"figure_panels":["Figure 1A"],"statistics":[],"public_resources":[],"biological_replicates":3,"technical_replicates":None,"unit_of_inference":"organoid"}]})
    write(p/"scientific_claims.json",{"claims":[{"claim_id":"C001","claim":"Knockout changes differentiation","claim_importance":"central","evidence_strength":"strong","supporting_evidence":[{"source":"Figure 1A"}],"alternative_interpretations":[],"missing_evidence":[],"public_data":[]}]})
    write(p/"paper_finding_evidence_map.json",{"findings":[{"finding_id":"C001","experiment_ids":["E1"],"independent_validation_result":"NOT TESTED"}]})
    write(p/"query_readiness.json",{"analysis_policy":"off","ready_for_query":ready,"claim_experiment_graph":{"claim_to_experiments":{"C001":["E1"]},"experiment_to_claims":{"E1":["C001"]}},"checks":{}})
    write(p/"public_data/public_resources.json",{"resources":[{"resource_id":"R1","repository":"GEO","identifier":"GSE1","resource_type":"omics_data","resource_class":"data_repository"}]})
    generate_paper_index(p,p/"paper_index.json")
    return p

def test_library_discovery_and_paper_index_generation(tmp_path):
    p=paper(tmp_path,"P1")
    index=json.loads((p/"paper_index.json").read_text())
    library=discover_library(tmp_path)
    assert index["query_ready"] is True and index["claim_count"]==1
    assert index["public_data_available"] is True
    assert [x["paper_id"] for x in library]==["P1"]

def test_library_auto_indexes_every_build_paper(tmp_path):
    first=paper(tmp_path,"P1")
    second=paper(tmp_path,"P2")
    (first/"paper_index.json").unlink()
    (second/"paper_index.json").unlink()
    write(tmp_path/"figures"/"unrelated.json",{})
    library=discover_library(tmp_path)
    assert [x["paper_id"] for x in library]==["P1","P2"]
    assert (first/"paper_index.json").is_file()
    assert (second/"paper_index.json").is_file()

def test_dynamic_filtering(tmp_path):
    paper(tmp_path,"P1",assay="scRNA-seq"); paper(tmp_path,"P2",assay="Flow cytometry")
    library=discover_library(tmp_path); options=filter_options(library)
    assert options["assays"]==["Flow cytometry","scRNA-seq"]
    assert [x["paper_id"] for x in apply_filters(library,{"assays":["scRNA-seq"]})]==["P1"]

def test_claim_and_experiment_retrieval_with_provenance(tmp_path):
    p=paper(tmp_path,"P1"); backend=load_paper_backend(p)
    claims=retrieve("What evidence supports knockout differentiation?",[backend],record_types=["claim"])
    experiments=retrieve("Which experiments measured differentiation?",[backend],record_types=["experiment"])
    assert claims[0]["claim_id"]=="C001" and claims[0]["figure_or_source"]==["Figure 1A"]
    assert experiments[0]["experiment_id"]=="E1"
    assert provenance(claims[0])["claim_id"]=="C001"

def test_cross_paper_retrieval_and_query_ready_warning_state(tmp_path):
    p1=paper(tmp_path,"P1",True); p2=paper(tmp_path,"P2",False)
    backends=[load_paper_backend(p1),load_paper_backend(p2)]
    matches=retrieve("genetic perturbation experiments",backends,record_types=["experiment"])
    assert {x["paper_id"] for x in matches}=={"P1","P2"}
    assert any(x["query_ready"] is False for x in matches)
    answer=deterministic_answer("question",matches)
    assert {x["paper"] for x in answer["provenance"]}=={"P1","P2"}

def test_records_expose_claim_experiment_navigation(tmp_path):
    backend=load_paper_backend(paper(tmp_path,"P1")); records=records_from_backend(backend)
    claim=next(x for x in records if x["record_type"]=="claim")
    experiment=next(x for x in records if x["record_type"]=="experiment")
    assert claim["associated_experiments"]==["E1"]
    assert experiment["associated_claims"]==["C001"]

def test_named_paper_scope_blocks_unrelated_gene_results(tmp_path):
    clinical=paper(tmp_path,"Bhatnagar",assay="chest radiography",perturbation="talc")
    omics=paper(tmp_path,"Choksi",assay="scRNA-seq",perturbation="E2f7 knockout")
    indexes=discover_library(tmp_path)
    question="What gene is most strongly upregulated by talc treatment in Bhatnagar?"
    intent=parse_query_intent(question,indexes)
    effective=effective_paper_scope(intent,["Bhatnagar","Choksi"])
    scoped=[load_paper_backend(clinical)]
    answerability=assess_answerability(intent,scoped)
    assert effective==["Bhatnagar"]
    assert answerability.status=="NOT_ANSWERABLE"
    assert retrieve(question,[load_paper_backend(clinical),load_paper_backend(omics)],intent=intent)==[]

def test_primary_outcome_is_answerable_in_named_clinical_paper(tmp_path):
    p=paper(tmp_path,"Bhatnagar",assay="chest radiography",perturbation="talc")
    indexes=discover_library(tmp_path); question="What was the primary outcome in Bhatnagar?"
    intent=parse_query_intent(question,indexes); backend=load_paper_backend(p)
    backend["paper_index"]["query_capabilities"]["clinical_outcomes"]=True
    backend["experiments"]["experiments"][0]["name"]="Primary outcome"
    assert assess_answerability(intent,[backend]).status=="ANSWERABLE"
    assert {x["paper_id"] for x in retrieve(question,[backend],intent=intent)}=={"Bhatnagar"}

def test_explicit_choksi_scope_and_cross_paper_single_cell_scope(tmp_path):
    choksi=paper(tmp_path,"Choksi",assay="scRNA-seq",perturbation="E2f7 knockout")
    other=paper(tmp_path,"Bhatnagar",assay="chest radiography",perturbation="talc")
    indexes=discover_library(tmp_path)
    intent=parse_query_intent("What evidence supports E2F7 regulation in Choksi?",indexes)
    assert intent.paper_scope==["Choksi"]
    assert {x["paper_id"] for x in retrieve("What evidence supports E2F7 regulation in Choksi?",[load_paper_backend(choksi),load_paper_backend(other)],intent=intent)}<={"Choksi"}
    cross=parse_query_intent("Which papers contain single-cell RNA sequencing?",indexes)
    matches=retrieve("Which papers contain single-cell RNA sequencing?",[load_paper_backend(choksi),load_paper_backend(other)],intent=cross)
    assert {x["paper_id"] for x in matches}=={"Choksi"}

def test_ui_selected_scope_and_requires_additional_analysis(tmp_path):
    clinical=paper(tmp_path,"Bhatnagar",assay="chest radiography",perturbation="talc")
    omics=paper(tmp_path,"Omics",assay="scRNA-seq",perturbation="knockout")
    indexes=discover_library(tmp_path)
    selected_intent=parse_query_intent("Which studies use single-cell RNA sequencing?",indexes)
    assert effective_paper_scope(selected_intent,["Bhatnagar"])==["Bhatnagar"]
    assert assess_answerability(selected_intent,[load_paper_backend(clinical)]).status=="NOT_ANSWERABLE"
    additional=parse_query_intent("Which genes increased after knockout in Omics?",indexes)
    backend=load_paper_backend(omics)
    backend["paper_index"]["public_data_available"]=True
    backend["paper_index"]["query_capabilities"]["public_data_suitable_for_analysis"]=True
    backend["paper_index"]["query_capabilities"]["independent_analysis_results_indexed"]=False
    assert assess_answerability(additional,[backend]).status=="REQUIRES_ADDITIONAL_ANALYSIS"

def test_generic_entity_measurement_negative_controls_and_positive_clinical_outcome():
    library=discover_library("outputs")
    backend=load_paper_backend(next(x for x in library if x["paper_id"]=="Bhatnagar"))
    cases={
        "What gene is most strongly upregulated by talc treatment in Bhatnagar?":"gene_expression_measurement",
        "Which immune cell population changes the most after talc treatment in Bhatnagar?":"cell_population_quantification",
        "Does talc treatment increase macrophage abundance in Bhatnagar?":"cell_population_quantification",
        "What protein is most increased after talc treatment in Bhatnagar?":"protein_measurement",
        "Which chromatin regions become more accessible after talc treatment in Bhatnagar?":"chromatin_accessibility_measurement",
    }
    for question,capability in cases.items():
        intent=parse_query_intent(question,library)
        answerability=assess_answerability(intent,[backend])
        assert intent.required_capabilities==[capability]
        assert answerability.status=="NOT_ANSWERABLE"
        assert retrieve(question,[backend],intent=intent)==[]

    question="What was the effect of talc on successful pleurodesis in Bhatnagar?"
    intent=parse_query_intent(question,library)
    answerability=assess_answerability(intent,[backend])
    matches=retrieve(question,[backend],intent=intent)
    answerability=finalize_answerability(intent,answerability,matches)
    assert answerability.status=="ANSWERABLE"
    assert matches
    assert all("pleurodesis" in str([x.get("title"),x.get("readouts")]).casefold() for x in matches)

def test_supported_biological_measurements_keep_compatible_records():
    library=discover_library("outputs")
    cases=[
        ("Choksi","What was the effect of E2F7 on differentiation in Choksi?"),
        ("KMT2D_CarlyG","What chromatin regions changed accessibility in KMT2D_CarlyG?"),
        ("Somers_2010_STEM_CELLS","What was the reprogramming efficiency in Somers_2010_STEM_CELLS?"),
    ]
    for paper_id,question in cases:
        backend=load_paper_backend(next(x for x in library if x["paper_id"]==paper_id))
        intent=parse_query_intent(question,library)
        answerability=assess_answerability(intent,[backend])
        matches=retrieve(question,[backend],intent=intent)
        answerability=finalize_answerability(intent,answerability,matches)
        assert answerability.status in {"ANSWERABLE","PARTIALLY_ANSWERABLE","REQUIRES_ADDITIONAL_ANALYSIS"}
        if answerability.status!="REQUIRES_ADDITIONAL_ANALYSIS": assert matches

def test_somers_scope_and_measurement_resolution_are_hard_gates():
    library=discover_library("outputs")
    backends=[load_paper_backend(x) for x in library]
    somers=next(x for x in backends if x["paper_id"]=="Somers_2010_STEM_CELLS")

    unrestricted="Which genes are differentially expressed after Cre-mediated excision in the Somers study?"
    intent=parse_query_intent(unrestricted,library)
    assert intent.paper_scope==["Somers_2010_STEM_CELLS"]
    assert intent.measurement_scope=="global_profiling"
    assert intent.requested_operation=="differential_analysis"
    answerability=assess_answerability(intent,[somers])
    matches=retrieve(unrestricted,backends,intent=intent)
    assert answerability.status=="PARTIALLY_ANSWERABLE"
    assert matches and all(x["paper_id"]=="Somers_2010_STEM_CELLS" for x in matches)
    assert {x["record_id"] for x in matches}<={"C006","exp6"}
    partial=deterministic_answer(unrestricted,matches,intent,answerability)
    assert "targeted expression" in partial["answer"] and "genome-wide" in partial["answer"]

    targeted="Were FOXA2, SOX17, and HNF4A higher after excision in Somers?"
    intent=parse_query_intent(targeted,library)
    matches=retrieve(targeted,backends,intent=intent)
    answerability=finalize_answerability(intent,assess_answerability(intent,[somers]),matches)
    assert answerability.status=="ANSWERABLE"
    assert matches and all(x["paper_id"]=="Somers_2010_STEM_CELLS" for x in matches)

    global_effect="What was the genome-wide transcriptional effect of Cre excision in Somers?"
    intent=parse_query_intent(global_effect,library)
    assert assess_answerability(intent,[somers]).status=="PARTIALLY_ANSWERABLE"

def test_single_paper_scope_invariant_for_all_query_records():
    library=discover_library("outputs")
    backends=[load_paper_backend(x) for x in library]
    for paper_ref,paper_id in (("Somers","Somers_2010_STEM_CELLS"),("Choksi","Choksi"),("Bhatnagar","Bhatnagar")):
        question=f"What evidence is reported in the {paper_ref} study?"
        intent=parse_query_intent(question,library)
        matches=retrieve(question,backends,intent=intent)
        assert intent.paper_scope==[paper_id]
        assert all(x["paper_id"]==paper_id for x in matches)

def test_biological_entities_never_override_contextual_paper_scope():
    library=discover_library("outputs")
    backends=[load_paper_backend(x) for x in library]
    by_id={x["paper_id"]:x for x in backends}
    wrong_paper_cases=[
        ("What effect did KMT2D loss have on chromatin accessibility in Somers?","Somers_2010_STEM_CELLS","KMT2D_CarlyG"),
        ("What effect did E2F7 loss have on ciliogenesis in Bhatnagar?","Bhatnagar","Choksi"),
        ("What was the effect of talc on pleurodesis in Choksi?","Choksi","Bhatnagar"),
        ("Did Cre-mediated excision alter pluripotency in KMT2D_CarlyG?","KMT2D_CarlyG","Somers_2010_STEM_CELLS"),
    ]
    for question,expected_scope,forbidden_paper in wrong_paper_cases:
        intent=parse_query_intent(question,library)
        assert intent.paper_scope==[expected_scope]
        answerability=assess_answerability(intent,[by_id[expected_scope]])
        matches=retrieve(question,backends,intent=intent)
        assert answerability.status=="NOT_ANSWERABLE"
        assert not matches or all(x["paper_id"]==expected_scope for x in matches)
        assert all(x["paper_id"]!=forbidden_paper for x in matches)

def test_matching_perturbation_and_paper_positive_controls():
    library=discover_library("outputs")
    backends=[load_paper_backend(x) for x in library]
    by_id={x["paper_id"]:x for x in backends}
    cases=[
        ("What effect did KMT2D loss have on chromatin regulation in KMT2D_CarlyG?","KMT2D_CarlyG"),
        ("What effect did E2F7 loss have on ciliogenesis in Choksi?","Choksi"),
        ("What effect did talc have on pleurodesis in Bhatnagar?","Bhatnagar"),
        ("Did Cre-mediated excision maintain pluripotency in Somers?","Somers_2010_STEM_CELLS"),
    ]
    for question,paper_id in cases:
        intent=parse_query_intent(question,library)
        answerability=assess_answerability(intent,[by_id[paper_id]])
        matches=retrieve(question,backends,intent=intent)
        answerability=finalize_answerability(intent,answerability,matches)
        assert intent.paper_scope==[paper_id]
        assert answerability.status=="ANSWERABLE"
        assert matches and all(x["paper_id"]==paper_id for x in matches)

def test_cross_paper_resolution_and_ui_scope_precedence():
    library=discover_library("outputs")
    backends=[load_paper_backend(x) for x in library]
    intent=parse_query_intent("Compare KMT2D and Choksi.",library)
    assert set(intent.paper_scope)=={"KMT2D_CarlyG","Choksi"}
    assert {x["paper_id"] for x in retrieve("Compare KMT2D and Choksi.",backends,intent=intent)}=={"KMT2D_CarlyG","Choksi"}
    somers=parse_query_intent("What was measured in Somers?",library)
    assert effective_paper_scope(somers,["Somers_2010_STEM_CELLS","Choksi"])==["Somers_2010_STEM_CELLS"]
    excluded=parse_query_intent("What was measured in KMT2D_CarlyG?",library)
    assert effective_paper_scope(excluded,["Somers_2010_STEM_CELLS"])==[]



def test_finalize_answerability_downgrades_generic_answerable_when_no_records_found():
    # Regression test for a real bug: assess_answerability's generic
    # "ANSWERABLE" default (used when a question implies no specific
    # capability or measurement -- e.g. an entity name that was never
    # recognized, or a topic the selected papers just don't discuss) is set
    # *before* real keyword/entity retrieval runs. Leaving that status in
    # place when retrieval then finds nothing produced a genuinely
    # confusing product bug: an ANSWERABLE badge sitting above an answer
    # that says no evidence was found.
    intent=QueryIntent(target_entity="TP53")
    answerability=Answerability("ANSWERABLE","The selected structured evidence contains the requested evidence type.",["P1"],[],{})
    result=finalize_answerability(intent,answerability,[])
    assert result.status=="NOT_ANSWERABLE"
    assert result.compatible_evidence_records==0


def test_finalize_answerability_leaves_answerable_status_when_records_are_found():
    intent=QueryIntent(target_entity="TP53")
    answerability=Answerability("ANSWERABLE","The selected structured evidence contains the requested evidence type.",["P1"],[],{})
    result=finalize_answerability(intent,answerability,[{"record_type":"claim","record_id":"C001"}])
    assert result.status=="ANSWERABLE"
    assert result.compatible_evidence_records==1



def test_deterministic_answer_is_tagged_with_its_mode():
    assert deterministic_answer("q",[]).get("mode")=="deterministic"
    assert deterministic_answer("q",[],None,Answerability("NOT_ANSWERABLE","reason",[],[],{})).get("mode")=="deterministic"


def test_llm_answer_falls_back_to_deterministic_with_a_reason_when_not_answerable():
    # Regression test for a real point of confusion: with nothing in the
    # returned answer distinguishing "the LLM actually composed this" from
    # "this silently fell back to the template", there was no way to tell
    # after the fact why a given chat turn looked templated even with LLM
    # synthesis enabled.
    result=llm_answer("q",[],None,Answerability("NOT_ANSWERABLE","reason",[],[],{}))
    assert result["mode"]=="deterministic"
    assert result["llm_fallback_reason"]=="not_answerable_or_no_records"


def test_llm_answer_falls_back_to_deterministic_with_a_reason_when_no_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY",raising=False)
    record={"record_type":"claim","record_id":"C001","title":"t","paper_id":"P1"}
    result=llm_answer("q",[record],None,Answerability("ANSWERABLE","reason",["P1"],[],{}))
    assert result["mode"]=="deterministic"
    assert result["llm_fallback_reason"]=="missing_openai_api_key"


def test_llm_answer_is_tagged_mode_llm_on_success():
    class FakeResponse:
        output_text="A flowing, grounded answer."
    class FakeResponses:
        def create(self,**kwargs):return FakeResponse()
    class FakeClient:
        responses=FakeResponses()
    record={"record_type":"claim","record_id":"C001","title":"t","paper_id":"P1"}
    result=llm_answer("q",[record],None,Answerability("ANSWERABLE","reason",["P1"],[],{}),client=FakeClient())
    assert result["mode"]=="llm"
    assert result["answer"]=="A flowing, grounded answer."
    assert "llm_fallback_reason" not in result



def test_author_citation_alias_resolves_paper_scope_regardless_of_preposition():
    # Regression test for a real bug: "Tell me the workflow used BY
    # Vanuytsel et al." was never scoped to that paper, because the old
    # contextual-alias check only recognized "in/from/within X" -- the
    # exhaustive list of prepositions someone might use to introduce an
    # author reference was never going to be complete. A citation-shaped
    # alias ("<Surname> et al", "<Surname> <Year>") is now recognized
    # wherever it appears in the question.
    library=discover_library("outputs")
    intent=parse_query_intent("Tell me the workflow used by Vanuytsel et al.",library)
    assert intent.paper_scope==["Kim_NatureComm"]


def test_controls_question_surfaces_experiment_records_with_populated_controls():
    # Regression test for a real bug: "What are the controls used in Golden
    # et al." returned only the paper summary and two unrelated public
    # resources -- the word "controls" never overlapped with any
    # experiment record's tokens (a control literally labeled "WT" never
    # contains the word "control"), so every relevant record was filtered
    # out before scoring even ran.
    library=discover_library("outputs")
    backends=[load_paper_backend(x) for x in library]
    intent=parse_query_intent("What are the controls used in Golden et al.",library)
    matches=retrieve("What are the controls used in Golden et al.",backends,intent=intent)
    assert matches
    assert any(m.get("record_type")=="experiment" and m.get("controls") for m in matches)


def test_paper_level_workflow_and_controls_are_indexed_even_without_experiments_json():
    # Regression test for a real gap: paper_evidence.json's paper-level
    # workflow_steps/controls/experimental_design sat entirely unindexed --
    # no record type carried them -- so a paper with no experiments.json at
    # all (e.g. Kim_NatureComm) had literally nothing for a methodology
    # question to find, even though the answer was sitting right there in
    # already-extracted BUILD output.
    library=discover_library("outputs")
    kim=next(x for x in library if x["paper_id"]=="Kim_NatureComm")
    backend=load_paper_backend(kim)
    records=records_from_backend(backend)
    method_records=[r for r in records if r["record_type"]=="method"]
    assert method_records and method_records[0].get("workflow_steps")
    assert method_records[0].get("paper_level_controls")
