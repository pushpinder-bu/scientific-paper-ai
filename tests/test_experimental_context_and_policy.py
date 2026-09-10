import json

from app.analysis_policy import build_analysis_decision
from app.experimental_context_schema import EXPERIMENTAL_CONTEXT_SCHEMA
from app.experiment_schema import EXPERIMENTS_SCHEMA
from app.query_readiness import assay_as_factor_errors, build_query_readiness
from app.query_normalization import canonical_relationship_graph, deduplicate_labeled_entities, resolve_associated_claim_ids
from app.report_generator import build_v3_deep, policy_finding_status


def _inputs():
    claims = {"claims": [
        {"claim_id": "C1", "claim_importance": "central"},
        {"claim_id": "C2", "claim_importance": "major"},
        {"claim_id": "C3", "claim_importance": "supporting"},
    ]}
    findings = {"findings": [
        {"finding_id": "C1", "independent_validation_result": "SUPPORTED"},
        {"finding_id": "C2", "independent_validation_result": "PARTIALLY_SUPPORTED"},
        {"finding_id": "C3", "independent_validation_result": "NOT_TESTED"},
    ]}
    resource = {"resource_id": "R1", "repository": "GEO", "identifier": "GSE1", "eligible_for_claim_validation": True}
    resources = {"claims": [
        {"claim_id": "C1", "recommended_resources": {"author_reproduction": resource}},
        {"claim_id": "C2", "recommended_resources": {"author_reproduction": {**resource, "resource_id": "R2"}}},
        {"claim_id": "C3", "recommended_resources": {}},
    ]}
    return claims, findings, resources


def test_experimental_context_is_optional_in_paper_evidence_schema():
    from app.paper_evidence_schema import PAPER_EVIDENCE_GENERATION_SCHEMA, PAPER_EVIDENCE_SCHEMA
    assert "experimental_context" in PAPER_EVIDENCE_SCHEMA["properties"]
    assert "experimental_context" not in PAPER_EVIDENCE_SCHEMA["required"]
    assert {"experimental_context", "experiments"} <= set(PAPER_EVIDENCE_GENERATION_SCHEMA["required"])
    assert "structured_subfindings" in PAPER_EVIDENCE_GENERATION_SCHEMA["properties"]["major_findings"]["items"]["required"]
    assert set(EXPERIMENTAL_CONTEXT_SCHEMA["required"]) >= {"species", "assays", "replicate_structure"}


def test_generation_schema_objects_require_every_declared_property():
    from app.paper_evidence_schema import PAPER_EVIDENCE_GENERATION_SCHEMA
    errors = []
    def visit(node, path="root"):
        if isinstance(node, dict):
            if node.get("type") == "object" and node.get("properties"):
                missing = set(node["properties"]) - set(node.get("required", []))
                if missing: errors.append((path, sorted(missing)))
            for key, value in node.items(): visit(value, f"{path}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node): visit(value, f"{path}[{index}]")
    visit(PAPER_EVIDENCE_GENERATION_SCHEMA)
    assert errors == []


def test_policy_off_selective_and_full_selection():
    claims, findings, resources = _inputs()
    off = build_analysis_decision("off", claims, findings, resources)
    selective = build_analysis_decision("selective", claims, findings, resources)
    full = build_analysis_decision("full", claims, findings, resources)
    assert off["selected_claims"] == []
    assert {x["claim_id"] for x in selective["selected_claims"]} == {"C1", "C2"}
    assert {x["claim_id"] for x in full["selected_claims"]} == {"C1", "C2"}
    assert off["execution_rule"].startswith("Resource discovery")


def test_report_status_requires_a_performed_or_reused_result():
    finding = {"finding_id": "C1", "independent_validation_result": "SUPPORTED"}
    selected_not_run = {"selected_claims": [{"claim_id": "C1", "existing_result_reused": False}]}
    reused = {"selected_claims": [{"claim_id": "C1", "existing_result_reused": True}]}
    assert policy_finding_status(finding, "off", reused) == "NOT REQUESTED"
    assert policy_finding_status(finding, "selective", selected_not_run) == "NOT SELECTED"
    assert policy_finding_status(finding, "selective", reused) == "SUPPORTED"


def test_v3_deep_renders_without_experimental_context(tmp_path):
    evidence = {
        "paper_metadata": {"title": "Historical paper", "authors": [], "journal": "", "year": ""},
        "scientific_objective": "Question", "quick_read": {"one_sentence_conclusion": "Conclusion"},
    }
    finding_map = {"findings": []}
    text = build_v3_deep(evidence, finding_map, {}, {"selected_claims": []}, "off", str(tmp_path / "report.md"), [])
    assert "Not specified in the structured evidence" in text
    assert "independent data reanalysis was not requested" in text
    assert "NOT TESTED" not in text


def test_off_mode_uses_one_global_notice_without_per_finding_not_requested(tmp_path):
    evidence = {
        "paper_metadata": {"title": "Paper", "authors": [], "journal": "", "year": ""},
        "scientific_objective": "Question", "quick_read": {"one_sentence_conclusion": "Conclusion"},
    }
    finding_map = {"findings": [{
        "finding_id": "C1", "finding": "Finding", "paper_claim": "Claim",
        "paper_evidence": [], "independent_validation_result": "SUPPORTED",
        "what_remains_untested": [],
    }]}
    text = build_v3_deep(evidence, finding_map, {}, {"selected_claims": []}, "off", str(tmp_path / "report.md"), [])
    assert text.count("independent data reanalysis was not requested") == 1
    assert "Independent check: NOT REQUESTED" not in text


def test_query_readiness_uses_generic_relationship_and_retention_checks():
    claims = {"claims": [{"claim_id": "C1", "claim_importance": "central"}]}
    experiments = {"paper_id": "P", "experiments": [{
        "associated_claim_ids": ["C1"], "species": [{"normalized_label": "Mus musculus"}],
        "cell_types": [{"normalized_label": "multiciliated cells"}], "tissues": [{"normalized_label": "trachea"}],
        "assays": [{"normalized_label": "single_cell_RNA_sequencing"}],
        "experimental_factors": [{"groups": [{}], "comparisons": ["WT_vs_KO"]}],
        "perturbations": [{"name": {"normalized_label": "knockout"}}],
        "controls": [{"normalized_label": "WT"}],
        "readouts": [{"normalized_label": "gene_expression"}],
        "timepoints": [{"normalized_label": "day_7"}],
        "biological_replicates": 3, "public_resources": [
            {"repository": "GEO", "identifier": "GSE1"},
            {"repository": "CELLxGENE", "identifier": "CXG1"},
            {"repository": "Zenodo", "identifier": "Z1"},
            {"repository": "GitHub", "identifier": "GH1"},
        ],
    }]}
    experiments["experiments"][0]["experiment_id"] = "E1"
    finding_map = {"findings": [{"finding_id": "C1", "finding": "A biological claim", "paper_claim": "A biological claim", "experiment_ids": ["E1"], "structured_subfindings": [{
        "finding": "An important paper-derived comparison"
    }]}]}
    result = build_query_readiness(claims, experiments, finding_map, {"resources": []})
    assert result["ready_for_query"] is True
    assert "canonical_vs_multiciliation_comparison_retained" not in result["checks"]
    assert result["checks"]["claim_experiment_links"]["status"] == "PASS"
    assert result["checks"]["important_subfindings_retained"]["status"] == "PASS"
    assert "experiments" in EXPERIMENTS_SCHEMA["properties"]


def test_semantic_qc_rejects_assay_as_factor():
    experiments = [{"experiment_id": "E1", "experimental_factors": [{
        "factor": {"raw_label": "EdU vs DMSO", "normalized_label": "EdU_labeling"}
    }]}]
    errors = assay_as_factor_errors(experiments)
    assert len(errors) == 1
    assert errors[0]["experiment_id"] == "E1"


def test_normalized_entity_dedup_preserves_raw_labels():
    result = deduplicate_labeled_entities([
        {"raw_label": "HFF", "normalized_labels": ["Fibroblast"], "source_evidence": ["A"]},
        {"raw_label": "fibroblast", "normalized_labels": ["Fibroblast"], "source_evidence": ["B"]},
    ])
    assert len(result) == 1
    assert result[0]["raw_labels"] == ["HFF", "fibroblast"]
    assert result[0]["source_evidence"] == ["A", "B"]


def test_claim_link_resolution_repairs_numbering_drift_semantically():
    claims = [{"claim_id": "C003", "claim": "Cassette excision preserves pluripotency"},
              {"claim_id": "C005", "claim": "Three-factor reporter reprogramming with inhibitor treatment"}]
    experiment = {"associated_claim_ids": ["claim3"], "name": "Three-factor reporter reprogramming with inhibitor treatment"}
    assert resolve_associated_claim_ids(experiment, claims) == ["C005"]


def test_canonical_relationships_preserve_many_to_many_declared_links():
    claims = [{"claim_id": f"C{i:03d}", "claim": f"Outcome {i}"} for i in range(1, 5)]
    experiments = [
        {"experiment_id": "E1", "associated_claim_ids": ["C001", "C002"], "name": "Primary analysis"},
        {"experiment_id": "E2", "associated_claim_ids": ["C002", "C003", "C004"], "name": "Secondary analyses"},
    ]
    claim_to_experiments, experiment_to_claims, provenance = canonical_relationship_graph(experiments, claims)
    assert claim_to_experiments["C002"] == ["E1", "E2"]
    assert experiment_to_claims["E2"] == ["C002", "C003", "C004"]
    assert provenance == []
