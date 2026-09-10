"""Resolve C001 public resources and update its plan without biological analysis."""

import argparse
import copy
import hashlib
import json
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(path):
    h = hashlib.md5()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--original-plan", required=True)
    p.add_argument("--rds-inventory", required=True)
    p.add_argument("--identity-inventory", required=True)
    p.add_argument("--resource-inventory", required=True)
    p.add_argument("--zenodo-record", required=True)
    p.add_argument("--rds", required=True)
    p.add_argument("--h5ad", required=True)
    p.add_argument("--output-dir", required=True)
    a = p.parse_args()
    out = Path(a.output_dir); out.mkdir(parents=True, exist_ok=True)
    original = load(a.original_plan); rds_inv = load(a.rds_inventory); identity = load(a.identity_inventory)
    resources = load(a.resource_inventory); zenodo = load(a.zenodo_record)
    zenodo_files = []
    for item in zenodo["files"]:
        name = item["key"]
        relevant = any(term in name.lower() for term in ("mcc", "multiciliated", "timecourse", "pseudotime", "tricycle", "seurat", "metadata", "counts", "matrix", "expression"))
        zenodo_files.append({"filename": name, "size_bytes": item["size"], "checksum": item["checksum"],
            "download_url": item["links"].get("self"), "likely_object_type": "R serialized object",
            "likely_purpose": "MCC trajectory object" if name == "mccs_clean.rds" else "full time-course parent object" if name == "mcc_timecourse_v3_13dim.rds" else "related author-derived subset/object",
            "referenced_by_author_code": name in ("mccs_clean.rds", "mcc_timecourse_v3_13dim.rds", "mcc_timecourse_v3_basal_cycling.rds"),
            "relevance_to_C001": "direct" if relevant and (name.startswith("mcc") or "timecourse" in name) else "not_direct",
            "processing_level": "L4_analysis_ready_object"})

    resolution = {
        "claim_id": "C001", "scope": "resource_resolution_only", "biological_validation_performed": False,
        "download_policy": {"default_max_gb_preserved": 2, "oversized_parent_downloaded": False},
        "zenodo_record": {"identifier": "10896100", "relevant_files": zenodo_files,
            "selected_level_A": {"file": "mccs_clean.rds", "path": str(Path(a.rds).resolve()),
                "size_bytes": Path(a.rds).stat().st_size, "md5": digest(a.rds),
                "reason": "Focused author-derived MCC object containing the pseudotime and MCC metadata needed for C001; safely below the conservative limit."},
            "deferred_parent": {"file": "mcc_timecourse_v3_13dim.rds", "size_bytes": 3182179813,
                "checksum": "md5:f9884a372e934ba0657f865296430da8", "reason": "Exceeds 2 GB and is not required for the focused resolved plan."}},
        "level_A": {"recommended_resources": [
                {"file": "mccs_clean.rds", "purpose": ["MCC-specific pseudotime", "MCC embedding and annotations", "cyclin trajectories", "tricyclePosition"], "downloaded": True},
                {"file": "mcc_timecourse_v3_13dim.rds", "purpose": ["overall time-course embedding and full annotations"], "downloaded": False, "required_for_focused_C001_next_step": False}],
            "pseudotime_resource": {"file": "mccs_clean.rds", "status": "inspected"},
            "tricycle_resource": {"file": "mccs_clean.rds", "status": "inspected", "field": "tricyclePosition"},
            "expression_resource": {"file": "mccs_clean.rds", "type": "SoupX-corrected author-derived expression"},
            "status": "GO", "inspection": rds_inv,
            "coverage": "partial", "caveat": "Author-derived clustering, pseudotime and corrected expression are reproduction inputs, not independent evidence."},
        "level_B": {"recommended_expression_resource": {"repository": "CELLxGENE", "representation": "MCC-focused H5AD",
            "path": str(Path(a.h5ad).resolve()), "size_bytes": Path(a.h5ad).stat().st_size,
            "recommended_matrix": "raw/X", "alternate_matrix": "layers/SoupX for corrected-count sensitivity checks"},
            "feature_identity": {"status": "verified_within_h5ad", "evidence": "var/_index contains Ensembl IDs and var/feature_name contains gene symbols; no positional assumption is needed."},
            "cell_identity": {"status": "verified", "evidence": "All 9,615 H5AD obs/_index barcodes exactly equal the focused RDS cell set and order."},
            "expression_type": "raw/X integer raw counts; X normalized expression; layers/SoupX corrected real-valued counts",
            "status": "CONDITIONAL_GO", "identity_inspection": identity,
            "coverage": "partial", "reason": "It preserves explicit cell and gene identifiers and distinct raw, normalized, and SoupX-corrected representations; replicate-level inference remains unavailable."},
        "geo_matrix_reassessment": {"file": "GSE228109_mcc_timecourse_counts.mtx.gz",
            "classification": "L2_filtered_counts", "semantics": "SoupX-corrected real-valued count-like matrix written from seur[['RNA']]@counts",
            "identity_status": "metadata row order is strongly linked by author code, but feature row identifiers were not deposited",
            "recommendation": "Do not use as primary Level B gene-expression representation; retain as provenance/supporting representation."},
        "timepoint_resolution": [
            {"processed_label": "Ad1_agg_soupx", "GSM": ["GSM7114127", "GSM7114128", "GSM7114129", "GSM7114130"], "GEO_title": "ALID01 replicates 1-4", "GEO_time_characteristic": "1 day", "paper_time": "day 1", "author_code_time": "day 1", "resolved_time": "day 1", "resolution_confidence": "high", "notes": "Four source libraries aggregated."},
            {"processed_label": "Ad3", "GSM": ["GSM7114131"], "GEO_title": "ALID03", "GEO_time_characteristic": "3 days", "paper_time": "day 3", "author_code_time": "day 3", "resolved_time": "day 3", "resolution_confidence": "high", "notes": "Sources agree."},
            {"processed_label": "Ad9_soupx", "GSM": ["GSM7114132"], "GEO_title": "ALID09", "GEO_time_characteristic": "6 days", "paper_time": "day 9", "author_code_time": "day 9", "resolved_time": "day 9", "resolution_confidence": "high", "notes": "GEO characteristic conflicts with higher-priority paper, code, title, processed label and CELLxGENE metadata."},
            {"processed_label": "Ad36_soupx", "GSM": ["GSM7114133"], "GEO_title": "ALID36", "GEO_time_characteristic": "9 days", "paper_time": "day 36", "author_code_time": "day 36", "resolved_time": "day 36", "resolution_confidence": "high", "notes": "GEO characteristic conflicts with higher-priority paper, code, title, processed label and CELLxGENE metadata."}],
        "replicate_resolution": [
            {"timepoint": "day 1", "number_of_biological_replicates": 4, "replicate_identity_available_per_cell": "incomplete (R1/R2 for 1,189 of 2,497 cells)", "processed_as_aggregate": True, "usable_for_replicate_level_inference": False, "evidence_source": "GEO sample titles plus focused Seurat metadata"},
            {"timepoint": "day 3", "number_of_biological_replicates": 1, "replicate_identity_available_per_cell": False, "processed_as_aggregate": False, "usable_for_replicate_level_inference": False, "evidence_source": "GEO and processed object"},
            {"timepoint": "day 9", "number_of_biological_replicates": 1, "replicate_identity_available_per_cell": False, "processed_as_aggregate": False, "usable_for_replicate_level_inference": False, "evidence_source": "GEO and processed object"},
            {"timepoint": "day 36", "number_of_biological_replicates": 1, "replicate_identity_available_per_cell": False, "processed_as_aggregate": False, "usable_for_replicate_level_inference": False, "evidence_source": "GEO and processed object"}],
        "resolved_hard_stops": ["Focused MCC pseudotime object located and inspected", "Level B feature and cell identifiers recovered in H5AD", "Exact RDS/H5AD cell identity checked", "Canonical day 1/3/9/36 mapping resolved with conflict documented"],
        "remaining_hard_stops": ["Processed resources do not retain complete biological replicate identity", "Nonproliferative, FUCCI, EdU, IF and protein-localization components remain outside omics scope"],
        "level_A_go_no_go": "GO", "level_B_go_no_go": "CONDITIONAL_GO",
        "reasoning": {"level_A": "The focused public object contains the author-derived MCC pseudotime, tricycle position, annotations and expression needed for reproduction.", "level_B": "The H5AD resolves gene and cell identity and supplies raw counts, but supports descriptive transcriptional analysis only because independent biological replicates are inadequate."},
        "remaining_limitations": ["The oversized full parent Seurat object remains uninspected", "Processed resources do not retain complete biological replicate identity", "Nonproliferative, FUCCI, EdU, IF and protein-localization components remain outside omics scope"],
    }
    (out / "c001_resource_resolution.json").write_text(json.dumps(resolution, indent=2) + "\n")

    plan = copy.deepcopy(original)
    plan["resources"]["level_A"] = {"repository": "Zenodo", "identifier": "10896100", "file": "mccs_clean.rds", "validation_level": "author_derived_reproduction", "claim_coverage": "partial"}
    plan["resources"]["level_B"] = {"repository": "CELLxGENE", "file": Path(a.h5ad).name, "validation_level": "independent_expression_check", "claim_coverage": "partial"}
    plan["level_A_data_present"] = resolution["level_A"]
    plan["level_B_data_present"] = resolution["level_B"]
    plan["replicate_structure"] = resolution["replicate_resolution"]
    plan["resource_resolution"] = str((out / "c001_resource_resolution.json").resolve())
    plan["limitations"] = resolution["remaining_limitations"]
    plan["hard_stop_conditions"] = [
        {"condition": "Biological replicate identity incomplete", "active": True, "action": "Restrict future work to descriptive cell/library-level summaries unless independence is established."},
        {"condition": "Imaging/nonproliferation evidence unavailable", "active": True, "action": "Keep overall claim coverage partial and do not infer functional nonproliferation from RNA alone."},
    ]
    plan["biological_validation_performed"] = False
    (out / "finding1_validation_plan_resolved.json").write_text(json.dumps(plan, indent=2) + "\n")

    md = f"""# C001 resource resolution\n\nNo biological validation was performed.\n\n## Resolved resources\n\n- Level A: **GO** — Zenodo `mccs_clean.rds` for MCC pseudotime, tricycle position, annotations and author-derived trajectories. The full parent object is optional for overall embedding reproduction.\n- Level B: **CONDITIONAL_GO** — CELLxGENE `{Path(a.h5ad).name}` (`raw/X` supplies integer raw counts with explicit gene and cell identifiers; descriptive partial coverage only).\n- Deferred: `mcc_timecourse_v3_13dim.rds` remains undownloaded because it exceeds the conservative 2 GB limit.\n- GEO Matrix Market: retained as a SoupX-corrected, real-valued supporting representation; not the primary Level B input because feature row labels are absent.\n\n## Provenance decisions\n\n- Canonical timepoints are day 1, 3, 9 and 36. The conflicting GEO day-6/day-9 characteristics are recorded as repository metadata inconsistencies.\n- Four day-1 source libraries are documented, but complete replicate identity is not retained after aggregation. Other timepoints have one processed library each. Cells cannot serve as biological replicates.\n- The focused RDS and H5AD cell identities were checked explicitly; feature correspondence was checked by identifiers rather than dimension assumptions.\n\n## Remaining limits\n\n- The full 3.18 GB parent Seurat object is uninspected.\n- Replicate-level inference is not supported.\n- Imaging, FUCCI, EdU, IF and protein-localization components are not testable from these omics resources.\n\n## Recommended next action\n\nProceed only to a separately authorized descriptive C001 analysis using the focused RDS for Level A and H5AD `raw/X` for Level B; do not perform replicate-level inference.\n"""
    (out / "c001_resource_resolution.md").write_text(md)


if __name__ == "__main__":
    main()
