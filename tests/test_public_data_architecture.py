import json

from app.omics.public_data_discovery import discover_public_resources
from app.omics.data_resource_resolver import component_modality, resolve_resources
from app.omics.resource_download_plan import build_download_plan
from app.omics.resource_inspector import processing_level


def test_discovery_is_section_aware_and_does_not_invent_links():
    text = """Data availability
    Data are deposited under GSE123456 and https://cellxgene.cziscience.com/collections/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee.
    Code availability
    Scripts: https://github.com/example/paper and https://doi.org/10.5281/zenodo.12345.
    """
    result = discover_public_resources({"paper_id": "P", "claims": []}, text, {})
    keys = {(x["repository"], x["identifier"]) for x in result["resources"]}
    assert ("GEO", "GSE123456") in keys
    assert ("GitHub", "example/paper") in keys
    assert ("Zenodo", "12345") in keys
    assert any(x["discovered_from"] == ["paper_data_availability"] for x in result["resources"] if x["repository"] == "GEO")


def test_processing_levels_are_not_collapsed():
    assert processing_level("reads.fastq.gz") == "L0_raw_sequencing"
    assert processing_level("counts.mtx.gz") == "L1_raw_counts"
    assert processing_level("filtered_matrix.mtx.gz") == "L2_filtered_counts"
    assert processing_level("final.rds") == "L4_analysis_ready_object"
    assert processing_level("analysis.R") == "L6_code"


def test_resolver_selects_different_assets_by_purpose():
    claims = {"paper_id": "P", "claims": [{"claim_id": "C1", "claim": "Drug reduces scRNA expression",
        "omics_modality": "scrna", "external_validation": {"testable_components": ["Drug scRNA expression"]}}]}
    caps = {"sample_metadata": True, "biological_replicates": True, "treatment_labels": True}
    inventory = {"resources": [{"resource_id": "R1", "repository": "Zenodo", "identifier": "1", "metadata": {"title": "Drug scRNA"},
        "assets": [{"filename": "final.rds", "resource_identifier": "1", "processing_level": "L4_analysis_ready_object", "likely_modality": "scrna", "capabilities": caps, "downloadable": True}]},
        {"resource_id": "R2", "repository": "GEO", "identifier": "GSE1", "metadata": {"title": "Drug scRNA"},
        "assets": [{"filename": "counts.mtx.gz", "resource_identifier": "GSE1", "processing_level": "L1_raw_counts", "likely_modality": "scrna", "capabilities": caps, "downloadable": True}]},
        {"resource_id": "R3", "repository": "Zenodo", "identifier": "2", "metadata": {"title": "Drug scripts"},
        "assets": [{"filename": "code.zip", "resource_identifier": "2", "processing_level": "L6_code", "likely_modality": "unknown", "capabilities": {"analysis_code": True}, "downloadable": True}]}]}
    result = resolve_resources(claims, inventory)
    rec = result["claims"][0]["recommended_resources"]
    assert rec["author_reproduction"]["file"] == "final.rds"
    assert rec["independent_full_reanalysis"]["file"] == "counts.mtx.gz"
    assert rec["code_reproduction"]["file"] == "code.zip"


def test_download_plan_deduplicates_and_preserves_size_limit():
    rec = {"resource_id": "R1", "repository": "Zenodo", "identifier": "1", "file": "large.rds",
           "url": "https://example/file", "size_bytes": 3 * 1024**3, "processing_level": "L4_analysis_ready_object"}
    cmap = {"claims": [{"claim_id": "C1", "recommended_resources": {"author_reproduction": rec, "independent_expression_check": rec}}]}
    plan = build_download_plan(cmap, 2)
    assert len(plan["files"]) == 1
    assert plan["files"][0]["download"] is False
    assert "exceeds" in plan["files"][0]["reason"]


def test_imaging_claim_rejects_related_scrna_as_validation_resource():
    claims = {"paper_id": "P", "claims": [{"claim_id": "C5", "claim": "E2F7 controls centriole docking",
        "omics_modality": "none", "external_validation": {"testable_components": [],
        "untestable_components": ["IF-based centriole maturation and TEM docking measurements"]}}]}
    inventory = {"resources": [{"resource_id": "R1", "repository": "Zenodo", "identifier": "1", "metadata": {"title": "E2f7"},
        "assets": [{"filename": "E2f7_seurat.rds", "resource_identifier": "1", "processing_level": "L4_analysis_ready_object",
                    "likely_modality": "scrna", "capabilities": {}, "downloadable": True}]}]}
    result = resolve_resources(claims, inventory)["claims"][0]
    assert result["recommended_resources"]["author_reproduction"]["resource_id"] is None
    assert result["supporting_context"][0]["claim_coverage"] == "supporting_only"
    assert result["supporting_context"][0]["eligible_for_claim_validation"] is False


def test_level_d_combines_scrna_and_cut_and_run_components():
    claims = {"paper_id": "P", "claims": [{"claim_id": "C3", "claim": "E2F7 represses replication genes",
        "omics_modality": "multiomics", "external_validation": {"testable_components": [
            "E2f7 knockout scRNA-seq derepression of replication genes", "E2F7 CUT&RUN occupancy near replication genes"],
            "untestable_components": ["EdU immunofluorescence"]}}]}
    inventory = {"resources": [
        {"resource_id": "R1", "repository": "GEO", "identifier": "GSE1", "metadata": {"title": "E2f7 knockout"}, "assets": [
            {"filename": "E2f7_counts.mtx.gz", "resource_identifier": "GSE1", "processing_level": "L1_raw_counts", "likely_modality": "scrna", "capabilities": {}, "downloadable": True}]},
        {"resource_id": "R2", "repository": "GEO", "identifier": "GSE2", "metadata": {"title": "E2F7 CUT&RUN"}, "assets": [
            {"filename": "E2F7_RAW.tar", "resource_identifier": "GSE2", "processing_level": "unknown", "likely_modality": "cut_and_run", "capabilities": {}, "downloadable": True}]}]}
    result = resolve_resources(claims, inventory)["claims"][0]
    assert {x["modality"] for x in result["multimodal_validation"]["resources"]} == {"scrna", "cut_and_run"}
    assert result["multimodal_validation"]["claim_coverage"] == "partial"


def test_component_modality_does_not_confuse_temporal_with_tem():
    assert component_modality("time-resolved imaging") == "imaging"
    assert component_modality("TEM docking micrographs") == "electron_microscopy"
