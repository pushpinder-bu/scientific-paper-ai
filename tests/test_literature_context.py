import json

from app.literature_context import build_claim_context, challenge_intents, challenge_queries, challenge_strength, component_context_queries, contextualize_claim, retrieval_manifest, scientific_relevance, search_representation, select_major_claims
from app.report_generator import _claim_directness_score, _field_context_lines


def claim(cid="C001", importance="central", kind="mechanistic", strength="strong"):
    return {"claim_id":cid,"claim":"Factor X increases outcome Y in model Z.","claim_importance":importance,"claim_type":kind,"claim_scope":"mechanism","evidence_strength":strength,"models":["model Z"],"conditions":[]}


class FixtureRetriever:
    def __init__(self, sources): self.sources=sources
    def search(self, query, limit): return self.sources[:limit]


def source(year, relationship, suffix):
    return {"title":"External study "+suffix,"authors":"A. Author","journal":"Journal","year":year,"doi":"10.1/"+suffix,"pmid":None,"source_url":"https://example.test/"+suffix,"retrieval_method":"fixture","source_text":"Direct result text.","relationship_to_claim":relationship}


def test_targeted_selects_only_major_claims():
    claims=[claim("C001","central"),claim("C002","major"),claim("C003","supporting")]
    assert [x["claim_id"] for x in select_major_claims(claims,"targeted")]==["C001","C002"]


def test_mixed_evidence_stays_mixed_and_axes_remain_separate():
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":"2010"}},"targeted",FixtureRetriever([source(2009,"SUPPORTING","a"),source(2018,"CONTRASTING","b")]))
    item=result["claims"][0]
    assert item["field_alignment"]=="MIXED"
    assert item["paper_evidence_strength"]=="STRONG"
    assert item["historical_context"]["status"]=="CONSISTENT"
    assert item["current_context"]["status"]=="MIXED"
    assert all(x.get("retrieval_method") for x in item["current_context"]["all_sources"])
    assert result["historical_cutoff_year"]==2010 and result["historical_window_years"]==0
    assert all(x["provider"]=="fixture" for x in item["search_provenance"])


def test_no_external_evidence_is_unresolved_not_contradictory():
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":2024}},"targeted",FixtureRetriever([]))
    assert result["claims"][0]["field_alignment"]=="NOVEL_OR_UNRESOLVED"
    assert result["claims"][0]["current_context"]["status"]=="INSUFFICIENT_EVIDENCE"


def test_novel_claim_is_decomposed_into_component_context_queries():
    c=claim();c.update({"claim":"Centenarian-derived iPSC neurons show proteostasis, UPR, mitochondrial, and neuronal resilience.","models":["human iPSC-derived cortical neurons"]})
    rep=search_representation(c);queries=component_context_queries(rep)
    assert any("exceptional longevity" in x for x in queries)
    assert any("proteostasis" in x for x in queries)
    assert rep["literature_decomposition"]["methodological_context"]==["iPSC reprogramming"]


def test_generic_component_overlap_is_rejected_but_model_context_is_separate():
    c=claim();c.update({"claim":"Centenarian-derived iPSC neurons show proteostasis resilience.","models":["human iPSC-derived neurons"]})
    rep=search_representation(c)
    assert rep["literature_decomposition"]["model_system_context"]==["human iPSC-derived neurons"]
    keep,_,_,_=scientific_relevance({"title":"Generic aging overview","source_text":"Aging is biologically complex.","retrieval_route":"component_context"},rep)
    assert not keep


def test_clinical_claim_is_selected_without_forcing_molecular_representation():
    clinical=claim(kind="clinical"); clinical.update({"claim_scope":"clinical_outcome","claim":"Talc improves successful pleurodesis by day 35.","models":["Adults with malignant pleural effusion"]})
    result=build_claim_context({"paper_id":"Bhatnagar","claims":[clinical]},{"paper_metadata":{"year":2018}},"targeted",FixtureRetriever([]))
    rep=result["claims"][0]["search_representation"]
    assert rep["claim_type"]=="clinical" and rep["biological_process"]=="clinical_outcome"


def test_retrieval_failure_is_incomplete_and_nonfatal():
    class Broken:
        def search(self,query,limit): raise TimeoutError()
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":2020}},"targeted",Broken())
    assert result["status"]=="incomplete" and result["warnings"]
    assert "incomplete" in result["claims"][0]["interpretation"].casefold()


def test_related_experimental_support_is_explicit_but_does_not_set_alignment():
    c=claim(); src=source(2022,"MENTION_ONLY","related")
    src.update({"source_type":"PRIMARY_EXPERIMENTAL","retrieval_route":"claim_search","retrieved_via":["PubMed"],"relevance_dimensions":{"unique_anchor_matches":["Platform-X"],"model_anchor_matches":[],"key_outcome_matches":["reprogramming","pluripotency"]}})
    result=build_claim_context({"paper_id":"P","claims":[c]},{"paper_metadata":{"year":2020}},"targeted",FixtureRetriever([src]))
    item=result["claims"][0]; retained=item["current_context"]["all_sources"][0]
    assert retained["evidence_level"]=="RELATED_SUPPORTING_EVIDENCE" and retained["relationship_to_claim"]=="SUPPORTING"
    assert item["current_context"]["evidence_counts"]["related_supporting"]==1
    assert item["field_alignment"]=="NOVEL_OR_UNRESOLVED"


def test_field_context_is_low_confidence_and_alignment_neutral():
    c=claim(); src=source(2022,"SUPPORTING","field"); src.update({"retrieval_route":"field_context","retrieved_via":["EuropePMC"]})
    result=build_claim_context({"paper_id":"P","claims":[c]},{"paper_metadata":{"year":2020}},"targeted",FixtureRetriever([src]))
    retained=result["claims"][0]["current_context"]["all_sources"][0]
    assert retained["evidence_level"]=="FIELD_CONTEXT" and retained["relationship_to_claim"]=="MENTION_ONLY" and retained["relationship_confidence"]<=.35
    assert result["claims"][0]["field_alignment"]=="NOVEL_OR_UNRESOLVED"


def test_process_claim_accepts_substantive_mechanistic_component_as_related():
    c={"claim_id":"C001","claim":"Differentiating multiciliated cells execute a nonproliferative cell-cycle-like multiciliation cycle.","claim_type":"descriptive","claim_scope":"cell_state","models":["Primary mouse tracheal epithelial cells"],"conditions":[]}
    source={"title":"Multicilin drives centriole biogenesis via E2f proteins","evidence_text":"In differentiating multiciliate cells, massive centriole assembly occurs in G0. Here we show that Multicilin and E2f activate genes required for centriole biogenesis while other cell cycle genes remain off.","source_type":"PRIMARY_EXPERIMENTAL","publication_subtype":"FULL_ARTICLE","retrieval_route":"paper_reference"}
    keep,_,reason,details=scientific_relevance(source,search_representation(c))
    assert keep and reason is None and details["suggested_evidence_level"]=="RELATED_SUPPORTING_EVIDENCE"
    assert details["substantive_experimental_evidence"] and "multiciliated_cell" in details["process_overlap_matches"]


def test_generic_cell_cycle_differentiation_does_not_pass_process_claim_gate():
    c={"claim_id":"C001","claim":"Differentiating multiciliated cells execute a nonproliferative cell-cycle-like multiciliation cycle.","claim_type":"descriptive","claim_scope":"cell_state","models":["Primary mouse tracheal epithelial cells"],"conditions":[]}
    source={"title":"Apoptosis during HL-60 differentiation and G0/G1 arrest","evidence_text":"We found cell cycle arrest during leukemia cell differentiation.","source_type":"PRIMARY_EXPERIMENTAL","publication_subtype":"FULL_ARTICLE","retrieval_route":"paper_reference"}
    keep,_,_,_=scientific_relevance(source,search_representation(c))
    assert not keep


def test_named_mechanistic_driver_retains_strict_anchor_requirement():
    c={"claim_id":"C003","claim":"E2F7 directly represses DNA-replication genes during multiciliated cell differentiation.","claim_type":"mechanistic","claim_scope":"mechanism","models":["Primary mouse tracheal epithelial cells"],"conditions":[]}
    rep=search_representation(c)
    assert rep["requires_driver_anchor"] and rep["claim_components"]["driver"]=="E2F7"
    keep,_,reason,_=scientific_relevance({"title":"Cyclin O controls multiciliated cell differentiation","evidence_text":"We show Cyclin O controls a cell-cycle variant in multiciliated cells.","source_type":"PRIMARY_EXPERIMENTAL","publication_subtype":"FULL_ARTICLE","retrieval_route":"citing_paper"},rep)
    assert not keep and reason=="NO_DRIVER_MATCH"


def test_post_publication_source_is_subsequent_not_historical():
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":2024}},"targeted",FixtureRetriever([source(2025,"SUPPORTING","later")]))
    item=result["claims"][0]
    assert not item["historical_context"]["all_sources"] and len(item["subsequent_context"]["all_sources"])==1


def test_same_year_without_exact_dates_is_temporally_unknown():
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":2024}},"targeted",FixtureRetriever([source(2024,"SUPPORTING","same")]))
    item=result["claims"][0]; retained=item["current_context"]["all_sources"][0]
    assert retained["temporal_relationship"]=="UNKNOWN_SAME_YEAR"
    assert not item["historical_context"]["all_sources"] and not item["subsequent_context"]["all_sources"]


def test_exact_dates_resolve_same_year_temporal_relationship():
    src=source(2024,"SUPPORTING","dated");src["publication_date"]="2024-05-01"
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":2024,"publication_date":"2024-06-01"}},"targeted",FixtureRetriever([src]))
    assert result["claims"][0]["current_context"]["all_sources"][0]["temporal_relationship"]=="HISTORICAL"


def test_production_empty_results_never_use_fixture_provenance():
    class ProductionEmpty:
        name="PubMed"
        def search(self,query,limit):return []
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":2024}},"targeted",ProductionEmpty())
    assert {x["provider"] for x in result["claims"][0]["search_provenance"]}=={"PubMed"}


def test_manifest_counts_have_distinct_consistent_semantics():
    class R(FixtureRetriever):
        name="fixture";queries=[];warnings=[];raw_count=2;cache=None
    retriever=R([source(2020,"SUPPORTING","a"),source(2021,"CONTRASTING","b")])
    result=build_claim_context({"paper_id":"P","claims":[claim()]},{"paper_metadata":{"year":2019}},"targeted",retriever)
    manifest=retrieval_manifest(result,retriever)
    assert manifest["raw_provider_hits"]==2
    assert manifest["retained_claim_source_instances"]==2 and manifest["retained_unique_sources"]==2
    assert manifest["retained_direct_unique"]==2 and manifest["retained_related_unique"]==0


def test_deep_review_context_caps_selected_sources_at_three():
    sources=[dict(source(2010+i,"MENTION_ONLY",str(i)),evidence_level="FIELD_CONTEXT",relationship_class="FIELD_CONTEXT",publication_subtype="FULL_ARTICLE",peer_review_status="peer_reviewed",scientific_relevance_score=i) for i in range(6)]
    package={"claims":[{"claim_id":"C001","claim_text":"Claim text.","field_alignment":"NOVEL_OR_UNRESOLVED","current_context":{"summary":"No direct replication.","all_sources":sources}}]}
    rendered="\n".join(_field_context_lines(package))
    assert "External study" not in rendered


def test_comparative_claim_report_ranking_prefers_cultured_comparator_evidence():
    context=json.load(open("tests/fixtures/lin2026/claim_context.json"))
    item=next(x for x in context["claims"] if x["claim_id"]=="C001")
    sources=item["current_context"]["all_sources"]
    strong_source=next(x for x in sources if (x.get("doi") or "").casefold()=="10.1/fixture-c001-historical")
    weak_source={"title":"Bone marrow delivery of adult CD34+ subsets","relevant_excerpt_or_summary":"Examined cultured HSC subsets.","evidence_level":"RELATED_SUPPORTING_EVIDENCE"}
    assert _claim_directness_score(item,strong_source)>_claim_directness_score(item,weak_source)
    rendered="\n".join(_field_context_lines(context))
    assert "Okafor" in rendered and "Bone marrow delivery" not in rendered
    assert "No independent study reproducing the complete comparison" in rendered


def test_marker_comparison_generates_claim_specific_challenge_intents():
    c=claim();c.update({"claim":"ITGA3 enrichment identifies functional cultured HSCs more effectively than CD49f enrichment.","claim_type":"marker"})
    rep=search_representation(c); intents=challenge_intents(rep); types={x["challenge_type"] for x in intents}
    assert {"DIRECT_CONTRADICTION","CONTEXT_DEPENDENCE","ALTERNATIVE_EXPLANATION","COMPARATOR_SUPPORT"} <= types
    assert any("CD49f" in x["counter_hypothesis"] for x in intents)
    assert all("contradict" not in x["query"].casefold() and "disprove" not in x["query"].casefold() for x in challenge_queries(rep,intents))


def test_cytokine_sufficiency_uses_mechanistic_intents_not_marker_language():
    c=claim();c.update({"claim":"Cytokine X treatment is sufficient to induce alveolar differentiation.","claim_type":"mechanistic"})
    intents=challenge_intents(search_representation(c))
    joined=" ".join(x["counter_hypothesis"]+" "+" ".join(x["search_concepts"]) for x in intents).casefold()
    assert "redundancy" in joined and "functional marker" not in joined and "marker performance" not in joined


def test_knockout_necessity_uses_alternative_pathway_and_context():
    c=claim();c.update({"claim":"Gene X knockout abolishes the phenotype, establishing necessity.","claim_type":"mechanistic"})
    intents=challenge_intents(search_representation(c));types={x["challenge_type"] for x in intents}
    assert {"DIRECT_CONTRADICTION","ALTERNATIVE_EXPLANATION","CONTEXT_DEPENDENCE"}<=types


def test_rescue_mechanism_does_not_activate_marker_template():
    c=claim();c.update({"claim":"Re-expression of Gene X rescues the knockout phenotype.","claim_type":"mechanistic"})
    intents=challenge_intents(search_representation(c))
    assert all(x["challenge_type"]!="ALTERNATIVE_MARKER_OR_MECHANISM" for x in intents)


def test_lin_claim_representation_and_challenge_queries_are_biologically_grounded():
    # Hand-authored claim rather than live outputs/Lin2026/scientific_claims.json:
    # outputs/ is gitignored and its C001 claim has since been reprocessed to a
    # different (also legitimate) claim about the same paper, so a fixed claim
    # id lookup against it no longer reliably points at an ITGA3-vs-CD49f
    # comparison. This claim exercises the same search_representation()/
    # challenge_queries() code paths deterministically.
    claims=[{
        "claim_id": "C001",
        "claim": "ITGA3-based sorting yields a higher frequency of functional long-term repopulating HSCs after xenotransplantation than CD49f sorting, measured as SCID-repopulating cell frequency in human mobilized peripheral blood CD34+ HSPCs.",
        "claim_type": "marker",
        "claim_scope": "model_performance",
        "models": ["Mobilized peripheral blood CD34+ HSPCs (adult donors)", "NSG xenotransplant recipients"],
        "conditions": ["Day-4 cultured cells"],
        "supporting_evidence": [{"evidence_type": "functional assay", "experiment": "xenotransplantation, limiting-dilution", "result": "Higher SCID-repopulating cell frequency for ITGA3-sorted cells."}],
        "experimental_contrasts": [{"additional_co_defining_variables": [{"group_a": ["EPCR", "CD133"], "group_b": ["CD38"]}]}],
    }]
    rep=search_representation(next(x for x in claims if x["claim_id"]=="C001"))
    assert rep["subject"]=="ITGA3" and rep["comparator"]=="CD49f"
    assert "hematopoietic stem cells" in rep["cell_type"]
    assert "mobilized peripheral blood" in rep["tissue"] and "human" in rep["species"]
    assert "xenotransplantation" in rep["assay_readout"] and "SCID-repopulating cell frequency" in rep["functional_endpoint"]
    queries=challenge_queries(rep,challenge_intents(rep))
    assert 10 <= len(queries) <= 30
    assert all(any(anchor.casefold() in q["query"].casefold() for anchor in ("HSC","HSPC","hematopoietic stem","CD34+")) for q in queries)
    comparator=[q for q in queries if q["challenge_type"]=="COMPARATOR_SUPPORT"]
    assert any(q["query"].startswith("CD49f ") and "ITGA3" not in q["query"] for q in comparator)
    assert {"EPCR","CD133","CD38"} <= set(rep["contrast_anchors"])
    assert all(any(q.get("alternative_attribution_anchor")==anchor for q in queries) for anchor in ("EPCR","CD133","CD38"))
    assert all(set(q["provider_queries"])=={"PubMed","EuropePMC","OpenAlex","Crossref"} for q in queries)


def test_challenge_provenance_and_context_dependence_are_preserved():
    c=claim(); src=source(2018,"CONTEXT_DEPENDENT","boundary")
    src.update({"retrieval_route":"critical_challenge","challenge_intent_type":"CONTEXT_DEPENDENCE","challenge_intent_id":"CH02","publication_subtype":"FULL_ARTICLE","peer_review_status":"peer_reviewed"})
    item=contextualize_claim(c,[src],2020)
    retained=item["current_context"]["all_sources"][0]
    assert retained["relationship_class"]=="CONTEXT_DEPENDENT"
    assert retained["challenge_type"]=="CONTEXT_SPECIFIC"
    assert item["field_alignment"]=="NOVEL_OR_UNRESOLVED"


def test_supporting_challenge_hit_is_not_misclassified_as_counterevidence():
    src=source(2018,"SUPPORTING","support");src.update({"retrieval_route":"critical_challenge","challenge_intent_type":"DIRECT_CONTRADICTION"})
    retained=contextualize_claim(claim(),[src],2020)["current_context"]["all_sources"][0]
    assert retained["relationship_class"]=="RELATED_SUPPORTING"
    assert "challenge_type" not in retained


def test_no_challenge_evidence_is_valid_and_strength_is_quality_aware():
    assert challenge_strength([],True)=="NONE_IDENTIFIED"
    weak=[{"challenge_type":"CONTEXT_SPECIFIC","relationship_class":"CONTEXT_DEPENDENT","evidence_weight":"ABSTRACT_ONLY","relationship_confidence":.4} for _ in range(8)]
    assert challenge_strength(weak,True)=="LIMITED"
    direct={"challenge_type":"FAILED_REPLICATION","relationship_class":"DIRECT_CONTRASTING","evidence_weight":"FULL","relationship_confidence":.9}
    assert challenge_strength([direct],True)=="MODERATE"


def test_search_expansion_is_skipped_without_an_api_key(monkeypatch):
    from app import literature_context as lc
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    rep = search_representation(claim(kind="mechanistic"))
    rep["claim_components"]["driver"] = "E2F7"
    before = json.loads(json.dumps(rep))
    lc._apply_claim_search_expansion(rep)
    assert rep["llm_suggested_queries"] == []
    rep.pop("llm_suggested_queries")
    assert rep == before


def test_search_expansion_merges_llm_terms_without_losing_regex_terms(monkeypatch):
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class FakeClient:
        def generate_structured(self, **kwargs):
            return (
                {
                    "driver_aliases": ["E2f7", "E2F-7"],
                    "synonyms": ["DNA replication licensing"],
                    "queries": ["E2F7 replication licensing repression"],
                },
                {"input_tokens": 10, "output_tokens": 10},
                "resp_1",
            )

    monkeypatch.setattr(lc, "LLMClient", lambda: FakeClient())
    c = {"claim_id": "C003", "claim": "E2F7 directly represses DNA-replication genes during multiciliated cell differentiation.", "claim_importance": "central", "claim_type": "mechanistic", "claim_scope": "mechanism", "evidence_strength": "strong", "models": ["Primary mouse tracheal epithelial cells"], "conditions": []}
    rep = search_representation(c)
    original_driver_terms = list(rep["claim_components"]["driver_terms"])
    lc._apply_claim_search_expansion(rep)
    assert set(original_driver_terms) <= set(rep["claim_components"]["driver_terms"])
    assert "E2f7" in rep["claim_components"]["driver_aliases"]
    assert "DNA replication licensing" in rep["outcome_terms"]
    assert rep["llm_suggested_queries"] == ["E2F7 replication licensing repression"]


def test_search_expansion_degrades_to_empty_on_llm_failure(monkeypatch):
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class BrokenClient:
        def generate_structured(self, **kwargs):
            raise RuntimeError("network unavailable")

    monkeypatch.setattr(lc, "LLMClient", lambda: BrokenClient())
    rep = search_representation(claim())
    before = json.loads(json.dumps(rep))
    lc._apply_claim_search_expansion(rep)
    assert rep["llm_suggested_queries"] == []
    for key in before:
        assert rep[key] == before[key]


def test_enrich_with_full_text_only_touches_top_n_pmcid_sources():
    from app import literature_context as lc

    class FakeFetcher:
        def __init__(self):
            self.calls = []

        def fetch_full_text(self, pmcid):
            self.calls.append(pmcid)
            return {"body_text": "Full text body for " + pmcid}

    high = {"pmcid": "PMC1", "scientific_relevance_score": 10, "evidence_text": "abstract one"}
    low_no_pmc = {"pmcid": None, "scientific_relevance_score": 5, "evidence_text": "abstract two"}
    fetcher = FakeFetcher()
    result = lc._enrich_with_full_text([high, low_no_pmc], {}, fetcher, top_n=5)
    assert result[0]["full_text_mined"] is True
    assert "Full text body for PMC1" in result[0]["evidence_text"]
    assert "full_text_mined" not in result[1]
    assert fetcher.calls == ["PMC1"]


def test_enrich_with_full_text_is_a_noop_without_a_fetcher():
    from app import literature_context as lc

    source = {"pmcid": "PMC1", "scientific_relevance_score": 10, "evidence_text": "abstract"}
    result = lc._enrich_with_full_text([source], {}, None)
    assert result[0] == {"pmcid": "PMC1", "scientific_relevance_score": 10, "evidence_text": "abstract"}


def test_enrich_with_full_text_ranks_by_relevance_before_the_top_n_cutoff():
    from app import literature_context as lc

    class FakeFetcher:
        def __init__(self):
            self.calls = []

        def fetch_full_text(self, pmcid):
            self.calls.append(pmcid)
            return {"body_text": "body"}

    weak = {"pmcid": "PMC-weak", "scientific_relevance_score": 1, "evidence_text": ""}
    strong = {"pmcid": "PMC-strong", "scientific_relevance_score": 99, "evidence_text": ""}
    fetcher = FakeFetcher()
    lc._enrich_with_full_text([weak, strong], {}, fetcher, top_n=1)
    assert fetcher.calls == ["PMC-strong"]


def test_enrich_with_full_text_skips_a_source_explicitly_flagged_subscription_required():
    # Europe PMC's own isOpenAccess:N record has no public PDF at the render
    # URL this fetcher targets, so attempting it would only ever waste a
    # request -- confirmed against real, currently-retrieved articles rather
    # than assumed.
    from app import literature_context as lc

    class FetcherThatMustNotBeCalled:
        def fetch_full_text(self, pmcid):
            raise AssertionError("must not fetch a subscription-required source")

    closed = {"pmcid": "PMC1", "scientific_relevance_score": 10, "evidence_text": "abstract", "is_open_access": False}
    result = lc._enrich_with_full_text([closed], {}, FetcherThatMustNotBeCalled(), top_n=5)
    assert "full_text_mined" not in result[0]


def test_enrich_with_full_text_attempts_a_source_with_unknown_open_access_status():
    # A source retrieved via a provider that doesn't report isOpenAccess (e.g.
    # PubMed alone) has no explicit False -- it's still worth a best-effort try.
    from app import literature_context as lc

    class FakeFetcher:
        def fetch_full_text(self, pmcid):
            return {"body_text": "body text"}

    unknown = {"pmcid": "PMC1", "scientific_relevance_score": 10, "evidence_text": "abstract"}
    result = lc._enrich_with_full_text([unknown], {}, FakeFetcher(), top_n=5)
    assert result[0]["full_text_mined"] is True


def _itga3_rep():
    from app.literature_context import search_representation
    c = claim()
    c.update({"claim": "ITGA3 enrichment identifies functional cultured HSCs more effectively than CD49f enrichment.", "claim_type": "marker"})
    return search_representation(c)


def test_confound_candidates_is_skipped_without_an_api_key(monkeypatch):
    from app import literature_context as lc
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert lc._confound_candidates(_itga3_rep()) == []


def test_confound_candidates_is_skipped_without_a_subject_or_system(monkeypatch):
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class FakeClient:
        def generate_structured(self, **kwargs):
            raise AssertionError("must not call the LLM when there is no subject/system to ground the question")

    monkeypatch.setattr(lc, "LLMClient", lambda: FakeClient())
    generic_rep = search_representation(claim())
    assert generic_rep.get("subject") == "" or not generic_rep.get("cell_type")
    assert lc._confound_candidates(generic_rep) == []


def test_confound_candidates_returns_llm_proposed_entities_excluding_focal_terms(monkeypatch):
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class FakeClient:
        def generate_structured(self, **kwargs):
            assert "ITGA3" in kwargs["user_prompt"] and "CD49f" in kwargs["user_prompt"]
            return (
                {"candidates": [
                    {"entity": "EPCR", "rationale": "EPCR marks cultured long-term HSCs independent of ITGA3."},
                    {"entity": "ITGA3", "rationale": "restates the subject and must be filtered out"},
                    {"entity": "CD49f", "rationale": "restates the comparator and must be filtered out"},
                ]},
                {"input_tokens": 5, "output_tokens": 5},
                "resp_1",
            )

    monkeypatch.setattr(lc, "LLMClient", lambda: FakeClient())
    candidates = lc._confound_candidates(_itga3_rep())
    assert [c["entity"] for c in candidates] == ["EPCR"]
    assert "independent of ITGA3" in candidates[0]["rationale"]


def test_confound_candidates_degrades_to_empty_on_llm_failure(monkeypatch):
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class BrokenClient:
        def generate_structured(self, **kwargs):
            raise RuntimeError("network unavailable")

    monkeypatch.setattr(lc, "LLMClient", lambda: BrokenClient())
    assert lc._confound_candidates(_itga3_rep()) == []


def test_confound_candidates_samples_the_llm_multiple_times_and_merges_results(monkeypatch):
    # A single LLM sample of "what else could confound this" is unreliable --
    # which well-established confound gets named first is somewhat random
    # from one run to the next. This asks the same question independently
    # several times and merges the results, so an entity multiple samples
    # converge on (even under different aliases, like "EPCR" vs
    # "PROCR (EPCR, CD201)") is ranked ahead of one only a single sample
    # happened to guess.
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    responses = [
        {"candidates": [
            {"entity": "EPCR", "rationale": "EPCR marks cultured long-term HSCs independent of ITGA3."},
            {"entity": "CXCR4", "rationale": "CXCR4 governs HSC retention and could co-vary."},
        ]},
        {"candidates": [
            {"entity": "PROCR (EPCR, CD201)", "rationale": "PROCR/EPCR is a well-established co-marker in this system."},
        ]},
        {"candidates": [
            {"entity": "EPCR", "rationale": "EPCR marks cultured long-term HSCs independent of ITGA3."},
            {"entity": "THY1", "rationale": "THY1 marks a primitive HSC subset."},
        ]},
    ]

    class FakeClient:
        calls = []

        def generate_structured(self, **kwargs):
            FakeClient.calls.append(kwargs)
            return (responses[len(FakeClient.calls) - 1], {}, f"resp_{len(FakeClient.calls)}")

    monkeypatch.setattr(lc, "LLMClient", lambda: FakeClient())
    candidates = lc._confound_candidates(_itga3_rep())

    assert len(FakeClient.calls) == 3
    assert candidates[0]["entity"] == "PROCR (EPCR, CD201)"
    assert candidates[0]["proposed_by_samples"] == 3
    remaining = {c["entity"]: c["proposed_by_samples"] for c in candidates[1:]}
    assert remaining == {"CXCR4": 1, "THY1": 1}


def test_confound_candidates_keeps_results_from_samples_that_succeed_when_others_fail(monkeypatch):
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class FlakyClient:
        calls = 0

        def generate_structured(self, **kwargs):
            FlakyClient.calls += 1
            if FlakyClient.calls < 3:
                raise RuntimeError("transient network error")
            return ({"candidates": [{"entity": "EPCR", "rationale": "known co-marker"}]}, {}, "resp_3")

    monkeypatch.setattr(lc, "LLMClient", lambda: FlakyClient())
    candidates = lc._confound_candidates(_itga3_rep())
    assert [c["entity"] for c in candidates] == ["EPCR"]
    assert candidates[0]["proposed_by_samples"] == 1


def test_apply_confound_expansion_sets_confound_candidates_on_rep(monkeypatch):
    from app import literature_context as lc
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class FakeClient:
        def generate_structured(self, **kwargs):
            return ({"candidates": [{"entity": "EPCR", "rationale": "known co-marker"}]}, {}, "resp_1")

    monkeypatch.setattr(lc, "LLMClient", lambda: FakeClient())
    rep = _itga3_rep()
    lc._apply_confound_expansion(rep)
    assert len(rep["confound_candidates"]) == 1
    assert rep["confound_candidates"][0]["entity"] == "EPCR"
    assert rep["confound_candidates"][0]["rationale"] == "known co-marker"


def test_challenge_intents_folds_in_confound_candidates_as_their_own_type():
    rep = _itga3_rep()
    rep["confound_candidates"] = [{"entity": "EPCR", "rationale": "EPCR marks cultured long-term HSCs independent of ITGA3."}]
    intents = challenge_intents(rep)
    confound = next((x for x in intents if x["challenge_type"] == "CONFOUNDING_VARIABLE"), None)
    assert confound is not None
    assert "EPCR" in confound["counter_hypothesis"] and "ITGA3" in confound["counter_hypothesis"]
    assert "EPCR marks cultured long-term HSCs" in confound["counter_hypothesis"]
    assert confound["search_concepts"][0] == "EPCR"


def test_challenge_intents_confound_candidates_are_not_dropped_by_the_cap():
    # A marker claim alone already produces 5 base intents (4 marker-specific +
    # COMPARATOR_SUPPORT); before the cap was raised, confound intents added
    # after that would have been silently truncated away by intents[:5].
    rep = _itga3_rep()
    baseline_count = len(challenge_intents(rep))
    assert baseline_count == 5
    rep["confound_candidates"] = [{"entity": "EPCR", "rationale": "x"}]
    intents = challenge_intents(rep)
    assert len(intents) == baseline_count + 1
    assert any(x["challenge_type"] == "CONFOUNDING_VARIABLE" for x in intents)


def test_challenge_intents_keeps_all_five_merged_confound_candidates_not_just_the_first_three():
    # _confound_candidates() can return up to CONFOUND_MAX_MERGED_CANDIDATES
    # (5) ranked by sample agreement. This previously silently truncated to
    # the top 3 here, which is exactly how a real, 2-of-3-samples confound
    # (EPCR, ranked 4th behind three candidates tied at 3-of-3) never got a
    # search generated for it at all -- dropped one step before the query
    # that would have found it was ever built, even though the ensemble had
    # already done its job of surfacing it as a real candidate.
    from app.literature_context import CONFOUND_MAX_MERGED_CANDIDATES
    rep = _itga3_rep()
    rep["confound_candidates"] = [
        {"entity": f"CANDIDATE_{i}", "rationale": "x", "proposed_by_samples": 3}
        for i in range(CONFOUND_MAX_MERGED_CANDIDATES)
    ]
    intents = challenge_intents(rep)
    confound_intents = [x for x in intents if x["challenge_type"] == "CONFOUNDING_VARIABLE"]
    assert len(confound_intents) == CONFOUND_MAX_MERGED_CANDIDATES
    assert {x["search_concepts"][0] for x in confound_intents} == {f"CANDIDATE_{i}" for i in range(CONFOUND_MAX_MERGED_CANDIDATES)}


def test_challenge_intents_without_confound_candidates_is_unchanged():
    rep = _itga3_rep()
    intents = challenge_intents(rep)
    assert all(x["challenge_type"] != "CONFOUNDING_VARIABLE" for x in intents)


def test_challenge_queries_generates_queries_naming_the_confound_entity():
    rep = _itga3_rep()
    rep["confound_candidates"] = [{"entity": "EPCR", "rationale": "known co-marker"}]
    intents = challenge_intents(rep)
    queries = challenge_queries(rep, intents)
    confound_queries = [q for q in queries if q["challenge_type"] == "CONFOUNDING_VARIABLE"]
    assert confound_queries
    assert all("EPCR" in q["query"] for q in confound_queries)


def test_scientific_relevance_accepts_a_confound_source_that_never_mentions_the_claims_own_anchors():
    # This is the exact real-world case the confound mechanism exists for: a
    # source about a DIFFERENT marker (EPCR) in the same system, which by
    # construction has zero overlap with the claim's own anchors (ITGA3,
    # CD49f). Testing it against those anchors -- the ordinary path -- rejects
    # it for being on-topic in the way a confound candidate is supposed to be.
    rep = _itga3_rep()
    source = {
        "title": "EPCR expression marks UM171-expanded CD34+ cord blood stem cells",
        "evidence_text": "EPCR (CD201) expression identifies a population of human cord blood CD34+ hematopoietic stem and progenitor cells expanded ex vivo with UM171 that retains long-term repopulating and SCID-repopulating cell activity, providing a functional marker for expanded human HSCs during culture.",
        "retrieval_route": "critical_challenge", "challenge_intent_type": "CONFOUNDING_VARIABLE", "confound_entity": "PROCR (EPCR, CD201)",
    }
    keep, score, reason, details = scientific_relevance(source, rep)
    assert keep is True
    assert reason is None
    assert details["confound_entity_match"] is True
    assert details["suggested_evidence_level"] == "RELATED_SUPPORTING_EVIDENCE"


def test_scientific_relevance_rejects_a_confound_source_that_never_discusses_the_entity():
    rep = _itga3_rep()
    source = {
        "title": "An unrelated review of transcription factor biology",
        "evidence_text": "This review covers general transcription factor mechanisms without discussing any specific hematopoietic marker.",
        "retrieval_route": "critical_challenge", "challenge_intent_type": "CONFOUNDING_VARIABLE", "confound_entity": "PROCR (EPCR, CD201)",
    }
    keep, score, reason, details = scientific_relevance(source, rep)
    assert keep is False
    assert reason == "CONFOUND_ENTITY_NOT_DISCUSSED"


def test_scientific_relevance_rejects_a_confound_source_in_the_wrong_biological_system():
    # The entity is discussed, but not in this claim's system -- e.g. the real
    # "EPCR in Wound Healing" near-miss from a live run: a true EPCR paper
    # that has nothing to do with hematopoietic stem cells.
    rep = _itga3_rep()
    source = {
        "title": "EPCR in Wound Healing: Mechanisms of Action and Therapeutic Potential",
        "evidence_text": "EPCR signaling promotes keratinocyte migration and dermal wound closure through activated protein C.",
        "retrieval_route": "critical_challenge", "challenge_intent_type": "CONFOUNDING_VARIABLE", "confound_entity": "PROCR (EPCR, CD201)",
    }
    keep, score, reason, details = scientific_relevance(source, rep)
    assert keep is False
    assert reason == "WRONG_BIOLOGICAL_CONTEXT"
    assert details["confound_entity_match"] is True


def test_scientific_relevance_confound_branch_only_applies_to_confounding_variable_sources():
    # A source tagged with a different challenge type (or none at all) that
    # happens to carry a confound_entity field must still go through the
    # ordinary anchor-based test -- this branch is scoped narrowly.
    rep = _itga3_rep()
    source = {
        "title": "Some unrelated paper",
        "evidence_text": "Generic text with no claim-relevant anchors at all.",
        "retrieval_route": "critical_challenge", "challenge_intent_type": "ALTERNATIVE_MARKER_OR_MECHANISM", "confound_entity": "PROCR (EPCR, CD201)",
    }
    keep, score, reason, details = scientific_relevance(source, rep)
    assert "confound_entity_match" not in details
