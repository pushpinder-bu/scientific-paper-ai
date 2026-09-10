import gzip
import json

from app.omics.data_classifier import classify_dataset, classify_file
from app.omics.claim_dataset_mapper import map_claim
from app.omics.validation_planner import map_libraries
from app.omics.geo_discovery import discover_geo_accessions
from app.omics.geo_downloader import candidate_category, download_from_metadata
from app.omics import geo_inspector
from app.omics.geo_inspector import infer_modality, series_bucket


def test_discovery_prefers_series_and_associates_claim_metadata():
    claims = {
        "claims": [
            {
                "claim_id": "C003",
                "omics_modality": "multiomics",
                "external_validation": {"status": "partial"},
                "public_data": {"repository": "GEO", "accession": "GSE160251"},
            }
        ]
    }
    result = discover_geo_accessions(claims, "See GSM4869816 and GSE160251.")
    assert [item["accession"] for item in result["accessions"]] == [
        "GSE160251",
        "GSM4869816",
    ]
    series = result["accessions"][0]
    assert series["associated_claim_ids"] == ["C003"]
    assert series["validation_statuses"] == ["partial"]
    assert series["sources"] == ["scientific_claims.json", "paper full text"]


def test_discovery_does_not_treat_mixed_case_gene_as_geo_accession():
    result = discover_geo_accessions({"claims": []}, "Mcm5 Gse1 E2f7 GSE228110")
    assert [item["accession"] for item in result["accessions"]] == ["GSE228110"]


def test_downloader_audits_oversized_and_raw_files_without_network(tmp_path):
    metadata = {
        "accession": "GSE1",
        "supplementary_files": [
            {"filename": "object.rds.gz", "url": "https://invalid/object", "size_bytes": 3 * 1024**3},
            {"filename": "reads.fastq.gz", "url": "https://invalid/reads", "size_bytes": 10},
        ],
    }
    manifest = download_from_metadata(metadata, tmp_path, max_download_gb=2)
    assert not any(item["downloaded"] for item in manifest["files"])
    assert "exceeds" in manifest["files"][0]["reason"]
    assert manifest["files"][0]["potentially_required_for_validation"] is True
    assert "never downloaded" in manifest["files"][1]["reason"]


def test_large_processed_file_requires_explicit_flag_even_with_high_cap(tmp_path):
    metadata = {
        "accession": "GSE1",
        "supplementary_files": [
            {"filename": "object.rds.gz", "url": "https://invalid/object", "size_bytes": 3 * 1024**3},
        ],
    }
    manifest = download_from_metadata(metadata, tmp_path, max_download_gb=4)
    assert manifest["files"][0]["downloaded"] is False
    assert "--allow-large-processed" in manifest["files"][0]["reason"]


def test_content_classifier_reads_matrix_market_header(tmp_path):
    path = tmp_path / "ambiguous.mtx.gz"
    with gzip.open(path, "wt") as handle:
        handle.write("%%MatrixMarket matrix coordinate integer general\n3 2 1\n1 2 4\n")
    result = classify_file(path)
    assert result["classification"] == "single_cell_matrix_market"
    assert result["confidence"] == "high"
    assert result["dimensions"] == [3, 2, 1]


def test_h5_extension_without_hdf5_signature_is_not_classified_as_hdf5(tmp_path):
    path = tmp_path / "fake.h5"
    path.write_bytes(b"not an hdf5 file")
    result = classify_file(path)
    assert result["classification"] == "unknown"
    assert "does not have" in result["observations"][0]


def test_double_gzipped_r_object_signature_is_detected(tmp_path):
    path = tmp_path / "object.Rds.gz"
    inner = gzip.compress(b"X\n" + b"serialized-placeholder")
    path.write_bytes(gzip.compress(inner))
    result = classify_file(path)
    assert result["classification"] == "r_object"
    assert result["confidence"] == "high"
    assert "double-gzip" in result["observations"][0]


def test_cite_seq_inferred_from_paired_rna_and_adt_samples():
    samples = [{"title": "CD34 RNA"}, {"title": "CD34 ADT"}]
    assert infer_modality("Single-cell study", "", "", [], samples) == "cite_seq"
    assert series_bucket("GSE160251") == "GSE160nnn"
    assert candidate_category("matrix.csv.gz") == "processed_or_supplementary"


def test_r_inventory_refines_dataset_components(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    inventory_path = tmp_path / "r_object_inventory.json"
    inventory_path.write_text(
        json.dumps(
            {
                "details": {"metadata_column_names": ["sample", "cluster"]},
                "cite_seq_components": {
                    "rna_assay": True,
                    "adt_or_antibody_assay": True,
                    "sample_or_fraction_metadata": True,
                    "cluster_annotations": True,
                },
            }
        )
    )
    result = classify_dataset(data_dir, inventory_path)
    assessment = result["dataset_assessment"]
    assert assessment["detected_modality"] == "cite_seq"
    assert assessment["suitable_for_validation"] is True
    assert all(assessment["components"].values())


def test_superseries_relations_and_cut_and_run_modality(monkeypatch):
    monkeypatch.setattr(geo_inspector, "remote_size", lambda url: 10)
    soft = "\n".join(
        [
            "^SERIES = GSE100000",
            "!Series_title = Parent",
            "!Series_summary = This SuperSeries is composed of SubSeries.",
            "!Series_type = Expression profiling by high throughput sequencing",
            "!Series_relation = SuperSeries of: GSE100001",
            "!Series_supplementary_file = ftp://example/parent_RAW.tar",
        ]
    )
    result = geo_inspector.parse_soft(gzip.compress(soft.encode()), "GSE100000")
    assert result["is_superseries"] is True
    assert result["subseries"] == [{"accession": "GSE100001"}]
    assert infer_modality("E2F7 CUT&RUN", "", "", [], []) == "cut_and_run"


def test_claim_mapper_uses_perturbation_and_assay_specificity():
    claim = {
        "claim_id": "C1",
        "claim": "E2F7 directly represses replication genes.",
        "omics_modality": "multiomics",
        "external_validation": {
            "status": "partial",
            "testable_components": [
                "Replication genes increase in E2f7−/− scRNA-seq.",
                "E2F7 occupancy from CUT&RUN.",
            ],
            "untestable_components": ["Microscopy phenotype"],
        },
    }
    datasets = {
        "GSE10": {
            "title": "E2f7 knockout and wild-type single-cell RNA sequencing",
            "likely_modality": "scrna",
            "processed_data_available": True,
            "samples": [],
        },
        "GSE20": {
            "title": "E2F7-GFP CUT&RUN with NLS-GFP control",
            "likely_modality": "cut_and_run",
            "processed_data_available": True,
            "samples": [],
        },
        "GSE30": {
            "title": "Ribociclib single-cell RNA sequencing",
            "likely_modality": "scrna",
            "processed_data_available": True,
            "samples": [],
        },
    }
    result = map_claim(claim, datasets)
    assert result["validation_readiness"] == "ready"
    assert result["theoretical_testability"] == "partial"
    assert {item["accession"] for item in result["datasets"]} == {"GSE10", "GSE20"}


def test_validation_planner_maps_explicit_groups_but_keeps_replicates_distinct():
    inventory = {
        "files": [
            {
                "filename": "GSE99_VehicleA_matrix.mtx.gz",
                "classification": "single_cell_matrix_market",
                "dimensions": [100, 10, 50],
            },
            {
                "filename": "GSE99_DrugA_matrix.mtx.gz",
                "classification": "single_cell_matrix_market",
                "dimensions": [100, 12, 60],
            },
        ]
    }
    metadata = {
        "samples": [
            {
                "accession": "GSM1",
                "title": "vehicle replicate A",
                "characteristics": ["treatment: Vehicle"],
            },
            {
                "accession": "GSM2",
                "title": "drug replicate A",
                "characteristics": ["treatment: Drug"],
            },
        ]
    }
    mappings, uncertainties = map_libraries("GSE99", inventory, metadata)
    assert uncertainties == []
    assert [(item["group_role"], item["replicate_label"]) for item in mappings] == [
        ("perturbation", "A"),
        ("control", "A"),
    ]
