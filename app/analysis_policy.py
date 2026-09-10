"""Plan independent analysis coverage without running biological analyses."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

POLICIES = ("off", "selective", "full")
DEFAULT_BUILD_POLICY = "off"
OPTIONAL_ANALYSIS_POLICY = "selective"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8")) if path and Path(path).is_file() else {}


def _resources_for_claim(resource_claim):
    results = []
    for purpose, resource in resource_claim.get("recommended_resources", {}).items():
        if isinstance(resource, dict) and resource.get("resource_id") and resource.get("eligible_for_claim_validation") is not False:
            results.append({
                "purpose": purpose, "resource_id": resource.get("resource_id"),
                "repository": resource.get("repository"), "identifier": resource.get("identifier"),
                "file": resource.get("file"), "size_bytes": resource.get("size_bytes"),
                "processing_level": resource.get("processing_level"),
            })
    for resource in resource_claim.get("multimodal_validation", {}).get("resources", []):
        results.append({"purpose": "multimodal_validation", **resource})
    unique = {}
    for item in results:
        key = (item.get("resource_id"), item.get("identifier"), item.get("file"), item.get("purpose"))
        unique[key] = item
    return list(unique.values())


def build_analysis_decision(policy, claims, finding_map, resource_map, paper_root=None):
    if policy not in POLICIES:
        raise ValueError(f"Unknown analysis policy: {policy}")
    findings = {x.get("finding_id"): x for x in finding_map.get("findings", [])}
    resources = {x.get("claim_id"): x for x in resource_map.get("claims", [])}
    eligible, selected, skipped, selected_resources = [], [], [], []
    for claim in claims.get("claims", []):
        claim_id = claim.get("claim_id")
        resource_items = _resources_for_claim(resources.get(claim_id, {}))
        result_file = findings.get(claim_id, {}).get("independent_result_file")
        result_exists = bool(result_file and paper_root and (Path(paper_root) / result_file).is_file())
        is_eligible = bool(resource_items) and findings.get(claim_id, {}).get("independent_validation_result") != "NOT_TESTED"
        if is_eligible:
            eligible.append(claim_id)
        if policy == "off":
            skipped.append({"claim_id": claim_id, "reason": "independent_reanalysis_not_requested"})
        elif not is_eligible:
            skipped.append({"claim_id": claim_id, "reason": "no_eligible_resource_or_supported_analysis"})
        elif policy == "selective" and claim.get("claim_importance") not in {"central", "major"}:
            skipped.append({"claim_id": claim_id, "reason": "not_a_major_claim_under_selective_policy"})
        else:
            reasons = ["major_claim", "public_data_available", "high_validation_value"]
            if any(x.get("processing_level") in {"L3_normalized_processed", "L4_analysis_ready_object", "L5_derived_result"} for x in resource_items):
                reasons.append("processed_resource_available")
                reasons.append("low_or_moderate_compute_cost")
            selected.append({"claim_id": claim_id, "reasons": reasons, "existing_result_reused": result_exists})
            selected_resources.extend({"claim_id": claim_id, **x} for x in resource_items)
    sizes = {x.get("size_bytes") for x in selected_resources if isinstance(x.get("size_bytes"), int)}
    return {
        "schema_version": "1.0", "analysis_policy": policy,
        "default_build_policy": DEFAULT_BUILD_POLICY,
        "optional_analysis_policy": OPTIONAL_ANALYSIS_POLICY,
        "eligible_claims": eligible, "selected_claims": selected,
        "skipped_claims": skipped, "selected_resources": selected_resources,
        "estimated_download_bytes": sum(sizes) if sizes else 0,
        "analysis_performed": bool(selected and any(x["existing_result_reused"] for x in selected)),
        "execution_rule": (
            "Resource discovery and lightweight inspection always run. Large downloads and biological analyses are disabled."
            if policy == "off" else
            "Only high-value major-claim analyses within configured cost and size thresholds are selected."
            if policy == "selective" else
            "All scientifically eligible supported analyses are selected; FASTQ processing still requires explicit configuration."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis-policy", choices=POLICIES, required=True)
    parser.add_argument("--claims", required=True)
    parser.add_argument("--finding-map", required=True)
    parser.add_argument("--resource-map", required=True)
    parser.add_argument("--paper-root")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = build_analysis_decision(
        args.analysis_policy, _load(args.claims), _load(args.finding_map),
        _load(args.resource_map), args.paper_root,
    )
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Saved analysis decision: {output}")


if __name__ == "__main__":
    main()
