"""Create the C001 validation plan after inspecting selected public resources."""

import argparse
import base64
import csv
import gzip
import hashlib
import json
import math
import re
import statistics
import urllib.request
from collections import Counter
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def claim_record(document, claim_id):
    return next(item for item in document["claims"] if item["claim_id"] == claim_id)


def matrix_market_header(path):
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as handle:
        banner = handle.readline().strip()
        comments = []
        line = handle.readline()
        while line.startswith("%"):
            comments.append(line.strip()); line = handle.readline()
        dimensions = [int(x) for x in line.split()[:3]]
        first_entry = handle.readline().split()
    return {"banner": banner, "comments": comments, "dimensions": {
        "features": dimensions[0], "cells": dimensions[1], "nonzero_entries": dimensions[2]},
        "value_type": "real" if " real " in f" {banner.lower()} " else "integer" if " integer " in f" {banner.lower()} " else "unknown",
        "first_entry_preview": first_entry}


def parse_value(value):
    if value in {"", "NA", "NaN", "nan"}: return None
    try: return float(value)
    except ValueError: return value


def inspect_metadata(path):
    with gzip.open(path, "rt", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.reader(handle); header = next(reader); rows = list(reader)
    names = [header[0] or "cell_id", *header[1:]]
    columns = list(zip(*rows)) if rows else [[] for _ in names]
    summaries = {}
    priority_numeric = {"nCount_RNA", "nFeature_RNA", "percent.mt", "UMAP_1", "UMAP_2", "tricyclePosition",
                        "S_score", "G2M_score", "multiciliated_UMAP_1", "multiciliated_UMAP_2",
                        "multiciliated_pseudotime", "basal_pseudotime", "basal_UMAP_1", "basal_UMAP_2"}
    priority_categorical = {"orig.ident", "integrated_snn_res.0.3", "cluster_names", "subset_group",
                            "multiciliated_clusters", "multiciliated_cluster_names"}
    for name, values in zip(names, columns):
        parsed = [parse_value(x) for x in values]; nonmissing = [x for x in parsed if x is not None]
        numeric = nonmissing and all(isinstance(x, float) for x in nonmissing)
        unique = len(set(nonmissing))
        item = {"data_type": "numeric" if numeric else "categorical", "unique_value_count": unique,
                "na_count": len(parsed) - len(nonmissing)}
        if numeric and (name in priority_numeric or unique > 100):
            item.update({"min": min(nonmissing), "median": statistics.median(nonmissing),
                         "mean": statistics.fmean(nonmissing), "max": max(nonmissing)})
        if unique <= 100 and (not numeric or name in priority_categorical):
            item["value_counts"] = dict(sorted(Counter(str(x) for x in nonmissing).items()))
        summaries[name] = item
    cell_ids = columns[0] if columns else []
    return {"rows": len(rows), "columns": names, "cell_id_unique": len(set(cell_ids)) == len(cell_ids),
            "metadata_summary": summaries}


def inspect_level_b(matrix_path, metadata_path, geo_metadata):
    matrix = matrix_market_header(matrix_path); metadata = inspect_metadata(metadata_path)
    dimensions_equal = matrix["dimensions"]["cells"] == metadata["rows"]
    return {
        "inspection_status": "inspected_with_identity_hard_stop",
        "exact_input_files": [str(Path(matrix_path).resolve()), str(Path(metadata_path).resolve())],
        "matrix": matrix,
        "feature_identifiers": {"available": False, "reason": "The Matrix Market file has no row labels and GEO provides no feature companion file."},
        "gene_symbols": {"available": False, "reason": "No row-to-gene mapping is deposited with the selected matrix."},
        "cell_barcodes": {"metadata_cell_ids_available": True, "matrix_column_ids_available": False,
                          "exact_matching_possible": False, "dimension_count_equal": dimensions_equal,
                          "reason": "The metadata has cell IDs, but the Matrix Market columns are unlabeled. Equal counts do not prove positional identity."},
        "metadata": metadata,
        "time_point_column": {"available": False, "proxy": "orig.ident", "values": metadata["metadata_summary"].get("orig.ident", {}).get("value_counts", {})},
        "sample_or_library_column": "orig.ident",
        "cell_annotation_columns": [x for x in ("cluster_names", "subset_group", "multiciliated_clusters", "multiciliated_cluster_names") if x in metadata["columns"]],
        "pseudotime_columns": [x for x in metadata["columns"] if "pseudotime" in x.lower()],
        "phase_related_columns": [x for x in metadata["columns"] if any(k in x.lower() for k in ("tricycle", "s_score", "g2m"))],
        "umap_columns": [x for x in metadata["columns"] if "umap" in x.lower()],
        "retained_cell_relationship": {"matrix_cells": matrix["dimensions"]["cells"], "metadata_rows": metadata["rows"],
            "count_agreement": dimensions_equal, "status": "unverified_positional_correspondence"},
        "biological_replicate_assessment": {
            "processed_metadata_has_explicit_replicate_id": False,
            "orig_ident_values": metadata["metadata_summary"].get("orig.ident", {}).get("value_counts", {}),
            "geo_sample_records": geo_metadata.get("samples", []),
            "interpretation": "GEO lists four day-1 replicate accessions, but the processed metadata aggregates them as Ad1_agg_soupx. Ad3, Ad9_soupx and Ad36_soupx each appear as one processed library; independent replicate identity is unavailable for those time points.",
            "contradiction": "GEO characteristics label GSM7114132 as 6 days and GSM7114133 as 9 days, whereas sample/library names and the paper/code use Ad9 and Ad36. Time-point identity must be resolved before analysis."
        },
        "limitations": ["The selected matrix contains real-valued entries, not integer raw counts.",
                        "Feature identities and matrix-column barcodes are absent.",
                        "Exact barcode matching and gene-level independent scoring cannot currently be performed."],
    }


def fetch_code(url):
    request = urllib.request.Request(url, headers={"User-Agent": "scientific-paper-ai/0.2", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=60) as response: payload = json.load(response)
    text = base64.b64decode(payload["content"]).decode("utf-8", errors="replace")
    return text, payload.get("sha")


def code_reference(code, source, sha):
    packages = re.findall(r"^\s*library\(([^)]+)\)", code, flags=re.M)
    return {
        "source": source, "git_blob_sha": sha, "sha256": hashlib.sha256(code.encode()).hexdigest(),
        "inspection_method": "Static text inspection only; script was not executed.",
        "reported_author_method": {
            "selected_input_object": "v3/mcc_timecourse_v3_13dim.rds",
            "mcc_subsetting": ["Set identities to integrated_snn_res.0.3.", "Initial MCC subset used clusters 0, 8, 9 and 4.", "A subsequent clean MCC subset retained clusters 0 through 3 from the MCC subset."],
            "pseudotime": "Converted the clean MCC Seurat subset to monocle3, ran cluster_cells and learn_graph, interactively chose graph segments and ordered cells, then created 20 pseudotime bins.",
            "tricycle": "Converted the RNA assay to SingleCellExperiment, called project_cycle_space(species='mouse', gname.type='SYMBOL') and estimate_cycle_position, and stored tricyclePosition in Seurat metadata.",
            "phase_assignment": "Used explicit tricyclePosition angular cutoffs to label G1/G0, S and G2M-like states.",
            "gene_sets": "Read external local CSV files for human-to-MGI S and G2/M phase genes; those external files are not part of this script blob.",
            "genes_plotted": ["Hells", "Pcna", "Top2a", "Aurka", "Ccnd1", "Ccne1", "Ccnb1", "Cdk1", "Cdk4", "Cdk6"],
            "smoothing": "Used ggplot2 geom_smooth for several gene-versus-pseudotime plots and tricycle fit_periodic_loess for Top2a; no single prespecified inferential trajectory model was evident.",
            "transformations": ["AverageExpression summaries", "log1p of average expression in selected plots", "min-max normalized gene trajectories in later plotting code", "20 pseudotime/tricycle bins"],
            "object_relationship": "The selected full object is loaded and contains tricyclePosition, but MCC pseudotime is generated after subsetting and saved in a separate mccs_clean.rds object.",
            "packages_visible": sorted(set(packages)), "package_versions_visible": []
        },
        "proposed_independent_method": {
            "principle": "Retain author cell identities and initially deposited MCC pseudotime, but calculate S/G2M scores independently from documented mouse-compatible gene sets.",
            "differences_from_author": ["Do not use author tricycle labels as the Level B outcome.", "Do not reuse unpublished local gene-set CSVs without provenance.", "Use prespecified smooth models and uncertainty estimation rather than visual smoothing alone.", "Report observed peak order without forcing phase labels."],
        },
        "warnings": ["MCC graph segments were chosen interactively in the author script.", "External local gene-list files are referenced but not deposited in the inspected script.", "The selected full RDS is not the separate derived mccs_clean.rds containing MCC pseudotime."],
    }


def level_a_inventory(selection, local_path):
    if local_path and Path(local_path).is_file():
        return {"inspection_status": "requires_r_object_inspector_output", "available": True,
                "path": str(Path(local_path).resolve()), "message": "Run app.omics.r_object_inspector before finalizing this plan."}
    return {"inspection_status": "not_downloaded_size_guard", "available": False,
            "repository": selection["repository"], "identifier": selection["identifier"], "filename": selection["file"],
            "size_bytes": selection.get("size_bytes"), "size_gb": selection.get("size_bytes", 0) / 1024**3,
            "checksum": selection.get("checksum"), "processing_level": selection.get("processing_level"),
            "structure": {key: "unknown_until_download_and_inspection" for key in (
                "r_class", "seurat_version", "cells", "genes", "assays", "active_assay", "counts", "normalized_expression",
                "scale_data", "metadata_columns", "reductions", "umap", "pca", "cluster_annotations", "cell_type_annotations",
                "mcc_subset_annotations", "sample_identity", "time_point", "biological_replicate", "pseudotime",
                "mcc_specific_pseudotime", "tricyclePosition", "cell_cycle_phase_labels", "S.Score", "G2M.Score",
                "custom_multiciliation_cycle_scores", "author_final_cell_identity")},
            "reason": "The selected object exceeds the conservative 2 GB default and was not downloaded automatically."}


def build_plan(claim, mapped, level_a, level_b, code_ref, inputs):
    components = [
        {"component_id": "A", "name": "Ordered MCC differentiation trajectory", "levels": ["A", "B"], "status": "conditionally_testable", "question": "Do author-retained MCCs form an ordered transcriptional progression from precursor/intermediate to mature multiciliated cells?"},
        {"component_id": "B", "name": "Sequential S-like and G2/M-like transcriptional programs", "levels": ["A", "B"], "status": "conditionally_testable", "question": "Do independently calculated phase programs vary in an ordered fashion across MCC differentiation?"},
        {"component_id": "C", "name": "Cyclin and regulator ordering", "levels": ["A", "B"], "status": "conditionally_testable", "genes": ["Ccnd1", "Ccne1", "Ccnb1", "Cdk4", "Cdk6", "Cdk1"]},
        {"component_id": "D", "name": "Terminal return to G1/G0-like transcription", "levels": ["A", "B"], "status": "inferential_only", "warning": "Low S and G2/M scores alone will not be called positive G1/G0 evidence."},
    ]
    return {
        "claim_id": "C001", "claim": claim["claim"], "claim_coverage": "partial",
        "resources": {"level_A": mapped["recommended_resources"]["author_reproduction"],
                      "level_B": mapped["recommended_resources"]["independent_expression_check"],
                      "code_reference": mapped["recommended_resources"]["code_reproduction"]},
        "exact_inputs": inputs, "level_A_data_present": level_a, "level_B_data_present": level_b,
        "replicate_structure": level_b["biological_replicate_assessment"],
        "testable_components": components,
        "untestable_components": [{"component_id": "E", "name": "Nonproliferative nature", "status": "not_testable_from_current_omics",
            "reason": "RNA scores cannot replace raw EdU, H3S10P or FUCCI measurements."},
            *[{"name": x, "status": "not_testable_from_current_omics"} for x in claim["external_validation"]["untestable_components"]]],
        "figure_panel_mapping": [
            {"panel": "Fig. 1a", "status": "contextual", "reason": "Basal-cell canonical cycle reference."},
            {"panel": "Fig. 1b", "status": "computationally_testable", "components": ["A", "B", "D"]},
            {"panel": "Fig. 1c", "status": "computationally_testable", "components": ["C"]},
            {"panel": "Fig. 1d", "status": "not_independently_testable", "reason": "Raw IF images are unavailable."},
            {"panel": "Fig. 1e", "status": "not_independently_testable", "reason": "Raw FUCCI images and per-replicate measurements are unavailable."},
            {"panel": "Fig. 1f", "status": "schematic_not_data"},
            {"panel": "Extended Data Fig. 1", "status": "not_independently_testable", "reason": "IF staging images."},
            {"panel": "Extended Data Fig. 2a-f", "status": "computationally_testable_if_identity_hard_stops_resolved", "reason": "Time-course UMAP, pseudotime and phase-expression summaries."},
            {"panel": "Extended Data Fig. 3a-b", "status": "computationally_testable_if_identity_hard_stops_resolved", "reason": "Cell-cycle and ciliogenesis trajectories."},
            {"panel": "Extended Data Fig. 4", "status": "not_independently_testable", "reason": "EdU/H3S10P imaging and quantification are not deposited as analyzable raw data."}],
        "level_A_plan": [
            "After approved download, inspect the selected RDS with the existing safe R-object inspector.",
            "Verify object identity/checksum and whether MCC pseudotime is present in the full object or only mccs_clean.rds.",
            "Reproduce deposited UMAP, MCC subset membership, tricycle position/phase, pseudotime and cyclin trajectories without recalculating them.",
            "Label every result AUTHOR-DERIVED REPRODUCTION."],
        "level_B_plan": [
            "Resolve feature and cell identities before any expression analysis; do not assume positional order.",
            "Retain deposited cell annotations and MCC pseudotime initially, but do not use author tricycle labels as the outcome.",
            "Calculate independent mouse-compatible S and G2/M scores only after gene identifiers are recovered.",
            "Estimate observed program and regulator trajectories continuously and stratify by biological replicate where defensible."],
        "phase_program_strategy": {"S_and_G2M": "Use established documented mouse-compatible gene sets; record source, present and missing genes, and a prespecified scoring method.",
            "author_scores": "Use S_score, G2M_score and tricyclePosition only for Level A reproduction/comparison, not as independent Level B outcomes."},
        "g1g0_inference_strategy": {"status": "inferred_not_directly_measured", "positive_evidence": ["Ccnd1", "Cdk4", "Cdk6", "differentiation position"],
            "negative_evidence": "Decline of independently calculated S/G2M programs.", "prohibition": "Do not equate low S plus low G2M alone with a demonstrated terminal G1/G0 state or nonproliferation."},
        "pseudotime_strategy": {"regenerate": False, "initial_axis": "Deposited MCC-specific pseudotime if identity is verified", "scale": "0 to 1",
            "descriptive_bins": "Prespecified quantile or equal-width bins, documented before results", "continuous_model": "GAM or regression spline",
            "objective_metrics": ["S-score peak location", "G2/M-score peak location", "peak location for each reported regulator", "early/middle/late enrichment", "S-high/G2M-high overlap", "fraction of pseudotime dominated by each program"],
            "instruction": "Report observed ordering; do not force expected order or numerical thresholds."},
        "cyclin_trajectory_strategy": {"genes": ["Ccnd1", "Ccne1", "Ccnb1", "Cdk4", "Cdk6", "Cdk1"],
            "measure": "Independently identified expression values versus scaled MCC pseudotime", "outputs": ["smooth trajectory", "peak pseudotime", "uncertainty interval", "replicate-level curves when possible"]},
        "replicate_consistency_strategy": {"unit": "biological replicate/library, never individual cells", "planned": ["Program trends per replicate", "peak order per replicate", "direction consistency"],
            "current_constraint": "Processed metadata does not preserve usable replicate identity across all time points."},
        "statistical_plan": {"primary": "GAM/spline: independently calculated score or expression ~ s(pseudotime)",
            "uncertainty": ["Replicate-aware bootstrap confidence intervals for peak pseudotime if replicate identity is resolved", "Cell bootstrap only as descriptive sampling uncertainty, never biological-replicate inference"],
            "secondary": ["Replicate-level peak-order summaries", "Correlation with pseudotime where monotonicity is scientifically expected", "Permutation/bootstrap assessment of phase-order separation only if exchangeability is justified"],
            "avoid": ["Cell-level p-values presented as biological replication", "Arbitrary significance testing", "Forced expected peak order"]},
        "classification_rules": {
            "level_A": {"SUPPORTED": "Deposited author variables reproduce the key reported transcriptional trajectory and phase ordering.", "PARTIALLY_SUPPORTED": "Only some trajectory/ordering components reproduce or terminal G1/G0 remains inferential.", "NOT_SUPPORTED": "Deposited variables clearly conflict with the reported ordering.", "INCONCLUSIVE": "Required object, pseudotime or metadata are unavailable/unusable."},
            "level_B": {"SUPPORTED": "Independent S/G2M scores and regulator trajectories show the broad reported order with reasonable replicate consistency.", "PARTIALLY_SUPPORTED": "Some order is recovered, terminal G1/G0 remains inferential, or replicate consistency is incomplete.", "NOT_SUPPORTED": "Major independently observed ordering conflicts with the model.", "INCONCLUSIVE": "Feature/cell identity, pseudotime, or replicate structure is inadequate."},
            "overall_coverage_constraint": "C001 remains partial regardless of omics result because nonproliferative and protein/imaging components are outside scope."},
        "planned_figures": [
            {"figure": 1, "title": "Independent transcriptional programs across MCC differentiation", "content": "S and G2/M score curves versus MCC pseudotime with replicate uncertainty if available and explicitly inferred G1/G0-like evidence."},
            {"figure": 2, "title": "Cell-cycle regulator ordering across MCC pseudotime", "content": "Compact trajectories for Ccnd1, Ccne1, Ccnb1 and, space permitting, Cdk4, Cdk6 and Cdk1."}],
        "author_analysis_reference": code_ref,
        "limitations": ["Level A object has not been downloaded or structurally inspected.", "The selected Level B matrix lacks feature and cell identifiers.", "The selected matrix is real-valued rather than raw integer counts.", "Biological replicate identity is incomplete and time-point metadata are contradictory.", "Imaging, FUCCI, EdU and protein-localization evidence is outside current omics resources."],
        "hard_stop_conditions": [
            {"condition": "Level A selected RDS unavailable", "active": not level_a["available"], "action": "Require explicit large-file approval and checksum verification."},
            {"condition": "MCC pseudotime object mismatch", "active": True, "action": "Confirm whether mccs_clean.rds is required in addition to the selected full RDS."},
            {"condition": "Feature identifiers unavailable", "active": not level_b["feature_identifiers"]["available"], "action": "Do not calculate gene scores or trajectories."},
            {"condition": "Exact barcode mapping unavailable", "active": not level_b["cell_barcodes"]["exact_matching_possible"], "action": "Do not assume matrix-column order matches metadata-row order."},
            {"condition": "Contradictory time-point labels", "active": True, "action": "Resolve GEO characteristic labels against author code/paper before time-course inference."},
            {"condition": "Biological replicate identity incomplete", "active": True, "action": "Do not make replicate-aware inferential claims until resolved."}],
        "biological_validation_performed": False,
    }


def write_markdown(plan, path):
    lines = ["# C001 Finding 1 validation plan", "", f"**Coverage:** {plan['claim_coverage']}", "", "No biological validation was performed.", "",
             "## Resource status", "", f"- Level A: {plan['level_A_data_present']['inspection_status']}",
             f"- Level B: {plan['level_B_data_present']['inspection_status']}", "", "## Testable components", ""]
    lines += [f"- {x['component_id']}: {x['name']} — {x['status']}" for x in plan["testable_components"]]
    lines += ["", "## Outside current omics scope", ""] + [f"- {x['name']}" for x in plan["untestable_components"]]
    lines += ["", "## Active hard stops", ""] + [f"- {x['condition']}: {x['action']}" for x in plan["hard_stop_conditions"] if x["active"]]
    lines += ["", "## Statistical strategy", "", f"- Primary model: {plan['statistical_plan']['primary']}",
              "- Prioritize trajectory magnitude, peak order, replicate consistency and uncertainty.", "- Never use cells as biological replicates.", "",
              "## Planned figures", ""] + [f"- Figure {x['figure']}: {x['title']}" for x in plan["planned_figures"]]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description="Inspect C001 resources and generate a planning-only validation specification.")
    for name in ("claims", "evidence", "full_text", "claim_resource_map", "resource_inventory", "resource_download_plan", "geo_metadata", "level_b_data_dir", "output_dir"):
        p.add_argument("--" + name.replace("_", "-"), required=True)
    p.add_argument("--level-a-rds"); a = p.parse_args(); out = Path(a.output_dir); out.mkdir(parents=True, exist_ok=True)
    claims = read_json(a.claims); mapped_doc = read_json(a.claim_resource_map); inventory = read_json(a.resource_inventory)
    claim = claim_record(claims, "C001"); mapped = claim_record(mapped_doc, "C001")
    level_a_selection = mapped["recommended_resources"]["author_reproduction"]
    level_b_selection = mapped["recommended_resources"]["independent_expression_check"]
    level_a = level_a_inventory(level_a_selection, a.level_a_rds)
    (out / "levelA_r_object_inventory.json").write_text(json.dumps(level_a, indent=2) + "\n")
    matrix_path = Path(a.level_b_data_dir) / level_b_selection["file"]
    metadata_name = level_b_selection["required_companion_assets"][0]["file"]
    metadata_path = Path(a.level_b_data_dir) / metadata_name
    level_b = inspect_level_b(matrix_path, metadata_path, read_json(a.geo_metadata))
    (out / "levelB_data_inventory.json").write_text(json.dumps(level_b, indent=2, ensure_ascii=False) + "\n")
    code_selection = mapped["recommended_resources"]["code_reproduction"]
    code, sha = fetch_code(code_selection["url"]); code_ref = code_reference(code, code_selection["url"], sha)
    (out / "author_analysis_reference.json").write_text(json.dumps(code_ref, indent=2) + "\n")
    inputs = [str(Path(x).resolve()) for x in (a.claims, a.evidence, a.full_text, a.claim_resource_map, a.resource_inventory, a.resource_download_plan, a.geo_metadata, matrix_path, metadata_path)]
    plan = build_plan(claim, mapped, level_a, level_b, code_ref, inputs)
    (out / "finding1_validation_plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
    write_markdown(plan, out / "finding1_validation_plan.md")
    companions = [x for r in inventory["resources"] if r.get("repository") == "Zenodo" and r.get("identifier") == "10896100" for x in r.get("assets", []) if x.get("filename") == "mccs_clean.rds"]
    download = {"claim_id": "C001", "default_max_download_gb": 2, "files": [
        {"repository": "Zenodo", "identifier": level_a_selection["identifier"], "file": level_a_selection["file"], "url": level_a_selection["url"], "size_bytes": level_a_selection["size_bytes"], "checksum": level_a_selection["checksum"], "purpose": "Level A author-derived reproduction", "download": False, "requires_explicit_large_file_approval": True, "reason": "Selected object exceeds the 2 GB default."},
        *[{"repository": "Zenodo", "identifier": "10896100", "file": x["filename"], "url": x["url"], "size_bytes": x["size_bytes"], "checksum": x["checksum"], "purpose": "Potential MCC pseudotime companion identified by author code", "download": False, "requires_confirmation": True, "reason": "Author code stores MCC pseudotime in this separate derived object; confirm scope before download."} for x in companions]],
        "notes": ["Plan only; no download was performed."]}
    (out / "claim_download_plan.json").write_text(json.dumps(download, indent=2) + "\n")
    print(f"C001 planning outputs saved to: {out}")


if __name__ == "__main__": main()
