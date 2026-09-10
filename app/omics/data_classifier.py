"""Classify downloaded omics files using lightweight content inspection."""

import argparse
import csv
import gzip
import json
from pathlib import Path


def open_text(path):
    opener = gzip.open if path.name.lower().endswith(".gz") else open
    return opener(path, "rt", encoding="utf-8", errors="replace")


def inspect_matrix_market(path):
    observations = []
    with open_text(path) as handle:
        banner = handle.readline().strip()
        observations.append(banner)
        for line in handle:
            if not line.startswith("%"):
                parts = line.split()
                dimensions = [int(x) for x in parts[:3]] if len(parts) >= 3 else None
                return "single_cell_matrix_market", "high", dimensions, observations
    return "unknown", "low", None, observations


def inspect_delimited(path):
    with open_text(path) as handle:
        lines = [handle.readline().rstrip("\n") for _ in range(6)]
    lines = [line for line in lines if line]
    observations = [f"Header preview: {lines[0][:300]}"] if lines else ["File is empty"]
    if not lines:
        return "unknown", "low", None, observations
    delimiter = "\t" if lines[0].count("\t") >= lines[0].count(",") else ","
    rows = list(csv.reader(lines, delimiter=delimiter))
    width = max((len(row) for row in rows), default=0)
    header = [x.strip().lower() for x in rows[0]]
    dimensions = [None, width]
    joined = " ".join(header)
    first_col = [row[0].lower() for row in rows[1:] if row]
    preview_text = " ".join(" ".join(row).lower() for row in rows[:6])
    if any(x in joined for x in ("barcode", "cell_id", "cell barcode")) and any(
        x in joined for x in ("cluster", "cell_type", "sample", "fraction")
    ):
        return "single_cell_metadata", "high", dimensions, observations
    if any(x in joined for x in ("orig.ident", "cluster", "pseudotime", "umap_1")) and any(
        x in joined for x in ("cluster", "pseudotime", "orig.ident")
    ):
        return "single_cell_metadata", "high", dimensions, observations
    if any(x in joined for x in ("antibody", "adt", "protein")) or any("adt" in x for x in first_col):
        return "adt_matrix", "moderate", dimensions, observations
    if width == 1 and ("barcode" in path.name.lower() or all(len(x) >= 12 for x in first_col)):
        return "barcode_file", "moderate", dimensions, observations
    if (
        any(x in joined for x in ("gene_id", "gene_name", "feature_type"))
        or "gene expression" in preview_text
        or (first_col and all(value.startswith(("ens", "gene")) for value in first_col))
    ) and width <= 4:
        return "feature_metadata", "high", dimensions, observations
    if any(x in joined for x in ("sample", "condition", "treatment", "donor")) and width < 30:
        return "sample_metadata", "moderate", dimensions, observations
    numeric = 0
    total = 0
    integer = 0
    for row in rows[1:]:
        for value in row[1:]:
            total += 1
            try:
                number = float(value)
                numeric += 1
                integer += number.is_integer() and number >= 0
            except ValueError:
                pass
    if total and numeric / total > 0.8:
        if integer / total > 0.95:
            return "bulk_counts_matrix", "moderate", dimensions, observations
        return "bulk_expression_matrix", "moderate", dimensions, observations
    return "unknown", "low", dimensions, observations


def inspect_hdf5(path):
    observations = []
    with path.open("rb") as handle:
        signature = handle.read(8)
    if signature != b"\x89HDF\r\n\x1a\n":
        return "unknown", "high", None, ["File does not have an HDF5 signature"]
    observations.append("HDF5 binary signature verified")
    try:
        import h5py
    except ImportError:
        observations.append("HDF5 signature recognized; h5py unavailable for structure inspection")
        classification = "single_cell_h5ad" if path.suffix.lower() == ".h5ad" else "single_cell_h5"
        return classification, "moderate", None, observations
    with h5py.File(path, "r") as handle:
        keys = list(handle.keys())
        observations.append(f"Top-level HDF5 keys: {keys}")
        classification = "single_cell_h5ad" if {"X", "obs", "var"}.issubset(keys) else "single_cell_h5"
        dimensions = list(handle["X"].shape) if "X" in handle and hasattr(handle["X"], "shape") else None
    return classification, "high", dimensions, observations


def inspect_r_object(path):
    try:
        with path.open("rb") as raw_handle:
            is_gzip = raw_handle.read(2) == b"\x1f\x8b"
        if is_gzip:
            with gzip.open(path, "rb") as handle:
                first_layer = handle.read(16)
            if first_layer.startswith(b"\x1f\x8b"):
                with gzip.open(path, "rb") as outer:
                    with gzip.GzipFile(fileobj=outer, mode="rb") as inner:
                        prefix = inner.read(16)
                compression = "double-gzip-compressed"
            else:
                prefix = first_layer
                compression = "gzip-compressed"
        else:
            with path.open("rb") as handle:
                prefix = handle.read(16)
            compression = "uncompressed"
    except (OSError, EOFError) as error:
        return "unknown", "high", None, [f"Could not read compressed R object: {error}"]
    if prefix.startswith((b"X\n", b"A\n", b"B\n")):
        return "r_object", "high", None, [f"{compression} R serialization header verified"]
    return "r_object", "low", None, [f"{compression} file; R serialization header not confirmed"]


def classify_file(path):
    lower = path.name.lower()
    if lower.endswith((".mtx", ".mtx.gz")):
        classification, confidence, dimensions, observations = inspect_matrix_market(path)
    elif lower.endswith((".h5", ".h5ad")):
        classification, confidence, dimensions, observations = inspect_hdf5(path)
    elif lower.endswith((".rds", ".rds.gz")):
        classification, confidence, dimensions, observations = inspect_r_object(path)
    elif lower.endswith((".csv", ".csv.gz", ".tsv", ".tsv.gz", ".txt", ".txt.gz")):
        classification, confidence, dimensions, observations = inspect_delimited(path)
    else:
        classification, confidence, dimensions, observations = "unknown", "low", None, ["Unsupported or unrecognized file format"]
    roles = {
        "single_cell_matrix_market": "Sparse single-cell assay matrix",
        "single_cell_h5": "Single-cell HDF5 matrix/container",
        "single_cell_h5ad": "Annotated single-cell dataset",
        "single_cell_metadata": "Per-cell annotations",
        "adt_matrix": "Antibody-derived tag measurements",
        "feature_metadata": "Gene/feature annotations",
        "barcode_file": "Cell barcode identifiers",
        "sample_metadata": "Sample or condition annotations",
        "bulk_counts_matrix": "Integer expression counts",
        "bulk_expression_matrix": "Normalized or transformed expression values",
        "r_object": "R serialized data object",
        "unknown": "Undetermined",
    }
    return {"filename": path.name, "classification": classification, "confidence": confidence, "dimensions": dimensions, "observations": observations, "possible_role": roles[classification]}


def classify_dataset(data_dir, r_object_inventory=None):
    files = [classify_file(path) for path in sorted(Path(data_dir).iterdir()) if path.is_file()]
    classes = {item["classification"] for item in files}
    components = {
        "rna_matrix": bool(classes & {"single_cell_matrix_market", "single_cell_h5", "single_cell_h5ad", "bulk_counts_matrix", "bulk_expression_matrix"}),
        "adt_matrix": "adt_matrix" in classes,
        "cell_metadata": bool(classes & {"single_cell_metadata", "single_cell_h5ad"}),
        "sample_metadata": bool(classes & {"sample_metadata", "single_cell_metadata", "single_cell_h5ad"}),
        "cluster_annotations": any("cluster" in " ".join(x["observations"]).lower() for x in files),
    }
    r_inventory = None
    if r_object_inventory:
        inventory_path = Path(r_object_inventory)
        if not inventory_path.is_file():
            raise FileNotFoundError(f"R object inventory not found: {inventory_path}")
        r_inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        r_components = r_inventory.get("cite_seq_components", {})
        components["rna_matrix"] = components["rna_matrix"] or bool(
            r_components.get("rna_assay")
        )
        components["adt_matrix"] = components["adt_matrix"] or bool(
            r_components.get("adt_or_antibody_assay")
        )
        components["cell_metadata"] = components["cell_metadata"] or bool(
            r_inventory.get("details", {}).get("metadata_column_names")
        )
        components["sample_metadata"] = components["sample_metadata"] or bool(
            r_components.get("sample_or_fraction_metadata")
        )
        components["cluster_annotations"] = components["cluster_annotations"] or bool(
            r_components.get("cluster_annotations")
        )
    if components["rna_matrix"] and components["adt_matrix"]:
        modality = "cite_seq"
    elif r_inventory is not None and components["rna_matrix"]:
        modality = "scrna"
    elif classes & {"single_cell_matrix_market", "single_cell_h5", "single_cell_h5ad"}:
        modality = "scrna"
    elif classes & {"bulk_counts_matrix", "bulk_expression_matrix"}:
        modality = "bulk_rna"
    else:
        modality = "unclear"
    limitations = [f"Missing {key.replace('_', ' ')}." for key, value in components.items() if not value]
    suitable = components["rna_matrix"] and components["sample_metadata"]
    result = {
        "files": files,
        "dataset_assessment": {
            "detected_modality": modality,
            "components": components,
            "suitable_for_validation": suitable,
            "limitations": limitations,
        },
    }
    if r_inventory is not None:
        result["r_object_inventory"] = r_inventory
    return result


def main():
    parser = argparse.ArgumentParser(description="Classify downloaded omics files.")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--r-object-inventory",
        default=None,
        help="Optional r_object_inventory.json used to refine dataset components.",
    )
    args = parser.parse_args()
    inventory = classify_dataset(args.data_dir, args.r_object_inventory)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    print(f"Classified {len(inventory['files'])} files; inventory: {output}")


if __name__ == "__main__":
    main()
