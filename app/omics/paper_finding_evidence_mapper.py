"""Build a report-oriented paper finding/evidence map and validation freeze manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any


def _load(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_map(paper_root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    claims_doc = _load(paper_root / "scientific_claims.json")
    claims = {claim["claim_id"]: claim for claim in claims_doc["claims"]}
    omics = paper_root / "omics"
    result_paths = {
        "C001": omics / "C001/validation/finding1_validation.json",
        "C002": omics / "validation/C002/replicate_aware_validation.json",
        "C003": omics / "C003/validation/c003_validation.json",
        "C004": omics / "C004/validation/c004_validation.json",
    }
    results = {claim_id: _load(path) for claim_id, path in result_paths.items()}

    plot_root = "omics/E2F7/validation/plots"
    specifications = {
        "C001": {
            "finding": "A nonproliferative multiciliation cycle accompanies MCC differentiation",
            "status": "independently_checked_partial_coverage",
            "result": results["C001"]["overall_computational_assessment"],
            "summary": "Phase-like transcriptional ordering reproduced; nonproliferation, reporter dynamics, and protein localization were not independently tested.",
            "untested": ["PIP-FUCCI dynamics", "EdU/H3S10P nonproliferation evidence", "stage-matched cyclin/CDK protein localization", "canonical checkpoint activity"],
            "paper_panels": ["Fig. 1b–c", "Fig. 1e", "Fig. 1d", "Extended Data proliferation panels"],
            "plots": ["omics/C001/validation/plots/C001_program_trajectory_report.png", "omics/C001/validation/plots/C001_regulator_order.png"],
        },
        "C002": {
            "finding": "CDK4/6 activity promotes entry into the S-like MCC state",
            "status": "independently_checked_partial_coverage",
            "result": results["C002"]["classification"],
            "summary": "Deposited ribociclib scRNA-seq supports the predicted cell-state and target-expression changes; imaging, gain-of-function, and causal mechanism remain outside the independent check.",
            "untested": ["palbociclib imaging phenotype", "raw MCC and MYB/FOXJ1 image quantification", "Cyclin D1 gain-of-function phenotype", "direct CDK4/6 mechanism and in-vivo requirement"],
            "paper_panels": ["Fig. 2f–k", "Fig. 2b–e", "Fig. 2l–m"],
            "plots": ["omics/validation/C002/plots/cell_state_validation.png", "omics/validation/C002/plots/target_gene_validation.png"],
        },
        "C003": {
            "finding": "E2F7 represses the DNA-replication program during MCC differentiation",
            "status": "independently_checked_partial_coverage",
            "result": results["C003"]["overall_computational_assessment"],
            "summary": "E2f7 KO expression and replicated CUT&RUN occupancy converge on replication genes, but binding plus expression is not proof of direct causal repression and DNA synthesis was not independently tested.",
            "untested": ["EdU/DNA-synthesis phenotype", "E2F7 protein timing/localization", "causal action of individual bound regulatory elements", "genetic rescue"],
            "paper_panels": ["Fig. 3e–g", "Fig. 3h–i", "Fig. 3b–c"],
            "plots": [f"{plot_root}/E2F7_1_transcriptional_program_report.png", f"{plot_root}/E2F7_2_expression_cutrun_report.png"],
        },
        "C004": {
            "finding": "E2F7 terminates the S-like transcriptional program",
            "status": "independently_checked_partial_coverage",
            "result": results["C004"]["overall_computational_assessment"],
            "summary": "The deposited transcriptional trajectories support greater S-like/G2M-like overlap in E2f7 KO MCCs; causal phase termination and protein activity were not tested.",
            "untested": ["causal phase termination", "E2F7 protein activity timing", "checkpoint activity", "connection to centriole phenotypes"],
            "paper_panels": ["Fig. 3j–k"],
            "plots": [f"{plot_root}/E2F7_3_phase_overlap_report.png"],
        },
        "C005": {
            "finding": "E2F7 is required for centriole maturation, docking, and ciliogenesis",
            "status": "not_computationally_tested",
            "result": "NOT_TESTED",
            "summary": "The claim is represented by the paper's IF, TEM, and tissue phenotyping; no eligible deposited resource independently tests the central structural phenotype.",
            "untested": ["CCP110/DEUP1 persistence", "CEP164 recruitment", "centriole docking by TEM", "cilia abundance in vitro and in vivo"],
            "paper_panels": ["Fig. 4e–h", "Fig. 4i–k", "Fig. 4b–d"],
            "plots": [],
        },
        "C006": {
            "finding": "E2f8 is dispensable under the reported conditions",
            "status": "not_computationally_tested",
            "result": "NOT_TESTED",
            "summary": "The finding remains paper-only; E2f7-focused omics resources are supporting context, not an eligible independent test of E2f8 dispensability.",
            "untested": ["E2f8 single-perturbation phenotype", "combined E2f7/E2f8 phenotype", "condition-specific redundancy"],
            "paper_panels": ["Extended Data Fig. 10"],
            "plots": [],
        },
    }

    findings = []
    for claim_id in ["C001", "C002", "C003", "C004", "C005", "C006"]:
        claim = claims[claim_id]
        spec = specifications[claim_id]
        findings.append({
            "finding_id": claim_id,
            "finding": spec["finding"],
            "paper_claim": claim["claim"],
            "paper_figure_panels": [item["source"] for item in claim["supporting_evidence"]],
            "paper_evidence_types": sorted({item["evidence_type"] for item in claim["supporting_evidence"]}),
            "paper_evidence": claim["supporting_evidence"],
            "independent_validation_status": spec["status"],
            "independent_validation_result": spec["result"],
            "independent_validation_summary": spec["summary"],
            "independent_result_file": str(result_paths[claim_id].relative_to(paper_root)) if claim_id in result_paths else None,
            "what_remains_untested": spec["untested"],
            "best_paper_panels_to_show": spec["paper_panels"],
            "best_independent_plots_to_show": spec["plots"],
        })

    evidence_map = {
        "schema_version": "1.0",
        "paper_id": paper_root.name,
        "report_organization": "major_scientific_findings",
        "interpretation_rule": "Paper evidence is presented first; an independent check is attached only where an eligible deposited resource tests a meaningful claim component.",
        "findings": findings,
    }
    freeze = {
        "schema_version": "1.0",
        "paper_id": paper_root.name,
        "frozen_on": date.today().isoformat(),
        "claims": ["C001", "C002", "C003", "C004"],
        "exception_rule": "No re-analysis unless review of a report figure or audit record exposes a documented methodological or data error.",
        "methodological_correction_before_freeze": {
            "claim_id": "C003",
            "issue": "cameraPR had been supplied sign(logFC) multiplied by the edgeR quasi-likelihood F statistic.",
            "resolution": "For the one-coefficient, one-degree-of-freedom contrast, cameraPR now uses sign(logFC) multiplied by sqrt(F), a signed t-like statistic.",
            "effect_on_classification": "none",
        },
        "artifacts": [
            {
                "claim_id": claim_id,
                "path": str(path.relative_to(paper_root)),
                "sha256": _sha256(path),
                "assessment": specifications[claim_id]["result"],
            }
            for claim_id, path in result_paths.items()
        ],
    }
    return evidence_map, freeze


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--freeze-output", type=Path)
    args = parser.parse_args()
    evidence_map, freeze = build_map(args.paper_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence_map, indent=2) + "\n", encoding="utf-8")
    freeze_output = args.freeze_output or args.paper_root / "omics/validation_freeze_manifest.json"
    freeze_output.parent.mkdir(parents=True, exist_ok=True)
    freeze_output.write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    print(f"Saved evidence map: {args.output}")
    print(f"Saved freeze manifest: {freeze_output}")


if __name__ == "__main__":
    main()
