"""Build an auditable plan for scRNA-seq perturbation validation.

This module plans analyses only. It never loads expression values, performs
statistics, or draws biological conclusions.
"""

import argparse
import csv
import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


CONTROL_TERMS = {"control", "dmso", "vehicle", "untreated", "mock"}


def characteristic_map(sample):
    result = {}
    for value in sample.get("characteristics", []):
        if ":" in value:
            key, item = value.split(":", 1)
            result[key.strip().lower()] = item.strip()
    return result


def normalized(value):
    return re.sub(r"[^a-z0-9]+", "", str(value).lower())


def treatment_alias(value):
    words = re.findall(r"[A-Za-z]+", value)
    informative = [
        word.lower()
        for word in words
        if word.lower() not in {"um", "nm", "mm", "treatment", "treated"}
    ]
    return informative[-1] if informative else normalized(value)


def replicate_label(title):
    match = re.search(
        r"\breplicate(?:\s+[A-Za-z0-9_-]+)?\s+([A-Za-z0-9_-]+)",
        title,
        re.IGNORECASE,
    )
    return match.group(1) if match else ""


def library_id_from_matrix(filename, accession):
    name = filename
    if name.lower().endswith(".gz"):
        name = name[:-3]
    name = re.sub(r"_matrix\.mtx$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"^" + re.escape(accession) + r"_", "", name, flags=re.IGNORECASE)
    return name


def read_metadata_summary(path):
    opener = gzip.open if str(path).lower().endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        candidate_columns = [
            column
            for column in columns
            if normalized(column) in {
                "origident",
                "sample",
                "sampleid",
                "library",
                "replicate",
                "condition",
                "treatment",
                "cluster",
                "clusternames",
                "labeltransferclusters",
            }
            or any(term in column.lower() for term in ("cluster", "pseudotime", "phase"))
        ]
        counts = {column: Counter() for column in candidate_columns}
        rows = 0
        for row in reader:
            rows += 1
            for column in candidate_columns:
                counts[column][row.get(column, "")] += 1
    return {
        "filename": Path(path).name,
        "rows": rows,
        "columns": columns,
        "selected_value_counts": {
            column: [
                {"value": value, "count": count}
                for value, count in counter.most_common()
            ]
            for column, counter in counts.items()
            if len(counter) <= 100
        },
    }


def map_libraries(accession, inventory, geo_metadata):
    matrices = {
        library_id_from_matrix(item["filename"], accession): item
        for item in inventory.get("files", [])
        if item.get("classification") == "single_cell_matrix_market"
        and "_int_" not in item["filename"].lower()
    }
    samples = []
    for sample in geo_metadata.get("samples", []):
        characteristics = characteristic_map(sample)
        samples.append(
            {
                "gsm": sample.get("accession", ""),
                "title": sample.get("title", ""),
                "treatment": characteristics.get("treatment", ""),
                "genotype": characteristics.get("genotype", ""),
                "replicate_label": replicate_label(sample.get("title", "")),
            }
        )

    mappings = []
    uncertainties = []
    for library_id, matrix in sorted(matrices.items()):
        matches = []
        compact = normalized(library_id)
        for sample in samples:
            alias = normalized(treatment_alias(sample["treatment"]))
            replicate = normalized(sample["replicate_label"])
            if alias and replicate and alias in compact and compact.endswith(replicate):
                matches.append(sample)
        treatments = sorted({item["treatment"] for item in matches if item["treatment"]})
        replicates = sorted({item["replicate_label"] for item in matches if item["replicate_label"]})
        if len(treatments) != 1 or len(replicates) != 1:
            uncertainties.append(
                f"Library {library_id} did not map uniquely to one treatment and replicate."
            )
        treatment = treatments[0] if len(treatments) == 1 else ""
        replicate = replicates[0] if len(replicates) == 1 else ""
        role = (
            "control"
            if treatment_alias(treatment).lower() in CONTROL_TERMS
            else "perturbation"
            if treatment
            else "unclear"
        )
        mappings.append(
            {
                "processed_library_id": library_id,
                "group_label": treatment,
                "group_role": role,
                "replicate_label": replicate,
                "source_geo_records": [item["gsm"] for item in matches],
                "source_titles": [item["title"] for item in matches],
                "matrix_file": matrix["filename"],
                "matrix_dimensions": matrix.get("dimensions"),
                "mapping_basis": "Filename treatment/replicate token matched explicit GEO treatment and replicate labels.",
                "mapping_confidence": "high" if treatment and replicate else "low",
            }
        )
    roles = {item["group_role"] for item in mappings}
    if "control" not in roles or "perturbation" not in roles:
        uncertainties.append("Exactly one control role and at least one perturbation role were not resolved.")
    return mappings, uncertainties


def find_claim(claim_map, claim_id, accession):
    for claim in claim_map.get("claims", []):
        if claim.get("claim_id") != claim_id:
            continue
        if any(item.get("accession") == accession for item in claim.get("datasets", [])):
            return claim
        raise ValueError(f"Claim {claim_id} is not mapped to dataset {accession}")
    raise ValueError(f"Claim not found in claim dataset map: {claim_id}")


def build_validation_plan(claim_map, claim_id, accession, geo_metadata, inventory, data_dir):
    claim = find_claim(claim_map, claim_id, accession)
    mappings, uncertainties = map_libraries(accession, inventory, geo_metadata)
    metadata_files = [
        item["filename"]
        for item in inventory.get("files", [])
        if item.get("classification") == "single_cell_metadata"
    ]
    metadata_summaries = [
        read_metadata_summary(Path(data_dir) / filename) for filename in metadata_files
    ]
    processed_replicates = defaultdict(set)
    for item in mappings:
        processed_replicates[item["group_label"]].add(item["replicate_label"])
    candidate_counts = {
        group: len({value for value in values if value})
        for group, values in processed_replicates.items()
        if group
    }
    duplicate_geo_records = any(len(item["source_geo_records"]) > 1 for item in mappings)
    biological_status = "unclear"
    biological_reason = (
        "Processed libraries have replicate labels, but GEO contains multiple sequencing-platform "
        "records for each label. The metadata do not explicitly establish that A/B/C are independent "
        "biological replicates. Confirm provenance before inferential testing."
        if duplicate_geo_records
        else "Replicate labels are present, but biological independence is not explicitly stated."
    )
    if uncertainties:
        plan_status = "blocked_ambiguous_group_mapping"
    else:
        plan_status = "ready_for_descriptive_checks_replicate_inference_blocked"

    skipped_files = [
        item
        for item in inventory.get("files", [])
        if item.get("classification") == "unknown"
    ]
    local_filenames = {item.get("filename", "") for item in inventory.get("files", [])}
    advertised_but_not_present = [
        {
            "filename": item.get("filename", ""),
            "size_bytes": item.get("size_bytes"),
            "file_type": item.get("file_type", ""),
        }
        for item in geo_metadata.get("supplementary_files", [])
        if item.get("filename", "") not in local_filenames
    ]
    return {
        "plan_version": "1.0",
        "plan_status": plan_status,
        "claim_id": claim_id,
        "paper_claim": claim.get("claim", ""),
        "dataset": {
            "repository": "GEO",
            "accession": accession,
            "title": geo_metadata.get("title", ""),
            "organism": geo_metadata.get("organism", []),
            "detected_modality": inventory.get("dataset_assessment", {}).get(
                "detected_modality", "unclear"
            ),
        },
        "data_present": {
            "processed_library_count": len(mappings),
            "library_mappings": mappings,
            "metadata_files": metadata_summaries,
            "dataset_components": inventory.get("dataset_assessment", {}).get("components", {}),
            "unclassified_files": skipped_files,
            "advertised_but_not_present": advertised_but_not_present,
        },
        "group_mapping": {
            "status": "ambiguous" if uncertainties else "resolved",
            "groups": sorted(
                {
                    (item["group_label"], item["group_role"])
                    for item in mappings
                    if item["group_label"]
                }
            ),
            "mapping_uncertainties": uncertainties,
            "stop_if_ambiguous": True,
        },
        "replicate_structure": {
            "candidate_processed_replicates_per_group": candidate_counts,
            "biological_replicates_available": biological_status,
            "reason": biological_reason,
            "sequencing_records_are_not_counted_as_independent_replicates": True,
            "required_resolution": "Confirm that processed replicate labels denote independent biological cultures and determine whether labels are paired across groups.",
        },
        "claim_scope": {
            "testable_components": claim.get("testable_components", []),
            "currently_untestable_components": claim.get(
                "currently_untestable_components", []
            ),
        },
        "inference_policy": {
            "cell_level": {
                "allowed": [
                    "Cell and library counts",
                    "QC summaries",
                    "Descriptive cluster/state proportions by processed library",
                    "Descriptive expression or program-score distributions",
                ],
                "prohibited": "Cells must not be treated as independent biological replicates for treatment-effect significance testing.",
            },
            "biological_replicate_level": {
                "status": "blocked_pending_replicate_confirmation",
                "unit": "Independent biological sample/culture, not cell and not sequencing record",
                "rule": "Do not compute treatment-effect p-values until biological independence and pairing are confirmed.",
            },
        },
        "proposed_analyses": [
            {
                "analysis": "library_and_cell_qc",
                "inference_level": "descriptive",
                "status": "allowed",
            },
            {
                "analysis": "annotated_state_proportions_by_library",
                "inference_level": "cell-level summaries grouped by processed library",
                "status": "allowed_descriptive_only",
            },
            {
                "analysis": "replicate_level_state_proportion_comparison",
                "inference_level": "biological replicate",
                "status": "conditional_on_replicate_confirmation",
                "method": "Compare per-replicate proportions with effect sizes and uncertainty; use a replicate-aware compositional or count model only if design assumptions are supported.",
            },
            {
                "analysis": "pseudobulk_expression_comparison",
                "inference_level": "biological replicate within an explicitly annotated cell population",
                "status": "conditional_on_replicate_confirmation",
                "method": "Aggregate raw counts by biological replicate and annotation; use a replicate-aware count model. Never use cell-level differential-expression p-values as treatment inference.",
            },
        ],
        "inferential_hard_stop_conditions": [
            "Treatment/control mapping is ambiguous.",
            "Processed library identifiers cannot be reconciled with GEO metadata.",
            "Biological replicate independence is unavailable for inferential testing.",
            "Required cell-state annotations cannot be reconciled with deposited metadata.",
        ],
        "biological_validation_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(description="Plan scRNA perturbation validation without running it.")
    parser.add_argument("--claim-dataset-map", required=True)
    parser.add_argument("--claim-id", required=True)
    parser.add_argument("--accession", required=True)
    parser.add_argument("--geo-metadata", required=True)
    parser.add_argument("--data-inventory", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    claim_map = json.loads(Path(args.claim_dataset_map).read_text(encoding="utf-8"))
    geo_metadata = json.loads(Path(args.geo_metadata).read_text(encoding="utf-8"))
    inventory = json.loads(Path(args.data_inventory).read_text(encoding="utf-8"))
    if geo_metadata.get("accession") != args.accession:
        raise SystemExit("--accession does not match --geo-metadata")
    try:
        plan = build_validation_plan(
            claim_map,
            args.claim_id,
            args.accession,
            geo_metadata,
            inventory,
            args.data_dir,
        )
    except ValueError as error:
        raise SystemExit(str(error)) from error
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved validation plan without running biological analysis: {output}")


if __name__ == "__main__":
    main()
