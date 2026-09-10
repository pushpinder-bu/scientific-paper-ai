"""Deterministically discover paper-linked public data and code resources."""

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse


URL_RE = re.compile(r"https?://[^\s<>\]\[\)\(]+", re.I)
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.I)
GEO_RE = re.compile(r"\b(?:GSE|GSM|GPL)\d+\b")
SRA_RE = re.compile(r"\b(?:SRP|SRR|SRS|SRX)\d+\b")
CXG_RE = re.compile(r"cellxgene[^\s]*?/collections/([0-9a-f-]{20,})", re.I)
ALLOWED_TYPES = {
    "omics_data", "processed_object", "raw_data", "metadata", "source_data",
    "analysis_code", "protocol", "image_data", "other",
}
def resource_class(resource_type, url="", excerpt="", source=""):
    if resource_type in {"omics_data", "processed_object", "raw_data", "metadata", "source_data", "image_data"}:
        return "data_repository"
    if resource_type == "analysis_code": return "code_repository"
    if resource_type == "protocol": return "protocol_resource"
    context=(excerpt+" "+url).lower()
    reagent_terms=("purchased", "obtained from", "manufacturer", "catalog", "antibody", "reagent", "supplier")
    parsed=urlparse(url)
    methods_homepage=(source=="paper_methods" and parsed.netloc.lower().startswith("www.") and parsed.path in {"","/"})
    return "reagent/vendor_resource" if methods_homepage or any(x in context for x in reagent_terms) else "other_external_resource"


def _all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from _all_strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from _all_strings(child)


def _section_at(text, position):
    before = text[:position].lower()
    anchors = [(before.rfind(name.lower()), label) for name, label in (
        ("Data availability", "paper_data_availability"),
        ("Code availability", "paper_code_availability"),
        ("Methods", "paper_methods"),
        ("Supplementary information", "paper_supplementary_information"),
    )]
    pos, label = max(anchors)
    return label if pos >= 0 and position - pos < 10000 else "paper_full_text"


def _excerpt(text, start, end, radius=220):
    return re.sub(r"\s+", " ", text[max(0, start-radius):min(len(text), end+radius)]).strip()


def classify_url(url):
    lower = url.lower().rstrip(".,;")
    host = urlparse(lower).netloc
    if "github.com" in host:
        parts = [p for p in urlparse(lower).path.split("/") if p]
        identifier = "/".join(parts[:2]).removesuffix(".git") if len(parts) >= 2 else lower
        return "GitHub", identifier, "analysis_code"
    if "zenodo" in host or "10.5281/zenodo." in lower:
        match = re.search(r"(?:zenodo\.|records?/)(\d+)", lower)
        return "Zenodo", match.group(1) if match else lower, "analysis_code"
    if "figshare" in host or "10.6084/m9.figshare." in lower:
        return "Figshare", lower, "source_data"
    if "datadryad" in host or "10.5061/dryad." in lower:
        return "Dryad", lower, "source_data"
    if "osf.io" in host:
        parts = [p for p in urlparse(lower).path.split("/") if p]
        return "OSF", parts[0] if parts else lower, "other"
    if "cellxgene" in host:
        match = re.search(r"/collections/([0-9a-f-]+)", lower)
        return "CELLxGENE", match.group(1) if match else lower, "omics_data"
    if "ncbi.nlm.nih.gov/geo" in lower:
        match = GEO_RE.search(url.upper())
        return "GEO", match.group(0) if match else lower, "omics_data"
    if "ncbi.nlm.nih.gov/sra" in lower:
        match = SRA_RE.search(url.upper())
        return "SRA", match.group(0) if match else lower, "raw_data"
    if "protocols.io" in host:
        return "other", lower, "protocol"
    return "other", lower, "other"


def discover_public_resources(claims, full_text, evidence):
    # Repair PDF line wrapping inside URLs without changing the evidence excerpt source.
    scan_text = re.sub(r"(?<=[/_-])\s+(?=[A-Za-z0-9])", "", full_text)
    scan_text = re.sub(r"(https://ice\.)\s+(?=synthego)", r"\1", scan_text, flags=re.I)
    scan_text = re.sub(r"(protocols\.io\.)\s+(?=[a-z0-9]+)", r"\1", scan_text, flags=re.I)
    found = {}

    def record(repository, identifier, url, resource_type, source, excerpt, claim_ids=None):
        identifier = identifier.rstrip(".,;)")
        url = url.rstrip(".,;)")
        key = (repository.lower(), identifier.lower())
        item = found.setdefault(key, {
            "repository": repository, "identifier": identifier, "url": url,
            "resource_type": resource_type if resource_type in ALLOWED_TYPES else "other",
            "resource_class": resource_class(resource_type, url, excerpt, source),
            "discovered_from": [], "paper_text_evidence": [], "parent_resource": None,
            "child_resources": [], "inspection_status": "not_inspected",
            "associated_claim_ids": [],
        })
        if url and not item["url"]:
            item["url"] = url
        if source not in item["discovered_from"]:
            item["discovered_from"].append(source)
        if excerpt and excerpt not in item["paper_text_evidence"]:
            item["paper_text_evidence"].append(excerpt)
        for claim_id in claim_ids or []:
            if claim_id and claim_id not in item["associated_claim_ids"]:
                item["associated_claim_ids"].append(claim_id)

    # Strongest provenance: explicit paper text, with section attribution.
    for match in URL_RE.finditer(scan_text):
        repository, identifier, kind = classify_url(match.group(0))
        record(repository, identifier, match.group(0), kind,
               _section_at(scan_text, match.start()), _excerpt(scan_text, *match.span()))
    for regex, repository, kind in ((GEO_RE, "GEO", "omics_data"), (SRA_RE, "SRA", "raw_data")):
        for match in regex.finditer(scan_text):
            record(repository, match.group(0), "", kind, _section_at(scan_text, match.start()),
                   _excerpt(scan_text, *match.span()))

    # Claims/evidence may recover explicit identifiers missed during text extraction.
    for source_name, document in (("scientific_claims.json", claims), ("paper_evidence.json", evidence)):
        for text in _all_strings(document):
            claim_ids = GEO_RE.findall(text) and [c.get("claim_id") for c in claims.get("claims", []) if text in " ".join(_all_strings(c))] or []
            for regex, repository, kind in ((GEO_RE, "GEO", "omics_data"), (SRA_RE, "SRA", "raw_data")):
                for match in regex.finditer(text):
                    record(repository, match.group(0), "", kind, source_name, text[:500], claim_ids)
            for match in URL_RE.finditer(text):
                repository, identifier, kind = classify_url(match.group(0))
                record(repository, identifier, match.group(0), kind, source_name, text[:500], claim_ids)

    resources = []
    priority = {"GEO": 0, "SRA": 1, "CELLxGENE": 2, "Zenodo": 3, "Figshare": 4,
                "Dryad": 5, "OSF": 6, "GitHub": 7, "other": 8}
    for index, item in enumerate(sorted(found.values(), key=lambda x: (priority.get(x["repository"], 9), x["identifier"])), 1):
        item["resource_id"] = f"R{index:03d}"
        resources.append({"resource_id": item.pop("resource_id"), **item})
    return {"schema_version": "1.1", "paper_id": claims.get("paper_id", ""), "resources": resources}


def main():
    parser = argparse.ArgumentParser(description="Discover public resources cited by a paper.")
    parser.add_argument("--full-text", required=True)
    parser.add_argument("--claims", required=True)
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = discover_public_resources(
        json.loads(Path(args.claims).read_text()), Path(args.full_text).read_text(errors="replace"),
        json.loads(Path(args.evidence).read_text()),
    )
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"Discovered {len(result['resources'])} public resource(s): {output}")


if __name__ == "__main__":
    main()
