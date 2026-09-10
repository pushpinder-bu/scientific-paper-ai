import json

import pytest

from app import entity_index as ei
from app.query.conversation import ConversationState, run_conversation_turn
from app.query.grounding import ground_entity, record_supports_entity
from app.query.library import discover_library, generate_paper_index, load_paper_backend
from app.query.intent import parse_query_intent
from app.query.retrieval import records_from_backend, retrieve


def _claims_doc(claims):
    return {"claims": claims}


def _evidence_doc(major_findings):
    return {"evidence": {"major_findings": major_findings}}


def test_extract_entities_returns_empty_without_claims_or_findings():
    assert ei.extract_entities("P1", {}, {}) == []
    assert ei.extract_entities("P1", {"claims": []}, {"evidence": {}}) == []


def test_extract_entities_calls_llm_once_with_claim_and_finding_text_and_parses_result(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    calls = []

    class FakeClient:
        def generate_structured(self, **kwargs):
            calls.append(kwargs)
            assert "C001" in kwargs["user_prompt"]
            assert "F1" in kwargs["user_prompt"]
            assert kwargs["task"] == "entity_index_extraction"
            return (
                {"entities": [
                    {
                        "canonical_symbol": "CD38",
                        "aliases": [],
                        "entity_type": "cell_surface_marker",
                        "roles_summary": "Marker whose loss tracks culture-induced stemness drift.",
                        "mentions": [
                            {"source_type": "claim", "source_id": "C001", "role": "measured_marker", "context": "CD38 downregulated after 4 days"},
                        ],
                    },
                ]},
                {"input_tokens": 5, "output_tokens": 5},
                "resp_1",
            )

    monkeypatch.setattr(ei, "LLMClient", lambda: FakeClient())
    claims = _claims_doc([{"claim_id": "C001", "claim": "Culture reduces CD38 expression.", "supporting_evidence": [{"source": "Fig1", "result": "CD38 downregulated after 4 days"}]}])
    findings = _evidence_doc([{"finding_id": "F1", "finding": "CD38 falls with culture.", "quantitative_summary": "CD38 down 3-fold."}])
    entities = ei.extract_entities("P1", claims, findings)
    assert len(calls) == 1
    assert len(entities) == 1
    assert entities[0]["canonical_symbol"] == "CD38"
    assert entities[0]["mention_count"] == 1


def test_extract_entities_merges_llm_returned_aliases_into_one_entity(monkeypatch):
    # Even with the canonicalization instruction in the prompt, the LLM
    # might still return the same entity twice under names that share an
    # alias token (e.g. one item's own alias "EPCR" and another item's
    # canonical_symbol "EPCR"). The post-hoc merge -- the same
    # _confound_entity_variants-style token clustering used for confound
    # candidates -- must catch that shared-token case (it cannot invent a
    # link between two entirely disjoint symbols with no shared alias, the
    # same boundary confound candidate clustering has).
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class FakeClient:
        def generate_structured(self, **kwargs):
            return (
                {"entities": [
                    {
                        "canonical_symbol": "PROCR",
                        "aliases": ["EPCR"],
                        "entity_type": "cell_surface_marker",
                        "roles_summary": "Marks long-term HSCs.",
                        "mentions": [{"source_type": "claim", "source_id": "C001", "role": "comparator_marker", "context": "PROCR+ cells"}],
                    },
                    {
                        "canonical_symbol": "EPCR",
                        "aliases": ["CD201"],
                        "entity_type": "cell_surface_marker",
                        "roles_summary": "Same marker referenced by its common alias.",
                        "mentions": [{"source_type": "finding", "source_id": "F1", "role": "measured_marker", "context": "CD201 expression tracked"}],
                    },
                ]},
                {"input_tokens": 5, "output_tokens": 5},
                "resp_1",
            )

    monkeypatch.setattr(ei, "LLMClient", lambda: FakeClient())
    claims = _claims_doc([{"claim_id": "C001", "claim": "PROCR+ cells retain stemness."}])
    findings = _evidence_doc([{"finding_id": "F1", "finding": "CD201 expression tracked over culture."}])
    entities = ei.extract_entities("P1", claims, findings)
    assert len(entities) == 1
    merged = entities[0]
    assert merged["canonical_symbol"] == "PROCR"
    assert set(merged["aliases"]) == {"EPCR", "CD201"}
    assert merged["mention_count"] == 2
    assert {m["source_id"] for m in merged["mentions"]} == {"C001", "F1"}


def test_extract_entities_propagates_llm_failure_rather_than_swallowing_it(monkeypatch):
    # Unlike the best-effort confound-candidate expansion, this is invoked
    # explicitly by scripts/generate_entity_index.py against one paper at a
    # time -- a real failure should surface, not silently produce [].
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class BrokenClient:
        def generate_structured(self, **kwargs):
            raise RuntimeError("network unavailable")

    monkeypatch.setattr(ei, "LLMClient", lambda: BrokenClient())
    with pytest.raises(RuntimeError):
        ei.extract_entities("P1", _claims_doc([{"claim_id": "C001", "claim": "X regulates Y."}]), {})


def test_generate_entity_index_writes_file_with_sequential_entity_ids_and_schema(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class FakeClient:
        def generate_structured(self, **kwargs):
            return (
                {"entities": [
                    {"canonical_symbol": "SPI1", "aliases": [], "entity_type": "gene_or_protein", "roles_summary": "Upregulated myeloid TF.", "mentions": [{"source_type": "claim", "source_id": "C001", "role": "measured_marker", "context": "SPI1 up"}]},
                    {"canonical_symbol": "CD38", "aliases": [], "entity_type": "cell_surface_marker", "roles_summary": "Downregulated marker.", "mentions": [{"source_type": "claim", "source_id": "C001", "role": "measured_marker", "context": "CD38 down"}, {"source_type": "claim", "source_id": "C001", "role": "biomarker_readout", "context": "CD38 also used as clinical readout"}]},
                ]},
                {"input_tokens": 5, "output_tokens": 5},
                "resp_1",
            )

    monkeypatch.setattr(ei, "LLMClient", lambda: FakeClient())
    paper_dir = tmp_path / "P1"
    paper_dir.mkdir()
    (paper_dir / "scientific_claims.json").write_text(json.dumps({"claims": [{"claim_id": "C001", "claim": "SPI1 rises, CD38 falls."}]}))
    (paper_dir / "paper_evidence.json").write_text(json.dumps({"evidence": {}}))
    output = paper_dir / "entities.json"
    index = ei.generate_entity_index(paper_dir, output)
    assert index["schema_version"] == ei.ENTITY_INDEX_SCHEMA_VERSION
    assert index["paper_id"] == "P1"
    # CD38 has 2 distinct mentions vs SPI1's 1, so it ranks first; entity_id
    # is assigned only after that ranking.
    assert [e["canonical_symbol"] for e in index["entities"]] == ["CD38", "SPI1"]
    assert [e["entity_id"] for e in index["entities"]] == ["E001", "E002"]
    on_disk = json.loads(output.read_text())
    assert on_disk == index


def _backend_with_entity_index():
    return {
        "paper_index": {"paper_id": "P1", "display_name": "P1"},
        "paper_evidence": {"evidence": {}},
        "scientific_claims": {"claims": [
            {"claim_id": "C001", "claim": "PROCR-positive HSCs retain stemness after culture.", "supporting_evidence": [], "alternative_interpretations": [], "missing_evidence": [], "public_data": []},
        ]},
        "experiments": {"experiments": []},
        "paper_finding_evidence_map": {"findings": []},
        "query_readiness": {},
        "public_resources": {},
        "analysis_results": [],
        "entities": {"schema_version": "1.0", "paper_id": "P1", "entities": [
            {"entity_id": "E001", "canonical_symbol": "PROCR", "aliases": ["EPCR", "CD201"], "entity_type": "cell_surface_marker", "roles_summary": "Marks long-term HSCs.", "mentions": [{"source_type": "claim", "source_id": "C001", "role": "comparator_marker", "context": "PROCR-positive HSCs retain stemness"}], "mention_count": 1},
        ]},
    }


def test_records_from_backend_produces_entity_records():
    records = records_from_backend(_backend_with_entity_index())
    entity_records = [r for r in records if r["record_type"] == "entity"]
    assert len(entity_records) == 1
    assert entity_records[0]["canonical_symbol"] == "PROCR"
    assert entity_records[0]["aliases"] == ["EPCR", "CD201"]


def test_ground_entity_resolves_alias_via_entity_index():
    # The exact gap this feature closes: the claim text only ever says
    # "PROCR", so a query for "EPCR" cannot be found by substring matching
    # alone -- it needs the entity index's alias list to bridge the two.
    backend = _backend_with_entity_index()
    status, supported = ground_entity([backend], "EPCR")
    assert status == "ENTITY_SUPPORTED"
    assert any(r["record_type"] == "claim" and r["record_id"] == "C001" for r in supported)


def test_ground_entity_without_entity_index_misses_the_alias():
    # Baseline showing the gap actually exists prior to the fix: with no
    # entities.json for this paper, "EPCR" is neither supported nor even
    # mentioned, because the claim text never literally contains it.
    backend = _backend_with_entity_index()
    backend["entities"] = {}
    status, supported = ground_entity([backend], "EPCR")
    assert status == "ENTITY_ABSENT"
    assert supported == []


def test_ground_entity_direct_substring_match_is_unaffected_by_entity_index():
    backend = _backend_with_entity_index()
    status, supported = ground_entity([backend], "PROCR")
    assert status == "ENTITY_SUPPORTED"
    assert record_supports_entity(supported[0], "PROCR")


def test_ground_entity_does_not_duplicate_a_record_matched_both_ways():
    backend = _backend_with_entity_index()
    status, supported = ground_entity([backend], "PROCR")
    claim_records = [r for r in supported if r["record_type"] == "claim" and r["record_id"] == "C001"]
    assert len(claim_records) == 1


def test_retrieve_excludes_entity_records_by_default_but_includes_when_requested():
    # Entity records are a canonicalization index, not narrative evidence --
    # they should not crowd out real claim/experiment records in ordinary
    # free-text retrieval, but must still be reachable explicitly.
    backend = _backend_with_entity_index()
    default = retrieve("PROCR", [backend])
    assert not any(r["record_type"] == "entity" for r in default)
    explicit = retrieve("PROCR", [backend], record_types=["entity"])
    assert explicit and all(r["record_type"] == "entity" for r in explicit)


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def _labeled(x):
    return {"raw_label": x, "raw_labels": [x], "normalized_labels": [x]}


def test_run_conversation_turn_resolves_entity_alias_through_ground_entity(tmp_path):
    # End-to-end regression test for a real bug found while wiring this up:
    # run_conversation_turn used to re-filter retrieve()'s keyword-matched
    # records by a literal substring test on the raw query term, discarding
    # the alias-resolved evidence ground_entity() had just found. A query
    # for "EPCR" against a paper that only ever writes "PROCR" must still
    # surface that paper's claim.
    paper_dir = tmp_path / "P1"
    _write(paper_dir / "paper_evidence.json", {"evidence": {"paper_metadata": {"title": "T", "authors": ["A"], "year": "2024", "journal": "J", "doi": None, "paper_type": "basic_science"}, "limitations": [], "methods": []}})
    _write(paper_dir / "experimental_context.json", {"species": [_labeled("Homo sapiens")], "cell_types": [], "tissues": [], "assays": []})
    _write(paper_dir / "experiments.json", {"experiments": []})
    _write(paper_dir / "scientific_claims.json", {"claims": [{"claim_id": "C001", "claim": "PROCR-positive HSCs retain stemness after culture.", "supporting_evidence": [], "alternative_interpretations": [], "missing_evidence": [], "public_data": []}]})
    _write(paper_dir / "paper_finding_evidence_map.json", {"findings": []})
    _write(paper_dir / "query_readiness.json", {"analysis_policy": "off", "ready_for_query": True, "claim_experiment_graph": {"claim_to_experiments": {}, "experiment_to_claims": {}}, "checks": {}})
    _write(paper_dir / "entities.json", {"schema_version": "1.0", "paper_id": "P1", "entities": [
        {"entity_id": "E001", "canonical_symbol": "PROCR", "aliases": ["EPCR", "CD201"], "entity_type": "cell_surface_marker", "roles_summary": "Marks long-term HSCs.", "mentions": [{"source_type": "claim", "source_id": "C001", "role": "comparator_marker", "context": "PROCR-positive HSCs retain stemness"}], "mention_count": 1},
    ]})
    generate_paper_index(paper_dir, paper_dir / "paper_index.json")

    library = discover_library(tmp_path, auto_index=False)
    backends = [load_paper_backend(x) for x in library]
    state = ConversationState(selected_paper_ids=["P1"])
    turn = run_conversation_turn("What role does EPCR have in the study?", state, library, backends)
    assert turn["intent"]["entity_grounding_status"] == "ENTITY_SUPPORTED"
    assert turn["records"] and any(r.get("record_id") == "C001" for r in turn["records"])



def test_ground_entity_mention_resolution_does_not_leak_across_papers_on_claim_id_collision():
    # Claim ids are only unique *within* a paper (every paper numbers its
    # own claims starting at C001), so two unrelated papers commonly share
    # a claim id. The entity index's mentions list names a bare source_id,
    # so resolving it must stay scoped to the entity's own paper -- not
    # silently resolve to a same-numbered claim belonging to a different
    # paper that happens to be searched at the same time.
    backend_a = _backend_with_entity_index()  # paper_id "P1"; PROCR entity mentions claim C001.
    backend_b = {
        "paper_index": {"paper_id": "P2", "display_name": "P2"},
        "paper_evidence": {"evidence": {}},
        "scientific_claims": {"claims": [
            {"claim_id": "C001", "claim": "Unrelated finding about a completely different pathway.", "supporting_evidence": [], "alternative_interpretations": [], "missing_evidence": [], "public_data": []},
        ]},
        "experiments": {"experiments": []},
        "paper_finding_evidence_map": {"findings": []},
        "query_readiness": {},
        "public_resources": {},
        "analysis_results": [],
        "entities": {},
    }
    status, supported = ground_entity([backend_a, backend_b], "EPCR")
    assert status == "ENTITY_SUPPORTED"
    assert all(r.get("paper_id") != "P2" for r in supported)
    assert any(r.get("paper_id") == "P1" and r.get("record_id") == "C001" for r in supported)


def _paper_with_entity_vocabulary(tmp_path, paper_id, canonical_symbol, entity_type, claim_text):
    paper_dir = tmp_path / paper_id
    _write(paper_dir / "paper_evidence.json", {"evidence": {"paper_metadata": {"title": "T", "authors": ["A"], "year": "2024", "journal": "J", "doi": None, "paper_type": "basic_science"}, "limitations": [], "methods": []}})
    _write(paper_dir / "experimental_context.json", {"species": [_labeled("Homo sapiens")], "cell_types": [], "tissues": [], "assays": []})
    _write(paper_dir / "experiments.json", {"experiments": []})
    _write(paper_dir / "scientific_claims.json", {"claims": [{"claim_id": "C001", "claim": claim_text, "supporting_evidence": [], "alternative_interpretations": [], "missing_evidence": [], "public_data": []}]})
    _write(paper_dir / "paper_finding_evidence_map.json", {"findings": []})
    _write(paper_dir / "query_readiness.json", {"analysis_policy": "off", "ready_for_query": True, "claim_experiment_graph": {"claim_to_experiments": {}, "experiment_to_claims": {}}, "checks": {}})
    _write(paper_dir / "entities.json", {"schema_version": "1.0", "paper_id": paper_id, "entities": [
        {"entity_id": "E001", "canonical_symbol": canonical_symbol, "aliases": [], "entity_type": entity_type, "roles_summary": "Synthetic test entity.", "mentions": [{"source_type": "claim", "source_id": "C001", "role": "regulator", "context": claim_text}], "mention_count": 1},
    ]})
    generate_paper_index(paper_dir, paper_dir / "paper_index.json")
    return paper_dir


def test_parse_query_intent_recognizes_known_entity_regardless_of_phrasing(tmp_path):
    # Regression test for the reported bug: "What is the role of kmt2d?"
    # (lowercase, so the identifiers=[A-Z...] regex finds nothing) used to
    # fall through with target_entity left unset, silently degrading to
    # noisy generic retrieval. The library's own entity_vocabulary (built
    # from entities.json by app.query.library.generate_paper_index) should
    # be enough to recognize the question regardless of casing or phrasing.
    _paper_with_entity_vocabulary(tmp_path, "P1", "KMT2D", "gene_or_protein", "KMT2D loss disrupts chromatin-transcription timing.")
    library = discover_library(tmp_path, auto_index=False)
    intent = parse_query_intent("What is the role of kmt2d?", library)
    assert intent.target_entity == "KMT2D"
    assert intent.entity_type == "gene"
    assert intent.entity_grounding_required is True


def test_parse_query_intent_recognizes_known_entity_in_arbitrary_phrasing_not_covered_by_any_pattern(tmp_path):
    # None of the hand-written phrase patterns ("role of", "effect does...
    # have", etc.) match "How is X useful?" -- this is the second reported
    # example. As long as the entity is in the library's vocabulary, the
    # question should still resolve without needing a new phrase pattern.
    _paper_with_entity_vocabulary(tmp_path, "P1", "NKX2-1", "transcription_factor", "iAEOs express NKX2-1 by immunofluorescence.")
    library = discover_library(tmp_path, auto_index=False)
    intent = parse_query_intent("How is NKX2-1 useful?", library)
    assert intent.target_entity == "NKX2-1"
    assert intent.entity_type == "gene"
    assert intent.entity_grounding_required is True


def test_parse_query_intent_phrase_pattern_path_is_unaffected_when_no_vocabulary_exists(tmp_path):
    # Backward compatibility: a paper with no entities.json (entity_vocabulary
    # is then {}) must still resolve target_entity through the pre-existing
    # phrase-pattern path exactly as before this feature existed.
    paper_dir = tmp_path / "P1"
    _write(paper_dir / "paper_evidence.json", {"evidence": {"paper_metadata": {"title": "T", "authors": ["A"], "year": "2024", "journal": "J", "doi": None, "paper_type": "basic_science"}, "limitations": [], "methods": []}})
    _write(paper_dir / "experimental_context.json", {"species": [_labeled("Homo sapiens")], "cell_types": [], "tissues": [], "assays": []})
    _write(paper_dir / "experiments.json", {"experiments": []})
    _write(paper_dir / "scientific_claims.json", {"claims": [{"claim_id": "C001", "claim": "TP53 regulates apoptosis.", "supporting_evidence": [], "alternative_interpretations": [], "missing_evidence": [], "public_data": []}]})
    _write(paper_dir / "paper_finding_evidence_map.json", {"findings": []})
    _write(paper_dir / "query_readiness.json", {"analysis_policy": "off", "ready_for_query": True, "claim_experiment_graph": {"claim_to_experiments": {}, "experiment_to_claims": {}}, "checks": {}})
    generate_paper_index(paper_dir, paper_dir / "paper_index.json")
    library = discover_library(tmp_path, auto_index=False)
    assert library[0].get("entity_vocabulary") == {}
    intent = parse_query_intent("What is the role of TP53?", library)
    assert intent.target_entity == "TP53"
    assert intent.entity_type == "gene"
    assert intent.entity_grounding_required is True
