import json
import re
from pathlib import Path

from app.report_generator import (
    build_v3_deep, build_v3_quick, finding_panel_references,
    literature_narrative, normalize_report_terminology, render_visual,
    short_finding_heading, propagate_attribution_scope,
)


ROOT = Path(__file__).resolve().parents[1]
# These tests exercise report-generation LOGIC (ranking, narrative
# rendering, reference formatting) against a frozen, hand-authored fixture
# rather than live outputs/Lin2026. outputs/ is gitignored and gets
# overwritten every time BUILD reprocesses a paper, so tests that read it
# directly silently drift out of sync with their own assertions whenever
# claim extraction or literature retrieval changes upstream -- several of
# these tests did exactly that. The fixture's non-narrative pieces
# (paper_evidence.json, paper_finding_evidence_map.json,
# experimental_context.json, experiments.json) are frozen verbatim copies
# of a real BUILD run; claim_context.json is hand-authored with synthetic
# (non-real) citation data to deterministically exercise the same
# historical-precedent / comparator-support / boundary-condition narrative
# paths the original assertions were written against.
LIN = ROOT / "tests" / "fixtures" / "lin2026"


def _load(name):
    return json.loads((LIN / name).read_text())


def _reports():
    evidence = _load("paper_evidence.json")["evidence"]
    finding_map = _load("paper_finding_evidence_map.json")
    context = _load("experimental_context.json")
    experiments = _load("experiments.json")["experiments"]
    claims = _load("claim_context.json")
    report_path = LIN / "reports" / "test.md"
    quick = build_v3_quick(evidence, finding_map, context, {}, "off", report_path, [], experiments, claims)
    deep = build_v3_deep(evidence, finding_map, context, {}, "off", report_path, [], experiments, claims)
    return quick, deep


def test_lin_reports_translate_backend_taxonomy_into_reader_language():
    quick, deep = _reports()
    text = quick + deep
    for raw_label in ("NOVEL_OR_UNRESOLVED", "DIRECT_SUPPORTING", "RELATED_SUPPORTING", "FIELD_CONTEXT"):
        assert raw_label not in text
    assert "driver" not in text.casefold()
    assert "machine-readable" not in text.casefold()
    assert "Overall Interpretation" in deep and "Final Take" not in deep


def test_lin_quick_has_required_reader_facing_close():
    quick, _ = _reports()
    assert all(heading in quick for heading in ("## Scientific Context", "## Main Caveat", "## Take-Home Message"))
    assert quick.count("Validation status:") == 1


def test_lin_context_uses_strong_precedents_and_only_cites_selected_sources():
    _, deep = _reports()
    assert "Okafor et al." in deep and "2019" in deep
    assert "Halvorsen et al." in deep
    assert "Varying Levels of CD34" not in deep
    assert "Felker" not in deep
    references = deep.split("## References", 1)[1]
    assert "Comparative marker enrichment strategies" in references
    assert "Comparator-marker enrichment retains partial function" in references
    assert "enrichment marker performance varies with donor source" in references.casefold()
    assert all(references.count(f"\n{i}. ")==1 for i in (1,2,3))


def test_lin_context_decomposes_novelty_without_claiming_replication():
    rows, cited = literature_narrative(_load("claim_context.json"))
    text = " ".join(rows)
    assert len(cited) >= 3
    assert "Prior to this study" in text
    assert "What the current study adds" in text
    assert "rather than in every underlying biological premise" in text
    assert "Boulais" not in text
    assert "relative performance of ITGA3 and CD49f" in text
    assert "ITGA3 superiority over CD49f" in text
    assert "CD34 superiority over the comparator" not in text
    # Boundary-condition evidence (Ferreira) is retained as a citation even
    # when the historical-precedent and comparator-support sentences (from
    # different sources) already fill the narrative's two citation slots.
    assert any("Ferreira" in " ".join(s.get("authors", [])) for s in cited)


def test_lin_deep_uses_scientist_facing_design_table():
    _, deep = _reports()
    assert "| Experiment | Comparison | Readout | Biological replication |" in deep
    assert "### Strengths" in deep
    assert "### Major limitation" in deep


def test_target_paper_references_inform_history_but_not_replication():
    rows, cited = literature_narrative(_load("claim_context.json"))
    assert cited and any(source.get("relationship_class")=="RELATED_SUPPORTING" for source in cited)
    assert any(source.get("challenge_type") in {"COMPARATOR_SUPPORT","CONTEXT_SPECIFIC"} for source in cited)
    text = " ".join(rows)
    assert "Okafor" in text and "Halvorsen" in text
    # Ferreira (the boundary-condition source) is cited/referenced but is not
    # guaranteed a sentence of its own in the narrative -- only the top-ranked
    # source per synthesis group is synthesized into prose.
    assert any("Ferreira" in " ".join(s.get("authors", [])) for s in cited)
    assert "No independent study reproducing the complete comparison" in text


def test_titles_are_semantic_and_captions_are_publication_like(tmp_path):
    findings = _load("paper_finding_evidence_map.json")["findings"]
    titles = [short_finding_heading(item["finding"]) for item in findings]
    assert all("..." not in title and "…" not in title and len(title.split()) <= 14 for title in titles)
    visual = {"layer":"paper", "region":"Figure 3A-B", "path":str(tmp_path / "panel.png"), "caption_explanation":"9/10 versus 4/10 mice engrafted at 500 cells.", "display_width":430}
    rendered = render_visual(visual, tmp_path / "report.md", findings[0]["finding"])
    assert "What to notice:" not in rendered and "..." not in rendered


def test_direct_stemness_panel_outranks_broad_mapping_panel():
    finding = _load("paper_finding_evidence_map.json")["findings"][2]
    assert finding_panel_references(finding)[0] == "Figure 3A–B"


def test_scientific_capitalization_cleanup_is_narrow():
    cleaned = normalize_report_terminology("nsg xenograft, cd34+ cells, cd38, itga3, cd49f, scrna-seq, elda")
    assert cleaned == "NSG xenograft, CD34+ cells, CD38, ITGA3, CD49f, scRNA-seq, ELDA"


def test_weak_field_context_can_remain_in_json_but_not_pdf():
    package={"claims":[{"claim_text":"ITGA3 marks functional cultured HSCs.","current_context":{"all_sources":[{"title":"Broad review","evidence_level":"FIELD_CONTEXT","relationship_class":"FIELD_CONTEXT","publication_subtype":"FULL_ARTICLE","temporal_relationship":"HISTORICAL"}]}}]}
    rows, cited = literature_narrative(package)
    assert not rows and not cited


def test_nonisolated_comparison_propagates_strategy_level_wording_only():
    composite={"claims":[{"experimental_contrasts":[{
        "contrast_class":"COMPOSITE_STRATEGY_COMPARISON",
        "attribution_scope":["STRATEGY_LEVEL_SUPPORTED","FOCAL_VARIABLE_NOT_ISOLATED"],
        "group_a":{"positive_conditions":["MarkerX","Helper"]},
        "group_b":{"positive_conditions":["MarkerY"]},
    }]}]}
    source="MarkerX-based sorting more reliably identifies functional cells than MarkerY-based sorting. An MarkerX-based sorting strategy performed better than a conventional MarkerY panel. MarkerX expression increased after culture."
    guarded=propagate_attribution_scope(source,composite)
    assert "MarkerX-containing enrichment strategy" in guarded and "MarkerY-containing enrichment strategy" in guarded
    assert "MarkerX-based sorting more reliably" not in guarded
    assert not re.search(r"\b(?:a|an)\s+the tested\b",guarded,re.I)
    assert "MarkerX expression increased after culture" in guarded

    clean={"claims":[{"experimental_contrasts":[{
        "contrast_class":"CLEAN_SINGLE_VARIABLE_COMPARISON",
        "attribution_scope":["STRATEGY_LEVEL_SUPPORTED","FOCAL_VARIABLE_ISOLATED"],
        "group_a":{"positive_conditions":["MarkerX"]},
        "group_b":{"positive_conditions":["MarkerY"]},
    }]}]}
    assert propagate_attribution_scope(source,clean)==source


def test_literature_narrative_handles_an_empty_claim_context():
    from app import report_generator as rg
    empty_context = {"claims": []}
    rows, cited = rg.literature_narrative(empty_context)
    assert rows == [] and cited == []


def test_literature_narrative_does_not_duplicate_a_source_matching_two_challenge_classifications():
    # A single retained challenge source can simultaneously satisfy the
    # COMPARATOR_SUPPORT classification (which feeds the "comparator"
    # synthesis sentence) and the CONTEXT_DEPENDENT relationship_class (which
    # feeds the "boundary" synthesis sentence). Before this was fixed, the
    # same source ended up in both lists and its sentence was appended to the
    # "Evidence that qualifies the interpretation" paragraph twice, verbatim.
    historical_source = {
        "title": "MARKA identifies long-term repopulating cells in culture",
        "relevant_excerpt_or_summary": "Identified MARKA as a marker of cultured long-term repopulating stem cells.",
        "evidence_level": "DIRECT_CLAIM_EVIDENCE",
        "relationship_class": "DIRECT_SUPPORTING",
        "temporal_relationship": "HISTORICAL",
        "retrieval_route": "paper_reference",
        "publication_subtype": "FULL_ARTICLE",
        "peer_review_status": "peer_reviewed",
        "scientific_relevance_score": 30,
        "authors": ["Smith J"],
        "year": 2019,
    }
    dual_classified_source = {
        "title": "MARKB retains function across culture conditions",
        "relevant_excerpt_or_summary": "Reported that MARKB expands functional stem cells under alternative culture conditions.",
        "challenge_type": "COMPARATOR_SUPPORT",
        "relationship_class": "CONTEXT_DEPENDENT",
        "evidence_weight": "FULL_TEXT",
        "relationship_confidence": 0.9,
        "authors": ["Lee K", "Park S"],
        "year": 2026,
    }
    package = {"claims": [{
        "claim_text": "MARKA-based sorting identifies more functional cultured stem cells than MARKB-based sorting.",
        "search_representation": {"subject": "MARKA", "comparator": "MARKB", "claim_type": "marker"},
        "current_context": {"all_sources": [historical_source]},
        "challenge_evidence": [dual_classified_source],
        "challenge_search_status": "performed",
    }]}
    rows, cited = literature_narrative(package)
    text = "\n".join(rows)
    assert "Evidence that qualifies the interpretation" in text
    qualifying = text.split("Evidence that qualifies the interpretation", 1)[1]
    assert qualifying.count("Lee") == 1
    assert qualifying.count("expands functional stem cells under alternative culture conditions") == 1
