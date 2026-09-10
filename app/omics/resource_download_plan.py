"""Create a deduplicated, size-aware plan for selected public assets."""

import argparse
import json
from pathlib import Path


def build_download_plan(claim_map, max_download_gb=2.0, existing_filenames=None):
    cap = max_download_gb * 1024**3; selected = {}
    existing_filenames = set(existing_filenames or [])
    def add_recommendation(rec, purpose, claim_id):
        if not rec.get("resource_id"): return
        checksum = rec.get("checksum")
        key = ("checksum", checksum) if checksum else ("asset", rec.get("repository"), rec.get("identifier"), rec.get("file"), rec.get("size_bytes"))
        item = selected.setdefault(key, {"resource_id": rec.get("resource_id"), "repository": rec.get("repository"),
            "identifier": rec.get("identifier"), "file": rec.get("file"), "url": rec.get("url"),
            "size_bytes": rec.get("size_bytes"), "checksum": checksum, "purposes": [], "claim_ids": [], "processing_level": rec.get("processing_level")})
        if purpose not in item["purposes"]: item["purposes"].append(purpose)
        if claim_id not in item["claim_ids"]: item["claim_ids"].append(claim_id)
    for claim in claim_map.get("claims", []):
        for purpose, rec in claim.get("recommended_resources", {}).items():
            add_recommendation(rec, purpose, claim["claim_id"])
            for companion in rec.get("required_companion_assets", []):
                add_recommendation(companion, purpose, claim["claim_id"])
        for rec in claim.get("multimodal_validation", {}).get("resources", []):
            add_recommendation(rec, "multimodal_validation", claim["claim_id"])
    plan = []
    for item in selected.values():
        size = item["size_bytes"]
        if item["file"] in existing_filenames: download, reason = False, "Asset is already materialized locally; do not download a redundant copy."
        elif item["processing_level"] == "L0_raw_sequencing": download, reason = False, "Raw sequencing is a manual advanced fallback and is never selected automatically."
        elif not item.get("url"): download, reason = False, "No direct downloadable URL was exposed during inspection."
        elif size is not None and size > cap: download, reason = False, f"Asset exceeds the configured {max_download_gb:g} GB limit."
        else: download, reason = True, "Recommended, non-redundant asset within the configured size safeguard."
        item.update({"size_gb": round(size / 1024**3, 6) if size is not None else None, "download": download, "reason": reason})
        plan.append(item)
    plan.sort(key=lambda x: (not x["download"], min({"author_reproduction": 1, "independent_expression_check": 2, "independent_full_reanalysis": 3, "code_reproduction": 4}.get(p, 9) for p in x["purposes"]), x["repository"], x["file"]))
    for i, item in enumerate(plan, 1): item["priority"] = i
    return {"schema_version": "1.0", "max_download_gb": max_download_gb, "files": plan,
            "notes": ["This file is a plan only; no assets were downloaded.", "FASTQ/BAM/CRAM are not automatically selected."]}


def main():
    p = argparse.ArgumentParser(description="Plan selective public-resource downloads.")
    p.add_argument("--claim-resource-map", required=True); p.add_argument("--output", required=True); p.add_argument("--max-download-gb", type=float, default=2.0)
    p.add_argument("--existing-data-dir", action="append", default=[], help="Directory whose existing filenames should not be downloaded again.")
    a = p.parse_args()
    if a.max_download_gb <= 0: p.error("--max-download-gb must be positive")
    existing = {path.name for root in a.existing_data_dir for path in Path(root).rglob("*") if path.is_file()}
    result = build_download_plan(json.loads(Path(a.claim_resource_map).read_text()), a.max_download_gb, existing)
    out = Path(a.output); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Planned {len(result['files'])} unique asset(s); no downloads performed: {out}")


if __name__ == "__main__": main()
