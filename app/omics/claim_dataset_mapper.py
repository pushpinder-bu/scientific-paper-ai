"""Deterministically map discovered public datasets to scientific claims."""

import argparse
import json
import re
from pathlib import Path


ACCESSION_RE = re.compile(r"\bGSE\d+\b")


def normalized_text(*values):
    text = " ".join(str(value) for value in values if value)
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def metadata_text(metadata):
    sample_text = []
    for sample in metadata.get("samples", []):
        sample_text.extend([sample.get("title", ""), *sample.get("characteristics", [])])
    return normalized_text(
        metadata.get("title", ""),
        metadata.get("summary", ""),
        metadata.get("geo_study_type", ""),
        *sample_text,
        *(item.get("filename", "") for item in metadata.get("supplementary_files", [])),
    )


def dataset_tags(metadata):
    text = metadata_text(metadata)
    tags = set()
    patterns = {
        "ribociclib": ("ribociclib", " ribo ", "10 um ribo"),
        "palbociclib": ("palbociclib",),
        "e2f7": ("e2f7",),
        "knockout": ("knockout", "e2f7 -/-", "e2f7−/−"),
        "wild_type": ("wild type", "wildtype", "control"),
        "temporal": ("time course", "timecourse", "1 day", "3 days", "9 days", "36 days"),
        "cut_and_run": ("cut run", "narrowpeak", "binding sites"),
        "gfp_control": ("nls gfp", "gfp antibody"),
    }
    padded = f" {text} "
    for tag, needles in patterns.items():
        if any(needle in padded for needle in needles):
            tags.add(tag)
    return tags


def component_requirements(component, claim):
    raw = f"{component} {claim.get('claim', '')}"
    text = normalized_text(raw)
    tags = set()
    if "ribociclib" in text:
        tags.add("ribociclib")
    if "palbociclib" in text:
        tags.add("palbociclib")
    if "e2f7" in text:
        tags.add("e2f7")
    if (
        re.search(r"e2f7\s*(?:knockout|null|ko|/)", text)
        or "e2f7 versus" in text
        or re.search(r"e2f7\s*[−-]/[−-]", raw, re.IGNORECASE)
    ):
        tags.add("knockout")
    if any(term in text for term in ("pseudotime", "trajectory", "ordering", "progression")):
        tags.add("temporal")
    if any(term in text for term in ("cut run", "occupancy", "binding", "peak file", "signal track")):
        modality = "cut_and_run"
    elif any(term in text for term in ("scrna", "single cell", "cluster", "pseudotime", "transcript", "gene")):
        modality = "scrna"
    else:
        modality = claim.get("omics_modality", "none")
    return modality, tags


def modality_compatible(required, observed):
    if required == "cut_and_run":
        return observed == "cut_and_run"
    if required in {"scrna", "snrna"}:
        return observed in {"scrna", "snrna", "cite_seq", "multiomics"}
    if required == "multiomics":
        return observed in {"scrna", "snrna", "cite_seq", "multiomics", "cut_and_run"}
    if required in {"none", "other", ""}:
        return False
    return required == observed


def dataset_role(metadata):
    tags = dataset_tags(metadata)
    modality = metadata.get("likely_modality", "unclear")
    if "ribociclib" in tags and modality == "scrna":
        return "ribociclib perturbation scRNA-seq"
    if {"e2f7", "knockout"}.issubset(tags) and modality == "scrna":
        return "E2f7 knockout versus wild-type scRNA-seq"
    if "temporal" in tags and modality == "scrna":
        return "multiciliation time-course scRNA-seq"
    if modality == "cut_and_run":
        return "E2F7 CUT&RUN with deposited controls"
    return metadata.get("title", "Public GEO dataset")


def load_geo_metadata(metadata_dir):
    if not metadata_dir:
        return {}
    root = Path(metadata_dir)
    datasets = {}
    if not root.is_dir():
        return datasets
    for path in sorted(root.rglob("geo_metadata.json")):
        try:
            metadata = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        accession = metadata.get("accession", "").upper()
        if accession:
            metadata["_metadata_path"] = str(path)
            datasets[accession] = metadata
    return datasets


def candidate_accessions(manifest, full_text, datasets):
    accessions = {
        item.get("accession", "").upper()
        for item in manifest.get("accessions", [])
        if item.get("repository", "").upper() == "GEO"
    }
    accessions.update(item.upper() for item in ACCESSION_RE.findall(full_text))
    accessions.update(datasets)
    for metadata in list(datasets.values()):
        accessions.update(item.get("accession", "").upper() for item in metadata.get("subseries", []))
    return {item for item in accessions if item}


def score_dataset(component, claim, metadata):
    required_modality, required_tags = component_requirements(component, claim)
    observed_modality = metadata.get("likely_modality", "unclear")
    if not modality_compatible(required_modality, observed_modality):
        return None
    observed_tags = dataset_tags(metadata)
    discriminating = required_tags & {
        "ribociclib",
        "palbociclib",
        "knockout",
        "cut_and_run",
    }
    if not discriminating and "temporal" in required_tags:
        discriminating = {"temporal"}
    if discriminating and not discriminating.issubset(observed_tags):
        return None
    score = 4 + 2 * len(required_tags & observed_tags)
    if metadata.get("processed_data_available"):
        score += 1
    confidence = "high" if score >= 7 else "moderate" if score >= 5 else "low"
    return score, confidence


def map_claim(claim, datasets):
    external = claim.get("external_validation", {})
    theoretical = external.get("status", "unclear")
    components = list(external.get("testable_components", []))
    original_untestable = list(external.get("untestable_components", []))
    if theoretical == "none" or claim.get("omics_modality") == "none":
        return {
            "claim_id": claim.get("claim_id", ""),
            "claim": claim.get("claim", ""),
            "theoretical_testability": "none",
            "datasets": [],
            "testable_components": [],
            "currently_untestable_components": original_untestable or components,
            "data_availability_status": "not_applicable",
            "validation_readiness": "not_applicable",
            "mapping_notes": ["The claim has no deposited-omics validation component."],
        }

    mapped_components = []
    unmapped_components = []
    selected = {}
    ambiguous = False
    notes = []
    for component in components:
        scored = []
        for accession, metadata in datasets.items():
            if metadata.get("is_superseries"):
                continue
            result = score_dataset(component, claim, metadata)
            if result:
                scored.append((result[0], accession, result[1], metadata))
        if not scored:
            unmapped_components.append(component)
            notes.append(f"No inspected dataset matched component: {component}")
            continue
        scored.sort(reverse=True, key=lambda item: (item[0], item[1]))
        best_score = scored[0][0]
        best = [item for item in scored if item[0] == best_score]
        if len(best) > 1:
            ambiguous = True
            unmapped_components.append(component)
            notes.append(
                f"Ambiguous component mapping ({', '.join(item[1] for item in best)}): {component}"
            )
            continue
        _, accession, confidence, metadata = best[0]
        mapped_components.append(component)
        selected[accession] = {
            "repository": "GEO",
            "accession": accession,
            "modality": metadata.get("likely_modality", "unclear"),
            "role": dataset_role(metadata),
            "confidence": confidence,
        }

    if ambiguous:
        readiness = "ambiguous_mapping"
    elif mapped_components and not unmapped_components:
        readiness = "ready"
    elif mapped_components:
        readiness = "partial"
    else:
        readiness = "missing_data"
    mapped_metadata = [datasets[item] for item in selected]
    if not mapped_metadata:
        availability = "missing"
    elif all(item.get("processed_data_available") for item in mapped_metadata):
        availability = "available"
    else:
        availability = "partial"
    currently_untestable = original_untestable + unmapped_components
    if mapped_components and not currently_untestable:
        resolved_testability = "full"
    elif mapped_components:
        resolved_testability = "partial"
    elif components:
        resolved_testability = "unclear"
    else:
        resolved_testability = "none"
    return {
        "claim_id": claim.get("claim_id", ""),
        "claim": claim.get("claim", ""),
        "theoretical_testability": resolved_testability,
        "datasets": list(selected.values()),
        "testable_components": mapped_components,
        "currently_untestable_components": currently_untestable,
        "data_availability_status": availability,
        "validation_readiness": readiness,
        "mapping_notes": notes,
    }


def build_claim_dataset_map(claims, full_text, manifest, datasets):
    discovered = candidate_accessions(manifest, full_text, datasets)
    inspected = {key: value for key, value in datasets.items() if key in discovered}
    return {
        "paper_id": claims.get("paper_id", ""),
        "claims": [map_claim(claim, inspected) for claim in claims.get("claims", [])],
        "inspected_datasets": sorted(inspected),
        "discovered_but_uninspected": sorted(discovered - set(inspected)),
    }


def main():
    parser = argparse.ArgumentParser(description="Map public resources to scientific claims, with GEO backward compatibility.")
    parser.add_argument("--claims", required=True)
    parser.add_argument("--full-text")
    parser.add_argument("--geo-manifest")
    parser.add_argument("--geo-metadata-dir", default=None)
    parser.add_argument(
        "--claim-resource-map",
        help="Preferred cross-repository claim_resource_map.json. When supplied, it is preserved alongside a backward-compatible datasets view.",
    )
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    claims = json.loads(Path(args.claims).read_text(encoding="utf-8"))
    if args.claim_resource_map:
        resource_map = json.loads(Path(args.claim_resource_map).read_text(encoding="utf-8"))
        by_claim = {item.get("claim_id"): item for item in resource_map.get("claims", [])}
        result_claims = []
        for claim in claims.get("claims", []):
            mapped = by_claim.get(claim.get("claim_id"), {})
            recommendations = mapped.get("recommended_resources", {})
            unique = {}
            for purpose, rec in recommendations.items():
                if not rec.get("resource_id"):
                    continue
                key = (rec.get("repository"), rec.get("identifier"), rec.get("file"))
                unique[key] = {
                    "repository": rec.get("repository"),
                    "accession": rec.get("identifier"),
                    "file": rec.get("file"),
                    "processing_level": rec.get("processing_level"),
                    "purpose": purpose,
                    "confidence": rec.get("confidence"),
                }
            external = claim.get("external_validation", {})
            result_claims.append({
                "claim_id": claim.get("claim_id", ""), "claim": claim.get("claim", ""),
                "theoretical_testability": external.get("status", "unclear"),
                "datasets": list(unique.values()),
                "testable_components": external.get("testable_components", []),
                "currently_untestable_components": external.get("untestable_components", []),
                "data_availability_status": "available" if unique else "missing",
                "validation_readiness": "ready" if unique else "missing_data",
                "recommended_resources": recommendations,
                "mapping_notes": ["Resolved through cross-repository claim_resource_map.json."],
            })
        result = {"paper_id": claims.get("paper_id", ""), "claims": result_claims,
                  "resource_resolution_source": str(Path(args.claim_resource_map).resolve())}
    else:
        if not args.full_text or not args.geo_manifest:
            parser.error("--full-text and --geo-manifest are required unless --claim-resource-map is supplied")
        full_text = Path(args.full_text).read_text(encoding="utf-8")
        manifest = json.loads(Path(args.geo_manifest).read_text(encoding="utf-8"))
        datasets = load_geo_metadata(args.geo_metadata_dir)
        result = build_claim_dataset_map(claims, full_text, manifest, datasets)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Mapped {len(result['claims'])} claims to public datasets: {output}")


if __name__ == "__main__":
    main()
