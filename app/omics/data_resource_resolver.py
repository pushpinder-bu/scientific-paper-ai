"""Claim- and purpose-specific ranking of inspected public resources."""

import argparse
import json
import math
import re
from pathlib import Path


PURPOSES = ("author_reproduction", "independent_expression_check", "independent_full_reanalysis", "code_reproduction")
LEVELS = {"author_reproduction": "author_derived_reproduction", "independent_expression_check": "independent_expression_check",
          "independent_full_reanalysis": "independent_full_reanalysis", "code_reproduction": "code_reproduction"}


def component_modality(component):
    text = (component or "").lower()
    if any(x in text for x in ("cut&run", "cut and run", "cut-and-run", "occupancy", "peak file", "signal track")): return "cut_and_run"
    if any(x in text for x in ("single-cell", "single cell", "scrna", "pseudotime", "transcript", "gene-program", "gene expression")): return "scrna"
    if "bulk rna" in text or "rna-seq" in text: return "bulk_rna"
    if "atac" in text: return "atac"
    if "proteom" in text or "mass spect" in text: return "proteomics"
    if re.search(r"\btem\b", text) or any(x in text for x in ("electron micro", "micrograph", "docking", "ultrastruct")): return "electron_microscopy"
    if any(x in text for x in ("immunofluores", "raw if", "if-based", " from if", "fucci", "edu", "h3s10p", "co-stain", "protein-level", "staining")): return "immunofluorescence"
    if any(x in text for x in ("raw image", "imaging", "image data")): return "imaging"
    if any(x in text for x in ("animal", "in vivo", "tissue phenotyp")): return "animal_phenotype"
    if "flow cyt" in text or "facs" in text: return "flow_cytometry"
    if any(x in text for x in ("functional", "viability", "toxicity", "phenotype", "perturbation efficiency", "genotyping", "overexpression")): return "functional_assay"
    return "other"


def claim_requirements(claim):
    external = claim.get("external_validation", {})
    testable = list(external.get("testable_components", []))
    untestable = list(external.get("untestable_components", []))
    components = testable + untestable
    mapped = []
    for component in components:
        originally_testable = component in testable
        modality = component_modality(component)
        if modality == "other" and originally_testable and claim.get("omics_modality") in {"scrna", "bulk_rna", "cut_and_run", "atac", "proteomics"}:
            modality = claim["omics_modality"]
        mapped.append({"component": component, "modality": modality, "originally_testable": originally_testable})
    modalities = []
    for item in mapped:
        if item["modality"] not in modalities: modalities.append(item["modality"])
    return mapped, modalities


def observed_modality(resource, item):
    observed = item.get("likely_modality", "unknown")
    if observed == "unknown":
        for child in resource.get("child_resources", []):
            child_id = child.get("identifier") or child.get("accession")
            if child_id == item.get("resource_identifier") and child.get("likely_modality"):
                observed = child["likely_modality"]
                break
    if observed == "unknown" and item.get("processing_level") == "L4_analysis_ready_object" and any(x in item.get("filename", "").lower() for x in ("mcc", "ribo", "e2f7", "timecourse")):
        observed = "scrna"
    return observed


def modality_supports(required, observed):
    if required == observed: return True
    if required == "scrna" and observed in {"snrna", "cite_seq", "multiomics"}: return True
    if required == "imaging" and observed in {"immunofluorescence", "electron_microscopy", "image"}: return True
    return False


def tokens(text):
    stop = {"the", "and", "with", "from", "that", "this", "into", "cell", "cells", "data", "claim", "using", "only"}
    return {x for x in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(x) > 2 and x not in stop}


def claim_text(claim, legacy=None):
    ext = claim.get("external_validation", {})
    values = [claim.get("claim", ""), claim.get("omics_modality", ""), *ext.get("testable_components", []), *ext.get("required_data", [])]
    if legacy:
        values += legacy.get("testable_components", [])
        values += [x.get("role", "") for x in legacy.get("datasets", [])]
    return " ".join(values)


def score_asset(claim, resource, item, purpose, legacy=None):
    ctext = claim_text(claim, legacy); atext = " ".join(str(x) for x in (
        resource.get("repository"), resource.get("identifier"), resource.get("metadata", {}).get("title"),
        resource.get("metadata", {}).get("description"), item.get("filename"), item.get("likely_biological_content"), item.get("likely_modality")))
    overlap = tokens(ctext) & tokens(atext)
    key_terms = {x for x in tokens(ctext) if x in {"ribociclib", "e2f7", "pseudotime", "trajectory", "scrna", "seurat", "multiciliation", "cut", "run"}}
    matched_key = key_terms & tokens(atext)
    claim_relevance = min(1.0, 0.25 + 0.12 * len(overlap) + 0.2 * len(matched_key))
    required_modality = claim.get("omics_modality", "")
    observed = observed_modality(resource, item)
    modality_match = 1.0 if (required_modality in {"scrna", "snrna"} and observed == "scrna") or ("cut" in ctext.lower() and observed == "cut_and_run") else 0.6 if observed in {"rna", "scrna", "cut_and_run"} else 0.2
    cap = item.get("capabilities", {})
    true_caps = sum(v is True for v in cap.values())
    metadata_completeness = min(1.0, true_caps / 8)
    replicate_info = 1.0 if cap.get("biological_replicates") is True or cap.get("sample_metadata") is True else 0.4 if cap.get("sample_metadata") == "unknown" else 0.0
    lower_claim, lower_asset = ctext.lower(), atext.lower()
    if "ribociclib" in lower_claim:
        condition_match = any(x in lower_asset for x in ("ribociclib", "ribo"))
    elif "e2f7" in lower_claim:
        condition_match = "e2f7" in lower_asset or ("cut" in lower_claim and any(x in lower_asset for x in ("cutrun", "cutandrun", "cut&run", "cut_run")))
    elif any(x in lower_claim for x in ("pseudotime", "trajectory", "phase-like")):
        condition_match = any(x in lower_asset for x in ("timecourse", "time course", "one, three, nine", "pseudotime"))
    else:
        condition_match = True
    treatment_match = 1.0 if condition_match else 0.0
    focus_mismatch_penalty = 0.08 if "basal" in item.get("filename", "").lower() and "basal" not in lower_claim else 0.0
    level = item.get("processing_level", "unknown")
    author_value = {"L4_analysis_ready_object": 1.0 if resource.get("repository") == "Zenodo" else .9,
                    "L3_normalized_processed": .75, "L2_filtered_counts": .65, "L1_raw_counts": .5}.get(level, .2)
    independent_value = {"L1_raw_counts": 1.0, "L2_filtered_counts": .9, "L3_normalized_processed": .45, "L4_analysis_ready_object": .55, "L0_raw_sequencing": .3}.get(level, .1)
    if level == "L6_code" or cap.get("analysis_code") is True:
        filename_lower = item.get("filename", "").lower()
        if resource.get("repository") == "Zenodo":
            code_value = 1.0
        elif "analysis" in filename_lower:
            code_value = .92
        elif any(x in filename_lower for x in ("soupx", "doublet", "scrublet", "parameters")):
            code_value = .65
        else:
            code_value = .8
    else:
        code_value = .7 if resource.get("repository") in {"GitHub", "Zenodo"} and "script" in atext.lower() else 0.0
    provenance = 1.0 if resource.get("repository") in {"GEO", "Zenodo", "CELLxGENE"} else .9 if resource.get("repository") == "GitHub" else .5
    downloadable = 1.0 if item.get("downloadable") and not item.get("requires_authentication") else 0.0
    size = item.get("size_bytes")
    size_score = 1.0 if size is None or size <= 2 * 1024**3 else .5 if size <= 10 * 1024**3 else .2
    components = {"claim_relevance": claim_relevance, "modality_match": modality_match,
                  "sample_condition_match": treatment_match, "biological_replicate_information": replicate_info,
                  "metadata_completeness": metadata_completeness, "author_reproduction_value": author_value,
                  "independent_analysis_value": independent_value, "code_availability": code_value,
                  "provenance_confidence": provenance, "downloadability": downloadable, "size_practicality": size_score}
    components["focus_mismatch_penalty"] = focus_mismatch_penalty
    weights = {
        "author_reproduction": {"claim_relevance": .18, "modality_match": .12, "sample_condition_match": .08, "metadata_completeness": .14, "author_reproduction_value": .27, "provenance_confidence": .12, "downloadability": .05, "size_practicality": .04},
        "independent_expression_check": {"claim_relevance": .17, "modality_match": .14, "sample_condition_match": .11, "biological_replicate_information": .14, "metadata_completeness": .08, "independent_analysis_value": .21, "provenance_confidence": .08, "downloadability": .04, "size_practicality": .03},
        "independent_full_reanalysis": {"claim_relevance": .14, "modality_match": .14, "sample_condition_match": .08, "biological_replicate_information": .11, "metadata_completeness": .06, "independent_analysis_value": .30, "provenance_confidence": .08, "downloadability": .05, "size_practicality": .04},
        "code_reproduction": {"claim_relevance": .15, "sample_condition_match": .20, "code_availability": .35, "provenance_confidence": .15, "downloadability": .10, "size_practicality": .05},
    }[purpose]
    total = sum(components[k] * w for k, w in weights.items()) - focus_mismatch_penalty
    eligible = (level == "L6_code" or cap.get("analysis_code") is True) if purpose == "code_reproduction" else level not in {"L0_raw_sequencing", "L6_code", "unknown"} and modality_match >= .5 and condition_match
    return round(total, 4), components, eligible


def candidates(inventory):
    for resource in inventory.get("resources", []):
        for item in resource.get("assets", []):
            yield resource, item


def resolve_resources(claims, inventory, legacy_map=None):
    legacy_claims = {x.get("claim_id"): x for x in (legacy_map or {}).get("claims", [])}
    output = []
    all_scoring = []
    for claim in claims.get("claims", []):
        legacy = legacy_claims.get(claim.get("claim_id"))
        requirements, required_modalities = claim_requirements(claim)
        all_components = [x["component"] for x in requirements]
        recommendations = {}
        claim_scoring = []
        for purpose in PURPOSES:
            ranked = []
            for resource, item in candidates(inventory):
                total, components, eligible = score_asset(claim, resource, item, purpose, legacy)
                observed = observed_modality(resource, item)
                supported = [x["component"] for x in requirements if modality_supports(x["modality"], observed)]
                unsupported = [x for x in all_components if x not in supported]
                scientifically_eligible = bool(supported)
                if purpose == "code_reproduction":
                    scientifically_eligible = scientifically_eligible or any(
                        observed_modality(r, a) in required_modalities
                        for r, a in candidates(inventory) if a.get("processing_level") != "L6_code"
                    )
                eligible = eligible and scientifically_eligible
                record = {"claim_id": claim.get("claim_id"), "purpose": purpose, "resource_id": resource.get("resource_id"),
                          "repository": resource.get("repository"), "identifier": item.get("resource_identifier", resource.get("identifier")),
                          "file": item.get("filename"), "processing_level": item.get("processing_level"),
                          "size_bytes": item.get("size_bytes"), "checksum": item.get("checksum"), "url": item.get("url"), "scores": components,
                          "observed_modality": observed, "required_evidence_modalities": required_modalities,
                          "eligible_for_claim_validation": bool(supported),
                          "validation_components_supported": supported,
                          "unsupported_claim_components": unsupported,
                          "total_score": total, "eligible": eligible}
                all_scoring.append(record); claim_scoring.append(record); ranked.append(record)
            ranked = sorted((x for x in ranked if x["eligible"]), key=lambda x: (-x["total_score"], x["resource_id"], x["file"]))
            if ranked:
                best = ranked[0]
                recommendations[purpose] = {k: best[k] for k in ("resource_id", "repository", "identifier", "file", "processing_level", "url", "size_bytes", "checksum", "scores", "total_score")}
                recommendations[purpose]["required_companion_assets"] = []
                if purpose in {"independent_expression_check", "independent_full_reanalysis"} and best["processing_level"] in {"L1_raw_counts", "L2_filtered_counts"}:
                    for source_resource, source_item in candidates(inventory):
                        if source_item.get("resource_identifier") != best["identifier"] or source_item.get("filename") == best["file"]:
                            continue
                        name_lower = source_item.get("filename", "").lower()
                        if name_lower.endswith(("_raw.tar", ".fastq.gz", ".bam", ".cram")):
                            continue
                        primary_is_library_matrix = "_matrix.mtx" in best["file"].lower()
                        needed = (primary_is_library_matrix and any(x in name_lower for x in ("_matrix.mtx", "_barcodes", "_features", "metadata")) and "_int_counts" not in name_lower) or (not primary_is_library_matrix and "metadata" in name_lower)
                        if needed:
                            recommendations[purpose]["required_companion_assets"].append({
                                "resource_id": source_resource.get("resource_id"), "repository": source_resource.get("repository"),
                                "identifier": source_item.get("resource_identifier"), "file": source_item.get("filename"),
                                "processing_level": source_item.get("processing_level"), "url": source_item.get("url"),
                                "size_bytes": source_item.get("size_bytes"), "checksum": source_item.get("checksum"),
                                "reason": "Required companion or sibling-library asset for the selected count representation."
                            })
                recommendations[purpose]["validation_level"] = LEVELS[purpose]
                recommendations[purpose]["eligible_for_claim_validation"] = True
                recommendations[purpose]["validation_components_supported"] = best["validation_components_supported"]
                recommendations[purpose]["unsupported_claim_components"] = best["unsupported_claim_components"]
                recommendations[purpose]["claim_coverage"] = "full" if not best["unsupported_claim_components"] else "partial"
                recommendations[purpose]["confidence"] = "high" if best["total_score"] >= .8 else "moderate" if best["total_score"] >= .6 else "low"
                recommendations[purpose]["reason"] = {"author_reproduction": "Highest claim-relevant score for retaining author-derived processed state and metadata.",
                    "independent_expression_check": "Highest score for counts, sample conditions, replicate information, and practical access.",
                    "independent_full_reanalysis": "Least-processed practical count representation with relevant sample context; raw sequencing is not automatically selected.",
                    "code_reproduction": "Highest provenance-weighted score among paper-linked code assets."}[purpose]
            else:
                recommendations[purpose] = {"resource_id": None, "reason": "No inspected resource has a modality capable of testing a meaningful claim component.", "confidence": "none", "validation_level": LEVELS[purpose],
                    "eligible_for_claim_validation": False, "validation_components_supported": [],
                    "unsupported_claim_components": all_components, "claim_coverage": "none"}

        # LEVEL D combines one independently useful data asset per supported modality.
        multimodal_resources = []
        for required_modality in required_modalities:
            modality_candidates = [x for x in claim_scoring if x["purpose"] == "independent_full_reanalysis" and
                x["eligible_for_claim_validation"] and modality_supports(required_modality, x["observed_modality"]) and
                x["processing_level"] != "L6_code"]
            if modality_candidates:
                best = sorted(modality_candidates, key=lambda x: (-x["total_score"], x["resource_id"], x["file"]))[0]
                multimodal_resources.append({k: best.get(k) for k in ("resource_id", "repository", "identifier", "file", "processing_level", "url", "size_bytes")})
                multimodal_resources[-1].update({"role": f"Tests the {required_modality} component of the claim.",
                    "modality": required_modality, "validation_components_supported": best["validation_components_supported"],
                    "eligible_for_claim_validation": True, "claim_coverage": "partial" if best["unsupported_claim_components"] else "full"})
        distinct_modalities = {x["modality"] for x in multimodal_resources}
        level_d_active = len(distinct_modalities) >= 2
        multimodal = {"resources": multimodal_resources if level_d_active else [],
            "validation_level": "multimodal_or_functional_validation",
            "combined_validation_question": "Can complementary deposited modalities jointly support distinct testable components of the claim?" if level_d_active else "No inspected combination of at least two claim-relevant modalities is available.",
            "confidence": "high" if level_d_active and all(x["processing_level"] != "unknown" for x in multimodal_resources) else "moderate" if level_d_active else "none",
            "eligible_for_claim_validation": level_d_active,
            "claim_coverage": "full" if level_d_active and len({component for x in multimodal_resources for component in x["validation_components_supported"]}) == len(all_components) else "partial" if level_d_active else "none"}

        # Related but modality-ineligible data are retained explicitly as context.
        has_validation_resource = recommendations["author_reproduction"].get("resource_id") is not None
        context_candidates = [x for x in claim_scoring if not has_validation_resource and x["purpose"] == "author_reproduction" and not x["eligible_for_claim_validation"] and
                              x["processing_level"] not in {"L0_raw_sequencing", "L6_code", "unknown"} and x["scores"]["claim_relevance"] >= .6]
        supporting_context = []
        seen_context = set()
        for item in sorted(context_candidates, key=lambda x: (-x["total_score"], x["resource_id"], x["file"])):
            key = item["repository"]
            if key in seen_context: continue
            seen_context.add(key)
            supporting_context.append({"resource_id": item["resource_id"], "repository": item["repository"], "identifier": item["identifier"],
                "file": item["file"], "observed_modality": item["observed_modality"], "eligible_for_claim_validation": False,
                "validation_components_supported": [], "unsupported_claim_components": all_components,
                "claim_coverage": "supporting_only", "reason": "Biologically related molecular context, but its modality cannot test the claim's required evidence components."})
            if len(supporting_context) >= 3: break
        output.append({"claim_id": claim.get("claim_id"), "claim": claim.get("claim", ""),
                       "required_evidence_modalities": required_modalities, "component_modality_requirements": requirements,
                       "recommended_resources": recommendations, "multimodal_validation": multimodal,
                       "supporting_context": supporting_context})
    duplicate_buckets = {}
    for resource, item in candidates(inventory):
        checksum = item.get("checksum")
        size = item.get("size_bytes")
        normalized_name = re.sub(r"^(?:GSE\d+_|[0-9a-f-]{20,}\.)", "", item.get("filename", ""), flags=re.I).lower()
        key = ("checksum", checksum) if checksum else ("filename_size", normalized_name, size) if normalized_name and size is not None else None
        if key:
            duplicate_buckets.setdefault(key, []).append({"resource_id": resource.get("resource_id"), "repository": resource.get("repository"), "identifier": item.get("resource_identifier"), "file": item.get("filename"), "size_bytes": size})
    duplicate_groups = [{"detection_basis": list(key), "mirrors": values} for key, values in duplicate_buckets.items() if len(values) > 1]
    return {"schema_version": "1.0", "paper_id": claims.get("paper_id", ""), "validation_level_definitions": {
        "LEVEL_A": "author_derived_reproduction", "LEVEL_B": "independent_expression_check",
        "LEVEL_C": "independent_full_reanalysis", "LEVEL_D": "multimodal_or_functional_validation"},
        "claims": output, "candidate_scoring": all_scoring, "cross_repository_duplicate_groups": duplicate_groups}


def write_report(result, inventory, output):
    rows = ["# Public data discovery and resource selection", "", "## Public resources found", "",
            "| Repository | Identifier | Contents | Processing level | Recommended use |", "|---|---|---|---|---|"]
    recommended = {(r.get("resource_id"), r.get("file")): purpose for c in result["claims"] for purpose, r in c["recommended_resources"].items() if r.get("resource_id")}
    recommended.update({(r.get("resource_id"), r.get("file")): "multimodal_validation" for c in result["claims"] for r in c.get("multimodal_validation", {}).get("resources", [])})
    for resource in inventory.get("resources", []):
        if resource.get("assets"):
            levels = sorted({x.get("processing_level", "unknown") for x in resource["assets"]})
            uses = sorted({recommended[(resource.get("resource_id"), x.get("filename"))] for x in resource["assets"] if (resource.get("resource_id"), x.get("filename")) in recommended})
            contents = f"{len(resource['assets'])} inspected asset(s)"
        else: levels, uses, contents = ["unknown"], [], resource.get("inspection_status", "")
        rows.append(f"| {resource.get('repository')} | {resource.get('identifier')} | {contents} | {', '.join(levels)} | {', '.join(uses) or 'Not selected'} |")
    rows += ["", "## Claim resource recommendations", ""]
    for claim in result["claims"]:
        rows += [f"### {claim['claim_id']}", ""]
        for purpose, rec in claim["recommended_resources"].items():
            target = f"{rec.get('repository')} {rec.get('identifier')} — {rec.get('file')}" if rec.get("resource_id") else "No eligible inspected resource"
            rows.append(f"- {purpose}: {target} ({rec.get('confidence')}; coverage: {rec.get('claim_coverage')})")
        level_d = claim.get("multimodal_validation", {})
        if level_d.get("resources"):
            targets = "; ".join(f"{x['repository']} {x['identifier']} — {x['file']} ({x['modality']})" for x in level_d["resources"])
            rows.append(f"- multimodal_validation: {targets} (coverage: {level_d.get('claim_coverage')})")
        if claim.get("supporting_context"):
            targets = "; ".join(f"{x['repository']} {x['identifier']} — {x['file']}" for x in claim["supporting_context"])
            rows.append(f"- supporting_context only: {targets}")
        rows.append("")
    Path(output).write_text("\n".join(rows) + "\n")


def main():
    p = argparse.ArgumentParser(description="Resolve inspected resources by claim and purpose.")
    p.add_argument("--claims", required=True); p.add_argument("--inventory", required=True)
    p.add_argument("--claim-dataset-map"); p.add_argument("--output", required=True); p.add_argument("--report")
    a = p.parse_args(); claims = json.loads(Path(a.claims).read_text()); inv = json.loads(Path(a.inventory).read_text())
    legacy = json.loads(Path(a.claim_dataset_map).read_text()) if a.claim_dataset_map else None
    result = resolve_resources(claims, inv, legacy)
    out = Path(a.output); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    if a.report: write_report(result, inv, a.report)
    print(f"Resolved resources for {len(result['claims'])} claim(s): {out}")


if __name__ == "__main__": main()
