"""External literature evidence (BUILD's claim_context.json / literature_context.py,
report_generator.literature_narrative's data source) exposed through QUERY.

Before this, QUERY had no record type, intent, or retrieval path for a
paper's retained external literature (historical or subsequent sources) at
all -- claim_context.json was never loaded into a query backend, so a
question like "what papers published after my study support this claim"
had nothing to retrieve even though the exact same data already renders in
the generated report's "Context Within the Field" section.
"""
from app.query.conversation import ConversationState,run_conversation_turn
from app.query.intent import parse_query_intent
from app.query.library import discover_library,load_paper_backend
from app.query.retrieval import records_from_backend,retrieve


def setup_library():
    library=discover_library("outputs")
    return library,[load_paper_backend(x) for x in library]


def test_external_evidence_records_carry_temporal_and_relationship_metadata():
    library,backends=setup_library()
    somers=next(x for x in backends if x["paper_id"]=="Somers_2010_STEM_CELLS")
    records=[r for r in records_from_backend(somers) if r["record_type"]=="external_evidence"]
    assert records, "Somers_2010_STEM_CELLS has retained external literature and should produce external_evidence records"
    assert all(r.get("temporal_relationship") in {"HISTORICAL","SUBSEQUENT"} for r in records)
    assert all(r.get("citation_label") and r.get("claim_id") for r in records)
    # No duplicate (claim, source) pairs -- records_from_backend dedups by
    # the same source identity (doi/pmid/title) the BUILD-side report uses.
    keys=[(r["claim_id"],r["record_id"]) for r in records]
    assert len(keys)==len(set(keys))


def test_subsequent_supporting_literature_question_is_classified_and_scoped_correctly():
    library,backends=setup_library()
    question="What papers published after my study support my claims?"
    intent=parse_query_intent(question,library)
    assert intent.query_type=="external_literature"
    assert intent.literature_direction=="subsequent"
    assert intent.literature_relation=="supporting"
    state=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
    turn=run_conversation_turn(question,state,library,backends)
    assert turn["answerability"]["status"]=="ANSWERABLE"
    records=turn["records"]
    assert records, "Somers_2010_STEM_CELLS has 14+ subsequent supporting sources retained by literature retrieval"
    assert all(r["record_type"]=="external_evidence" for r in records)
    assert all(r["temporal_relationship"]=="SUBSEQUENT" for r in records)
    assert all(r["relationship_class"] in {"DIRECT_SUPPORTING","RELATED_SUPPORTING"} for r in records)
    assert "External literature" in turn["answer"]["answer"]
    assert "published after this study" in turn["answer"]["answer"]


def test_historical_precedent_question_returns_only_historical_sources():
    library,backends=setup_library()
    state=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
    turn=run_conversation_turn("Is there any historical precedent for this study's claims?",state,library,backends)
    assert turn["intent"]["literature_direction"]=="historical"
    assert turn["records"]
    assert all(r["temporal_relationship"]=="HISTORICAL" for r in turn["records"])


def test_independent_validation_question_is_not_reclassified_as_external_literature():
    # "independently validated" already means something specific and
    # different in this codebase (internal independent re-analysis of the
    # paper's own reported result) -- the new external-literature phrase
    # patterns must not shadow that existing, more specific query_type.
    library,backends=setup_library()
    intent=parse_query_intent("Was it independently validated?",library)
    assert intent.query_type!="external_literature"


def test_external_evidence_does_not_leak_into_ordinary_retrieval():
    # Regression guard: external_evidence records inherit the whole paper's
    # assay/species/tissue catalog via _common() and can token-match almost
    # anything through the *cited external papers'* own titles/summaries --
    # an ordinary question with no literature intent must not have its
    # results polluted or crowded out by them, the same way "entity"
    # records are excluded from default free-text retrieval.
    library,backends=setup_library()
    somers=next(x for x in backends if x["paper_id"]=="Somers_2010_STEM_CELLS")
    matches=retrieve("What did the paper find about Cre-mediated excision?",[somers])
    assert all(r["record_type"]!="external_evidence" for r in matches)


def test_other_publications_that_used_phrasing_is_classified_as_external_literature():
    # Real gap found live: "what other publications have used STEMCCA?" is
    # arguably the most natural way to ask this, but fell through to
    # ordinary retrieval (query_type "factual") since only "published
    # after/before"/"supports my claim"-style phrasing was recognized --
    # so the answer just echoed the paper's own claim back instead of
    # listing who else used the method.
    library,backends=setup_library()
    for question in (
        "what are other publications that have used STEMCCA?",
        "what other papers have used STEMCCA?",
        "who else has used STEMCCA?",
        "what papers have cited this?",
    ):
        intent=parse_query_intent(question,library)
        assert intent.query_type=="external_literature",question
    state=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
    turn=run_conversation_turn("what are other publications that have used STEMCCA?",state,library,backends)
    assert turn["answerability"]["status"]=="ANSWERABLE"
    assert len(turn["records"])>1, "should list multiple external papers, not just echo the paper's own claim"
    assert all(r["record_type"]=="external_evidence" for r in turn["records"])


def test_other_papers_used_phrasing_does_not_shadow_existing_cross_paper_intents():
    # "other publications ... used X" must not swallow the differently-
    # scoped, already-tested "which of MY selected papers used X" question
    # (cross_paper_inventory, over the user's own library) -- the two read
    # similarly but mean different things, and only the former names
    # "other publications/papers/studies" explicitly.
    library,_=setup_library()
    intent=parse_query_intent("Which of those used single-cell data?",library)
    assert intent.query_type!="external_literature"


def test_no_qualifying_external_evidence_gives_a_specific_not_answerable_reason():
    library,backends=setup_library()
    state=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
    # No subsequent *contrasting* evidence was retained for this paper.
    turn=run_conversation_turn("What papers published after my study contradict my claims?",state,library,backends)
    assert turn["intent"]["literature_direction"]=="subsequent"
    assert turn["intent"]["literature_relation"]=="contrasting"
    assert turn["answerability"]["status"]=="NOT_ANSWERABLE"
    assert "external literature evidence" in turn["answerability"]["reason"].lower()


def test_generic_word_does_not_pull_in_an_unrelated_papers_limitation_record():
    # Real bug found live: "what are the applications of STEMCCA?" pulled
    # in a completely unrelated paper's limitation record, purely because
    # that paper's limitation text happened to contain the ordinary English
    # word "applications" ("Limits standalone applications..."), which
    # cleared the single-token specificity floor since it is rare across
    # this small library's prose (misread as topically specific -- the
    # same failure mode STOP's existing "types"/"kind" entries already
    # guard against, just for a different generic word).
    library,backends=setup_library()
    matches=retrieve("what are the applications of STEMCCA?",backends)
    assert matches, "the genuine STEMCCA match should still be found"
    assert all(m.get("paper_id")=="Somers_2010_STEM_CELLS" for m in matches)
    assert all(m["record_type"]!="limitation" for m in matches)


def test_talk_about_phrasing_gives_the_same_answer_as_have_used_phrasing():
    # Real bug found live: "What are other publications that talk about
    # STEMCCA?" and "What are other publications that have used STEMCCA?"
    # are the same question in substance, but only the "have used" phrasing
    # was recognized as external_literature -- "talk about" fell through to
    # a generic factual match. The two must now converge.
    library,backends=setup_library()
    state_a=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
    state_b=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
    turn_talk_about=run_conversation_turn("What are other publications that talk about STEMCCA?",state_a,library,backends)
    turn_have_used=run_conversation_turn("What are other publications that have used STEMCCA?",state_b,library,backends)
    assert turn_talk_about["intent"]["query_type"]=="external_literature"
    assert turn_have_used["intent"]["query_type"]=="external_literature"
    assert turn_talk_about["answerability"]["status"]==turn_have_used["answerability"]["status"]=="ANSWERABLE"
    talk_about_ids={r["record_id"] for r in turn_talk_about["records"]}
    have_used_ids={r["record_id"] for r in turn_have_used["records"]}
    assert talk_about_ids==have_used_ids
    assert talk_about_ids, "both phrasings should surface the same non-empty set of external sources"


def test_other_papers_and_other_studies_phrasing_are_not_shadowed_by_library_broadening():
    # conversation.py's pre-existing "other papers"/"other studies" ->
    # cross_paper_inventory override (library_broadening) is a different,
    # older heuristic that fires on the same words the new external-
    # literature phrasing uses ("other papers have used X", "other studies
    # talk about X") -- it must defer to the more specific classification
    # parse_query_intent() already made, not silently overwrite it.
    library,backends=setup_library()
    for question in ("What other papers have used STEMCCA?","What other studies talk about STEMCCA?"):
        state=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
        turn=run_conversation_turn(question,state,library,backends)
        assert turn["intent"]["query_type"]=="external_literature",question
        assert turn["answerability"]["status"]=="ANSWERABLE"
        assert all(r["record_type"]=="external_evidence" for r in turn["records"])
    # The older sense (no verb tying "other" to literature engagement) must
    # still work as before.
    state=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
    turn=run_conversation_turn("What are other studies in my library?",state,library,backends)
    assert turn["intent"]["query_type"]=="cross_paper_inventory"


def test_generic_about_word_does_not_pull_in_unrelated_limitation_records():
    # Third instance of the same generic-word false positive found live in
    # this session: the bare word "about" is rare enough in this small
    # library's prose that document-frequency IDF misread it as topically
    # specific, pulling in unrelated papers' limitation records for any
    # question phrased with "...talk about X" / "...about X".
    library,backends=setup_library()
    matches=retrieve("What are other publications that talk about STEMCCA?",backends)
    assert all(m["record_type"]!="limitation" for m in matches)


def test_literature_query_sort_handles_mixed_string_and_int_year_records():
    # Real crash found live: external_literature retrieval can surface a
    # mix of external_evidence records (year stored as int) and the paper's
    # own matching paper/claim records (year stored as a raw string, e.g.
    # "2010") in the same ranked list -- the year-descending sort key must
    # not blow up on `-str`.
    library,backends=setup_library()
    somers=next(x for x in backends if x["paper_id"]=="Somers_2010_STEM_CELLS")
    intent=parse_query_intent("What are other publications that have used STEMCCA?",library)
    matches=retrieve("What are other publications that have used STEMCCA?",[somers],intent=intent)
    assert matches
    assert any(isinstance(m.get("year"),str) for m in matches), "test should exercise a string-year record"


def test_broad_paraphrase_stress_set_is_classified_as_external_literature():
    # The verb-enumeration approach ("...that have used/cited/built on X")
    # missed 59% of a 54-question stress test of natural paraphrases a
    # researcher might actually type (found live: "talk about" worked,
    # "have used" didn't, and there was no reason to expect those were the
    # only two gaps). Replaced with a structural trigger that matches the
    # SUBJECT phrase ("other/further/subsequent/prior/... publications/
    # papers/studies/research/literature/work", or a noun-first "is there
    # literature on X"/"has anyone else used X" construction) rather than
    # enumerating verbs. This locks in a representative sample of what the
    # stress test found now passes.
    library,_=setup_library()
    should_be_external=[
        "What other papers discuss STEMCCA?","What other papers mention STEMCCA?",
        "What other papers reference STEMCCA?","What other papers cite this work?",
        "What other papers build on STEMCCA?","What other studies replicate this finding?",
        "What other research corroborates this claim?","What other work explores STEMCCA?",
        "What other papers engage with STEMCCA?","What other studies examine STEMCCA?",
        "Is there any follow-up work on STEMCCA?","Is there subsequent research on STEMCCA?",
        "Are there recent papers on STEMCCA?","Are there any papers on STEMCCA?",
        "Is there literature on STEMCCA?","Who else has worked with STEMCCA?",
        "What prior literature exists for this claim?","Has this been cited elsewhere?",
        "Has this been discussed elsewhere?","Has anyone else used this cassette?",
        "Does the literature support this finding?","what papers have cited this?",
    ]
    for question in should_be_external:
        intent=parse_query_intent(question,library)
        assert intent.query_type=="external_literature",question


def test_broad_paraphrase_stress_set_negative_controls_are_unaffected():
    # Same stress test's negative-control half: ordinary factual/cross-
    # paper/independent-validation questions that share surface words
    # ("paper", "study", "used") with the new structural trigger but must
    # NOT be swept into external_literature.
    library,backends=setup_library()
    should_not_be_external=[
        "Which of those used single-cell data?",
        "what are the applications of STEMCCA?",
        "What experiments does this paper report?",
        "What claims does this study make?",
        "What methods did this work use?",
        "What is the sample size in this study?",
    ]
    for question in should_not_be_external:
        intent=parse_query_intent(question,library)
        assert intent.query_type!="external_literature",question
    for question,expected in (
        ("What other papers are in my library?","cross_paper_inventory"),
        ("Was it independently validated?","independent_validation"),
    ):
        state=ConversationState(selected_paper_ids=["Somers_2010_STEM_CELLS"])
        turn=run_conversation_turn(question,state,library,backends)
        assert turn["intent"]["query_type"]==expected,question


def test_broad_generic_word_stress_set_does_not_leak_limitation_method_or_resource_records():
    # A 115-word stress test of generic English words (discourse verbs,
    # generic nouns, connector words, general adjectives) not yet in STOP
    # found 28 that -- like "applications" and "about" before them --
    # clear the single-token specificity floor purely because they're rare
    # enough in this small 12-paper library to be misread as topically
    # specific, pulling in an unrelated paper's limitation/method/resource
    # record. This locks in that the whole set found live now returns
    # clean single-word results.
    library,backends=setup_library()
    generic_words=["associate","background","case","complete","component","content",
        "demonstrate","details","example","final","further","information","known",
        "later","link","normal","observe","overview","possible","provide","relate",
        "related","relevant","report","standard","supplementary","term","unknown"]
    for word in generic_words:
        matches=retrieve(word,backends)
        leaks=[m for m in matches if m.get("record_type") in {"limitation","method","resource"} and m.get("matched_keywords")==[word]]
        assert not leaks,f"'{word}' leaked: {leaks}"
