from app.query.conversation import ConversationState,run_conversation_turn
from app.query.grounding import record_supports_entity
from app.query.library import discover_library,load_paper_backend


def setup_library():
    library=discover_library("outputs")
    return library,[load_paper_backend(x) for x in library]


def test_conversation_state_is_structured_and_resettable():
    state=ConversationState(selected_paper_ids=["P1"])
    assert state.conversation_id and state.selected_paper_ids==["P1"]
    state.active_paper_scope=["P1"]; state.previous_result_papers=["P1"]
    state.clear_scope()
    assert state.active_paper_scope==[] and state.previous_result_papers==[]


def test_comparison_question_naming_entities_in_different_papers_resolves_both():
    # Regression test for a real bug: "Compare the role of KMT2D and
    # NKX2-1 across these papers" was correctly classified as
    # cross_paper_comparison, but resolved paper scope to KMT2D_CarlyG
    # alone (a false match: _paper_mentions' "compare" catch-all used to
    # also fire on a paper's auto-derived pid_words[0] fallback alias, and
    # KMT2D_CarlyG's id happens to embed the gene name KMT2D). Even after
    # fixing that false match, the single-target_entity grounding path in
    # run_conversation_turn only ever checked the first named entity
    # (KMT2D), silently dropping NKX2-1 (in Kang2025) from both scope and
    # the answer. Both are now fixed: scope correctly broadens to the full
    # library first, then every named entity is grounded independently and
    # their supporting papers are unioned.
    library,backends=setup_library(); selected=[x["paper_id"] for x in library]
    turn=run_conversation_turn("Compare the role of KMT2D and NKX2-1 across these papers.",ConversationState(selected_paper_ids=selected),library,backends)
    assert set(turn["intent"]["paper_scope"])=={"KMT2D_CarlyG","Kang2025"}
    assert turn["intent"]["entity_grounding_status"]=="ENTITY_SUPPORTED"
    assert set(turn["paper_ids"])=={"KMT2D_CarlyG","Kang2025"}
    assert turn["answerability"]["status"]=="ANSWERABLE"


def test_comparison_question_reports_partial_support_when_only_one_entity_is_grounded():
    # The same multi-entity comparison path, but for a named entity that
    # exists nowhere in the library -- the comparison should still surface
    # the entity that IS supported rather than going NOT_ANSWERABLE outright,
    # while clearly saying which entity was not found.
    library,backends=setup_library(); selected=[x["paper_id"] for x in library]
    turn=run_conversation_turn("Compare the role of KMT2D and GENEDOESNOTEXIST across these papers.",ConversationState(selected_paper_ids=selected),library,backends)
    assert turn["intent"]["entity_grounding_status"]=="ENTITY_PARTIALLY_SUPPORTED"
    assert turn["answerability"]["status"]=="PARTIALLY_ANSWERABLE"
    assert "GENEDOESNOTEXIST" in turn["answerability"]["reason"]
    assert "KMT2D_CarlyG" in turn["paper_ids"]


def test_progressive_scope_conversation_retrieves_each_turn():
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    questions=[
        "Which studies in my library use genetic perturbations affecting differentiation?",
        "Only the human studies.",
        "Which of those used single-cell data?",
        "What functional evidence supports the differentiation effects?",
        "Which one has the strongest causal evidence?",
    ]
    turns=[run_conversation_turn(q,state,library,backends) for q in questions]
    assert turns[1]["intent"]["scope_source"]=="previous_results_filter"
    assert set(turns[1]["intent"]["paper_scope"])<=set(turns[0]["paper_ids"])
    assert turns[2]["intent"]["scope_source"]=="previous_results"
    # Kang2025 (an "induced alveolar assembloid" paper) has several scRNA-seq
    # experiments (E2/E5/E7/E8, "Single-cell RNA-seq" in their normalized
    # assay labels) -- it genuinely used single-cell data, same as
    # KMT2D_CarlyG. This assertion used to read `==["KMT2D_CarlyG"]`: Kang2025
    # was silently missing not because it doesn't qualify, but because noisy,
    # unrelated citation-list text dumped into other papers' resource records
    # (app/query/retrieval.py's records_from_backend, since fixed) inflated
    # their keyword-overlap scores enough to crowd Kang2025's real match out
    # of the ranked results' budget.
    assert set(turns[2]["paper_ids"])=={"KMT2D_CarlyG","Kang2025"}
    for turn in turns:
        assert all(record["paper_id"] in turn["intent"]["paper_scope"] for record in turn["records"])
    assert len({id(turn["records"]) for turn in turns})==len(turns)


def test_somers_followups_preserve_scope_and_measurement_resolution():
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    first=run_conversation_turn("What did the Somers paper conclude about Cre-mediated excision?",state,library,backends)
    second=run_conversation_turn("Did they measure genome-wide expression after excision?",state,library,backends)
    third=run_conversation_turn("So what expression evidence did they actually have?",state,library,backends)
    assert first["paper_ids"]==["Somers_2010_STEM_CELLS"]
    assert second["answerability"]["status"]=="PARTIALLY_ANSWERABLE"
    assert "targeted expression" in second["answerability"]["reason"]
    assert third["answerability"]["status"]=="ANSWERABLE"
    assert all(turn["intent"]["paper_scope"]==["Somers_2010_STEM_CELLS"] for turn in (first,second,third))
    assert all(record["paper_id"]=="Somers_2010_STEM_CELLS" for turn in (first,second,third) for record in turn["records"])


def test_explicit_current_reference_overrides_conversation_scope():
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library],active_paper_scope=["Somers_2010_STEM_CELLS"])
    turn=run_conversation_turn("What about Choksi?",state,library,backends)
    assert turn["intent"]["scope_source"]=="explicit_current_question"
    assert turn["intent"]["paper_scope"]==["Choksi"]
    assert all(x["paper_id"]=="Choksi" for x in turn["records"])


def test_finding_references_preserve_evidence_continuity_and_allow_broadening():
    # Scope now defaults to the full library unless a question carries an
    # explicit continuation signal (a pronoun, "which paper", a self-
    # resolved entity, ...) -- see _followup_scope's "ui_selection"
    # fallback. A genuine drill-down thread like this one must say
    # "that"/"it"/"they" to stay narrowed instead of narrowing
    # automatically; each question below does.
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    questions=[
        "What did KMT2D loss do?",
        "What evidence supports that?",
        "Was this observed at the transcriptional level or chromatin level?",
        "Did they also see a functional differentiation phenotype?",
        "How strong is that evidence for a causal relationship?",
        "Are there other papers in my library showing a similar relationship between regulatory disruption and differentiation?",
    ]
    turns=[run_conversation_turn(q,state,library,backends) for q in questions]
    for turn in turns[:5]:
        assert turn["paper_ids"]==["KMT2D_CarlyG"]
        assert all(x["paper_id"]=="KMT2D_CarlyG" for x in turn["records"])
    assert turns[0]["asserted_findings"] and turns[0]["resolved_claims"]
    assert turns[1]["query_type"]=="supporting_evidence"
    assert turns[1]["intent"]["referenced_turn_id"]==turns[0]["turn_id"]
    assert set(turns[1]["resolved_claims"])<=set(turns[0]["resolved_claims"])
    assert not ({"limitation","resource","paper","method"}&{x["record_type"] for x in turns[1]["records"]})
    assert turns[2]["intent"]["referenced_turn_id"]==turns[1]["turn_id"]
    assert turns[3]["intent"]["referenced_turn_id"]==turns[2]["turn_id"]
    assert turns[4]["query_type"]=="causal_evidence"
    assert "limitation" in {x["record_type"] for x in turns[4]["records"]}
    assert turns[5]["intent"]["scope_source"]=="explicit_similarity_broadening"
    assert turns[5]["paper_ids"] and "KMT2D_CarlyG" not in turns[5]["paper_ids"]


def test_same_referent_supports_distinct_followup_intents():
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    run_conversation_turn("What did KMT2D loss do?",state,library,backends)
    cases={
        "What evidence supports that?":"supporting_evidence",
        "What are the limitations of that evidence?":"limitations",
        "Was it statistically significant?":"statistical_evidence",
        "Was it independently validated?":"independent_validation",
        "What dataset did they use?":"resource_or_method",
    }
    for question,query_type in cases.items():
        turn=run_conversation_turn(question,state,library,backends)
        assert turn["query_type"]==query_type
        assert turn["intent"]["paper_scope"]==["KMT2D_CarlyG"]


def test_similarity_followup_uses_relationship_threshold_and_rationales():
    # See the comment in test_finding_references_preserve_evidence_continuity_and_allow_broadening:
    # scope now defaults to the full library unless explicitly continued.
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    for question in ("What did KMT2D loss do?","Did they also see a functional differentiation phenotype?","How strong is that evidence for a causal relationship?"):
        run_conversation_turn(question,state,library,backends)
    turn=run_conversation_turn("Do any other papers show something similar?",state,library,backends)
    assert turn["query_type"]=="similarity_followup"
    assert set(turn["paper_ids"])=={"Choksi","Somers_2010_STEM_CELLS"}
    assert "Bhatnagar" not in turn["paper_ids"] and "Kim_NatureComm" not in turn["paper_ids"]
    assert turn["records"] and all(x.get("similarity_rationale") for x in turn["records"])
    assert all("Similarity:" in turn["answer"]["answer"] for _ in [0])


def test_entity_grounding_distinguishes_supported_mention_only_and_absent():
    library,backends=setup_library(); selected=[x["paper_id"] for x in library]
    present=run_conversation_turn("What role does E2F7 have in the Choksi study?",ConversationState(selected_paper_ids=selected),library,backends)
    assert present["intent"]["entity_grounding_status"]=="ENTITY_SUPPORTED"
    assert present["answerability"]["status"]=="ANSWERABLE"
    assert present["records"] and all(record_supports_entity(x,"E2F7") for x in present["records"])
    # NKX2-1 was previously mention-only in Kang2025's entities.json because
    # it was dropped by the old ENTITY_MAX_COUNT=40 cap (see entity_index.py);
    # now that the cap is 60, NKX2-1 is properly indexed with its supporting
    # claims and correctly resolves ENTITY_SUPPORTED -- this test's example
    # was stale, not the behavior. SOX2 (Somers_2010) is a real current
    # mention-only entity (present in the paper's text/vocabulary but not
    # linked to any claim).
    mention=run_conversation_turn("What is the role of SOX2?",ConversationState(selected_paper_ids=selected),library,backends)
    assert mention["intent"]["entity_grounding_status"]=="ENTITY_MENTION_ONLY"
    assert mention["answerability"]["status"]=="NOT_ANSWERABLE" and mention["records"]==[]
    absent_questions=("What role does TP53 have in Bhatnagar?","What role do macrophages have in Somers?","What effect does dexamethasone have in Choksi?","What happens to EGFR in Bhatnagar?","What role does WNT signaling have in Vanuytsel?")
    for question in absent_questions:
        turn=run_conversation_turn(question,ConversationState(selected_paper_ids=selected),library,backends)
        assert turn["intent"]["entity_grounding_status"]=="ENTITY_ABSENT"
        assert turn["answerability"]["status"]=="NOT_ANSWERABLE" and turn["records"]==[]


def test_which_paper_question_resets_scope_to_full_library_after_narrowing():
    # Regression test for a real bug: a standalone "Which paper talks about
    # X?" question asked right after an unrelated single-paper entity
    # question used to silently inherit that paper's narrow scope via
    # _followup_scope's active_conversation fallback, searching only one
    # irrelevant paper and never finding an answer that was actually
    # elsewhere in the library.
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    run_conversation_turn("What role does EPCR have in Kim_NatureComm?",state,library,backends)
    turn=run_conversation_turn("Which paper talks about lung development?",state,library,backends)
    assert turn["intent"]["scope_source"]=="library_wide_search"
    assert set(turn["intent"]["paper_scope"])==set(state.selected_paper_ids)
    assert "Kim_NatureComm" not in turn["paper_ids"] or len(turn["paper_ids"])>1 or turn["answerability"]["status"]=="ANSWERABLE"


def test_which_paper_question_still_defers_to_explicit_reference_words():
    # The new library-wide reset must not override an explicit continuation
    # ("those papers") -- that should still resolve against previous results.
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    first=run_conversation_turn("What role does EPCR have in Kim_NatureComm?",state,library,backends)
    assert first["answerability"]["status"]=="ANSWERABLE"
    turn=run_conversation_turn("Which of those papers reports the strongest evidence?",state,library,backends)
    assert turn["intent"]["scope_source"]=="previous_results"


def test_singular_which_paper_question_is_recognized_as_cross_paper_intent():
    from app.query.intent import parse_query_intent
    library,_=setup_library()
    intent=parse_query_intent("Which paper talks about lung development?",library)
    assert intent.cross_paper is True



def test_standalone_new_entity_question_resets_scope_instead_of_inheriting_prior_paper():
    # Regression test for a real bug: a standalone question that resolves
    # its own target entity (e.g. "What is the role of KMT2D?") used to
    # silently inherit whatever single paper a prior, unrelated
    # single-paper question had narrowed the conversation to, via
    # _followup_scope's active_conversation fallback -- producing a
    # confident but wrong NOT_ANSWERABLE for a gene a completely different
    # paper in the library discusses at length.
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    first=run_conversation_turn("What is the role of NKX2-1?",state,library,backends)
    assert state.active_paper_scope==["Kang2025"]
    turn=run_conversation_turn("What is the role of KMT2D?",state,library,backends)
    assert turn["intent"]["scope_source"]=="new_entity_question"
    assert turn["answerability"]["status"]=="ANSWERABLE"
    assert "KMT2D_CarlyG" in turn["paper_ids"]



def test_generic_followup_with_no_entity_or_reference_word_resets_to_full_library():
    # Regression test for a real bug: a broad, topic-changing question with
    # no gene/entity name and no continuation word ("that", "it", "which
    # paper", ...) used to silently inherit whatever single paper the
    # *previous, unrelated* question had narrowed the conversation to.
    # "What are different types of cells in lung?" asked right after a
    # single-paper question about multiciliated cells in Choksi returned
    # only Choksi's evidence, as if that were a complete answer, instead of
    # searching the whole library. Scope now defaults to the full selected
    # library whenever nothing in the question signals a continuation.
    library,backends=setup_library(); state=ConversationState(selected_paper_ids=[x["paper_id"] for x in library])
    run_conversation_turn("What role does CDK4 plays in multiciliated cells?",state,library,backends)
    assert state.active_paper_scope==["Choksi"]
    turn=run_conversation_turn("What are different types of cells in lung?",state,library,backends)
    assert turn["intent"]["scope_source"]=="ui_selection"
    assert turn["intent"]["paper_scope"]==state.selected_paper_ids
