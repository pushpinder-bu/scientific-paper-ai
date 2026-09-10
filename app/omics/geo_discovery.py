"""Discover GEO accessions without contacting or downloading from GEO."""

import argparse
import json
import re
from pathlib import Path


ACCESSION_RE = re.compile(r"\b(?:GSE|GSM|GPL)\d+\b")


def _accessions(value):
    return {match.upper() for match in ACCESSION_RE.findall(value or "")}


def discover_geo_accessions(claims, full_text):
    records = {}

    def record(accession, source, claim=None):
        item = records.setdefault(
            accession,
            {
                "repository": "GEO",
                "accession": accession,
                "sources": [],
                "associated_claim_ids": [],
                "omics_modalities": [],
                "validation_statuses": [],
            },
        )
        if source not in item["sources"]:
            item["sources"].append(source)
        if claim:
            mappings = (
                ("claim_id", "associated_claim_ids"),
                ("omics_modality", "omics_modalities"),
            )
            for claim_key, output_key in mappings:
                value = claim.get(claim_key)
                if value and value not in item[output_key]:
                    item[output_key].append(value)
            status = claim.get("external_validation", {}).get("status")
            if status and status not in item["validation_statuses"]:
                item["validation_statuses"].append(status)

    for claim in claims.get("claims", []):
        public_data = claim.get("public_data", {})
        candidate_text = " ".join(
            str(value) for value in public_data.values() if value is not None
        )
        for accession in _accessions(candidate_text):
            record(accession, "scientific_claims.json", claim)

    for accession in _accessions(full_text):
        record(accession, "paper full text")

    prefix_order = {"GSE": 0, "GSM": 1, "GPL": 2}
    output = sorted(
        records.values(),
        key=lambda item: (prefix_order[item["accession"][:3]], item["accession"]),
    )
    return {"accessions": output}


def main():
    parser = argparse.ArgumentParser(description="Discover GEO accessions locally.")
    parser.add_argument("--claims", required=True)
    parser.add_argument("--full-text", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    claims = json.loads(Path(args.claims).read_text(encoding="utf-8"))
    full_text = Path(args.full_text).read_text(encoding="utf-8")
    manifest = discover_geo_accessions(claims, full_text)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(manifest['accessions'])} GEO accession(s) to: {output}")


if __name__ == "__main__":
    main()
