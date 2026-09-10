"""Run descriptive-only scRNA-seq perturbation validation through R."""

import argparse
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Calculate library-level descriptive scRNA summaries without inference."
    )
    parser.add_argument("--plan", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--annotation-column", required=True)
    parser.add_argument("--intermediate-label", required=True)
    parser.add_argument("--state-label", action="append", required=True)
    parser.add_argument("--mcc-label", action="append", required=True)
    parser.add_argument("--target-gene", action="append", required=True)
    parser.add_argument("--rscript", default="Rscript")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "plan": str(Path(args.plan).resolve()),
        "data_dir": str(Path(args.data_dir).resolve()),
        "output_dir": str(output_dir.resolve()),
        "annotation_column": args.annotation_column,
        "intermediate_label": args.intermediate_label,
        "state_labels": args.state_label,
        "mcc_labels": args.mcc_label,
        "target_genes": args.target_gene,
    }
    config_path = output_dir / "descriptive_validation_config.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    script = Path(__file__).with_name("scrna_descriptive_validator.R")
    result = subprocess.run(
        [args.rscript, str(script), str(config_path)],
        check=False,
        text=True,
        capture_output=True,
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or "Descriptive validation failed in R")
    expected = [
        "state_proportions_by_library.csv",
        "state_proportions.png",
        "state_proportions.pdf",
        "target_gene_expression_by_library.csv",
        "target_gene_expression.png",
        "target_gene_expression.pdf",
        "descriptive_validation.json",
    ]
    missing = [name for name in expected if not (output_dir / name).is_file()]
    if missing:
        raise SystemExit(f"Expected outputs were not created: {', '.join(missing)}")
    print(f"Descriptive validation outputs saved under: {output_dir}")


if __name__ == "__main__":
    main()
