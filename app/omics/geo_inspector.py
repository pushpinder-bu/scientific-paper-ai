"""Inspect what NCBI GEO actually exposes for a series accession."""

import argparse
import gzip
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


GSE_RE = re.compile(r"^GSE\d+$", re.IGNORECASE)
SRA_RE = re.compile(r"\b(?:SRP|SRR|SRS|SRX)\d+\b", re.IGNORECASE)
GSE_ANY_RE = re.compile(r"\bGSE\d+\b", re.IGNORECASE)


def series_bucket(accession):
    number = accession[3:]
    return f"GSE{number[:-3]}nnn" if len(number) > 3 else "GSEnnn"


def soft_url(accession):
    return (
        "https://ftp.ncbi.nlm.nih.gov/geo/series/"
        f"{series_bucket(accession)}/{accession}/soft/{accession}_family.soft.gz"
    )


def fetch_bytes(url, timeout=60):
    request = urllib.request.Request(url, headers={"User-Agent": "scientific-paper-ai/0.1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _values(fields, key):
    return fields.get(key, [])


def parse_soft(payload, accession):
    text = gzip.decompress(payload).decode("utf-8", errors="replace")
    series = {}
    samples = []
    current = None
    for line in text.splitlines():
        if line.startswith("^SERIES"):
            current = series
        elif line.startswith("^SAMPLE"):
            current = {}
            samples.append(current)
        elif line.startswith("!") and " = " in line and current is not None:
            key, value = line[1:].split(" = ", 1)
            current.setdefault(key, []).append(value.strip())

    supplementary_urls = _values(series, "Series_supplementary_file")
    files = []
    for url in supplementary_urls:
        filename = Path(urlparse(url).path).name
        size = remote_size(url)
        files.append(
            {
                "filename": filename,
                "url": url.replace("ftp://", "https://"),
                "size_bytes": size,
                "file_type": infer_file_type(filename),
            }
        )

    sample_records = []
    sra = set(SRA_RE.findall(text.upper()))
    for sample in samples:
        sample_records.append(
            {
                "accession": (_values(sample, "Sample_geo_accession") or [""])[0],
                "title": (_values(sample, "Sample_title") or [""])[0],
                "characteristics": _values(sample, "Sample_characteristics_ch1"),
            }
        )
    title = (_values(series, "Series_title") or [""])[0]
    summary = "\n".join(_values(series, "Series_summary"))
    study_type = (_values(series, "Series_type") or [""])[0]
    relations = _values(series, "Series_relation")
    subseries_accessions = sorted(
        {
            accession.upper()
            for relation in relations
            if "superseries of" in relation.lower()
            for accession in GSE_ANY_RE.findall(relation)
        }
    )
    parent_series_accessions = sorted(
        {
            accession.upper()
            for relation in relations
            if "subseries of" in relation.lower()
            for accession in GSE_ANY_RE.findall(relation)
        }
    )
    is_superseries = bool(subseries_accessions) or "superseries" in summary.lower()
    organisms = sorted(
        {x for sample in samples for x in _values(sample, "Sample_organism_ch1")}
    )
    modality = infer_modality(title, summary, study_type, files, sample_records)
    components = detect_available_components(files)
    if sample_records:
        components["sample_or_fraction_information"] = True
    processed = bool(files)
    raw_only = not processed and bool(sra)
    suitability = assess_suitability(modality, components, processed, raw_only, files)
    return {
        "accession": accession,
        "title": title,
        "summary": summary,
        "organism": organisms,
        "geo_study_type": study_type,
        "number_of_samples": len(samples),
        "gsm_sample_ids": [x["accession"] for x in sample_records if x["accession"]],
        "samples": sample_records,
        "supplementary_files": files,
        "sra_accessions": sorted(sra),
        "processed_data_available": processed,
        "raw_only": raw_only,
        "likely_modality": modality,
        "is_superseries": is_superseries,
        "parent_series_accessions": parent_series_accessions,
        "subseries": [{"accession": item} for item in subseries_accessions],
        "available_components": components,
        "suitability": suitability,
        "source_url": soft_url(accession),
    }


def remote_size(url):
    url = url.replace("ftp://", "https://")
    try:
        request = urllib.request.Request(
            url, method="HEAD", headers={"User-Agent": "scientific-paper-ai/0.1"}
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            value = response.headers.get("Content-Length")
            return int(value) if value else None
    except (OSError, ValueError, urllib.error.URLError):
        return None


def infer_file_type(filename):
    lower = filename.lower()
    for extension in (".csv.gz", ".tsv.gz", ".txt.gz", ".mtx.gz", ".rds.gz", ".h5ad", ".csv", ".tsv", ".txt", ".mtx", ".h5", ".rds"):
        if lower.endswith(extension):
            return extension.lstrip(".")
    return Path(lower).suffix.lstrip(".") or "unknown"


def detect_available_components(files):
    names = " ".join(item["filename"].lower() for item in files)
    return {
        "rna_matrix": any(x in names for x in ("matrix", "count", "expression", "rna")),
        "adt_matrix": any(x in names for x in ("adt", "antibody", "protein")),
        "cell_barcodes": "barcode" in names,
        "feature_annotations": any(x in names for x in ("feature", "gene")),
        "cell_metadata": any(x in names for x in ("cell_metadata", "metadata", "annotation")),
        "sample_or_fraction_information": any(x in names for x in ("sample", "fraction", "metadata")),
        "cluster_annotations": any(x in names for x in ("cluster", "annotation")),
    }


def infer_modality(title, summary, study_type, files, samples=None):
    sample_text = " ".join(
        [item.get("title", "") for item in (samples or [])]
        + [value for item in (samples or []) for value in item.get("characteristics", [])]
    )
    text = " ".join([title, summary, study_type, sample_text] + [x["filename"] for x in files]).lower()
    has_rna_samples = any("rna" in item.get("title", "").lower() for item in (samples or []))
    has_adt_samples = any("adt" in item.get("title", "").lower() for item in (samples or []))
    if any(term in text for term in ("cut&run", "cut and run", "cut-and-run", "narrowpeak")):
        return "cut_and_run"
    if "cite-seq" in text or "cite seq" in text or (has_rna_samples and has_adt_samples):
        return "cite_seq"
    if "multiomic" in text or ("antibody" in text and "single cell" in text):
        return "multiomics"
    if "single nucleus" in text or "snrna" in text:
        return "snrna"
    if "single cell" in text or "single-cell" in text or "10x" in text:
        return "scrna"
    if "rna-seq" in text or "rna sequencing" in text:
        return "bulk_rna"
    return "unclear" if not text.strip() else "other"


def assess_suitability(modality, components, processed, raw_only, files=None):
    missing = []
    if modality in {"scrna", "snrna", "cite_seq", "multiomics"}:
        for key in ("rna_matrix", "cell_barcodes", "feature_annotations", "cell_metadata"):
            if not components[key]:
                missing.append(key)
        if modality in {"cite_seq", "multiomics"} and not components["adt_matrix"]:
            missing.append("adt_matrix")
    available = [key for key, value in components.items() if value]
    if raw_only:
        status, reason = "unsuitable", "Only raw sequencing accessions were identified."
    elif not processed:
        status, reason = "unclear", "No processed supplementary files were identified."
    elif any(item["file_type"] in {"rds", "rds.gz"} for item in (files or [])):
        status, reason = "unclear", "Processed data are supplied in an opaque R object whose internal components have not been inspected."
    elif not missing:
        status, reason = "likely_suitable", "Expected processed components are advertised by GEO filenames."
    else:
        status, reason = "partially_suitable", "Processed files exist, but expected components were not identified."
    return {"status": status, "reason": reason, "available_components": available, "missing_components": missing}


def inspect_geo(accession, inspect_subseries=True):
    accession = accession.upper()
    if not GSE_RE.fullmatch(accession):
        raise ValueError("--accession must be a GSE series accession")
    metadata = parse_soft(fetch_bytes(soft_url(accession)), accession)
    if inspect_subseries and metadata["is_superseries"]:
        inspected = []
        for child in metadata["subseries"]:
            child_accession = child["accession"]
            try:
                child_metadata = inspect_geo(child_accession, inspect_subseries=False)
                inspected.append(
                    {
                        "accession": child_accession,
                        "title": child_metadata["title"],
                        "likely_modality": child_metadata["likely_modality"],
                        "processed_data_available": child_metadata[
                            "processed_data_available"
                        ],
                        "suitability": child_metadata["suitability"],
                    }
                )
            except Exception as error:
                inspected.append(
                    {
                        "accession": child_accession,
                        "likely_modality": "unclear",
                        "inspection_error": str(error),
                    }
                )
        metadata["subseries"] = inspected
    return metadata


def main():
    parser = argparse.ArgumentParser(description="Inspect public GEO series metadata.")
    parser.add_argument("--accession", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        metadata = inspect_geo(args.accession)
    except Exception as error:
        raise SystemExit(f"GEO inspection failed: {error}") from error
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Saved GEO metadata to: {output}")


if __name__ == "__main__":
    main()
