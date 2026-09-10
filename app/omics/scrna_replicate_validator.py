"""Replicate-aware validation of author-processed scRNA-seq perturbation data."""

import argparse
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Run unpaired replicate-aware composition and pseudobulk analyses."
    )
    parser.add_argument("--claims", required=True)
    parser.add_argument("--claim-dataset-map", required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--descriptive-validation", required=True)
    parser.add_argument("--state-proportions", required=True)
    parser.add_argument("--target-gene-expression", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--annotation-column", required=True)
    parser.add_argument("--intermediate-label", required=True)
    parser.add_argument("--state-label", action="append", required=True)
    parser.add_argument("--mcc-label", action="append", required=True)
    parser.add_argument("--target-gene", action="append", required=True)
    parser.add_argument("--biological-replicates-confirmed", action="store_true")
    parser.add_argument("--replicates-paired", action="store_true")
    parser.add_argument("--seed", type=int, default=245381)
    parser.add_argument("--rscript", default="Rscript")
    args = parser.parse_args()

    if not args.biological_replicates_confirmed:
        raise SystemExit(
            "Refusing inference: pass --biological-replicates-confirmed only after "
            "independence is established from experimental documentation."
        )
    if args.replicates_paired:
        raise SystemExit("Paired analysis is not implemented; this workflow is explicitly unpaired.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    config = {
        key: str(Path(getattr(args, key)).resolve())
        for key in (
            "claims", "claim_dataset_map", "plan", "descriptive_validation",
            "state_proportions", "target_gene_expression", "data_dir", "output_dir"
        )
    }
    config.update({
        "annotation_column": args.annotation_column,
        "intermediate_label": args.intermediate_label,
        "state_labels": args.state_label,
        "mcc_labels": args.mcc_label,
        "target_genes": args.target_gene,
        "biological_replicates_confirmed": True,
        "replicates_paired": False,
        "random_seed": args.seed,
    })
    config_path = output_dir / "replicate_validation_config.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    script = Path(__file__).with_name("scrna_replicate_validator.R")
    result = subprocess.run(
        [args.rscript, str(script), str(config_path)], text=True,
        capture_output=True, check=False,
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.returncode:
        raise SystemExit(result.stderr.strip() or "Replicate-aware validation failed in R")
    expected = [
        "cell_state_statistics.csv", "pseudobulk_sample_metadata.csv",
        "pseudobulk_counts.csv.gz", "pseudobulk_DE_all.csv",
        "target_gene_statistics.csv", "replicate_aware_validation.json",
        "validation_summary.md", "plots/cell_state_validation.png",
        "plots/cell_state_validation.pdf", "plots/target_gene_validation.png",
        "plots/target_gene_validation.pdf",
    ]
    missing = [name for name in expected if not (output_dir / name).is_file()]
    if missing:
        raise SystemExit("Missing expected outputs: " + ", ".join(missing))
    print(f"Replicate-aware outputs saved under: {output_dir}")


if __name__ == "__main__":
    main()
