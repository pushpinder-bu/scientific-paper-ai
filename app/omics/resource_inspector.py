"""Inspect public repository metadata without materializing scientific assets."""

import argparse
import json
import re
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlparse

from app.omics.geo_inspector import inspect_geo


CAPABILITIES = (
    "raw_counts", "filtered_counts", "normalized_expression", "cell_barcodes",
    "gene_features", "cell_metadata", "sample_metadata", "biological_replicates",
    "treatment_labels", "cell_type_annotations", "cluster_annotations",
    "umap_coordinates", "pseudotime", "cell_cycle_scores", "author_final_cells",
    "adt", "atac", "spatial_coordinates", "peak_matrix", "cut_and_run",
    "source_data", "analysis_code",
)


def fetch_json(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "scientific-paper-ai/0.2", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)


def extension(name):
    lower = name.lower()
    for ext in (".tar.gz", ".csv.gz", ".tsv.gz", ".mtx.gz", ".fastq.gz", ".rds.gz", ".h5ad", ".ipynb", ".rmd", ".yaml", ".yml"):
        if lower.endswith(ext): return ext
    return Path(lower).suffix or "unknown"


def processing_level(name):
    n = name.lower()
    if n.endswith((".fastq", ".fastq.gz", ".fq.gz", ".bam", ".cram")): return "L0_raw_sequencing"
    if "filtered" in n and any(x in n for x in ("matrix", "count", "feature_bc")): return "L2_filtered_counts"
    if n.endswith((".mtx", ".mtx.gz")) or any(x in n for x in ("raw_count", "raw_matrix", "unfiltered")) or ("matrix.mtx" in n and "filtered" not in n): return "L1_raw_counts"
    if any(x in n for x in ("normalized", "scaled", "expression.csv", "expression.tsv")): return "L3_normalized_processed"
    if n.endswith((".rds", ".rds.gz", ".h5ad", ".loom", ".sce", ".h5seurat")): return "L4_analysis_ready_object"
    if n.endswith((".r", ".py", ".ipynb", ".rmd", ".sh", ".nf", ".wdl")) or Path(n).name in {"renv.lock", "requirements.txt", "environment.yml", "dockerfile"}: return "L6_code"
    if any(x in n for x in ("metadata", "annotation", "pseudotime", "umap", "source_data", "peak", "deg")): return "L5_derived_result"
    return "unknown"


def modality(name, context=""):
    text = f"{name} {context}".lower()
    if any(x in text for x in ("cut&run", "cutandrun", "cut_run", "narrowpeak")): return "cut_and_run"
    if "atac" in text: return "atac"
    if any(x in text for x in ("single-cell", "single cell", "scrna", "seurat", "h5ad", "10x", "matrix.mtx")): return "scrna"
    if name.lower().endswith((".rds", ".rds.gz")) and any(x in text for x in ("mcc", "ribo", "e2f7", "timecourse")): return "scrna"
    if any(x in text for x in ("rna-seq", "rnaseq", "expression", "count")): return "rna"
    if any(x in text for x in ("image", ".tif", ".tiff")): return "image"
    return "unknown"


def capabilities_for(name, level, context=""):
    n = f"{name} {context}".lower()
    cap = {key: "unknown" for key in CAPABILITIES}
    if level in {"L1_raw_counts", "L2_filtered_counts"}: cap["raw_counts" if level == "L1_raw_counts" else "filtered_counts"] = True
    if level == "L3_normalized_processed": cap["normalized_expression"] = True
    if level == "L4_analysis_ready_object": cap["author_final_cells"] = True
    if level == "L6_code": cap["analysis_code"] = True
    rules = {"cell_barcodes": ("barcode",), "gene_features": ("feature", "gene"),
             "cell_metadata": ("cell_metadata", "metadata"), "sample_metadata": ("sample", "metadata"),
             "biological_replicates": ("replicate",), "treatment_labels": ("treatment", "dmso", "ribo"),
             "cell_type_annotations": ("celltype", "cell_type", "labeltransfer"), "cluster_annotations": ("cluster",),
             "umap_coordinates": ("umap",), "pseudotime": ("pseudotime",), "cell_cycle_scores": ("cell_cycle", "s_score", "g2m"),
             "adt": ("adt", "antibody"), "atac": ("atac",), "spatial_coordinates": ("spatial",),
             "peak_matrix": ("peak",), "cut_and_run": ("cut&run", "cutandrun", "cut_run", "narrowpeak"),
             "source_data": ("source_data", "source data")}
    for key, needles in rules.items():
        if any(x in n for x in needles): cap[key] = True
    return cap


def asset(repository, identifier, name, url="", size=None, checksum=None, context="", downloadable=True, authentication=False):
    context = context or ""
    level = processing_level(name)
    if level == "unknown" and repository in {"GitHub", "Zenodo"} and any(x in context.lower() for x in ("code", "script", "workflow")):
        level = "L6_code"
    return {"repository": repository, "resource_identifier": identifier, "filename": name,
            "url": url, "size_bytes": size, "checksum": checksum, "file_extension": extension(name),
            "likely_modality": modality(name, context), "likely_biological_content": context[:500],
            "processing_level": level, "downloadable": bool(downloadable),
            "requires_authentication": bool(authentication), "associated_sample_or_experiment": "unknown",
            "capabilities": capabilities_for(name, level, context)}


def inspect_one(resource):
    repo, ident = resource["repository"], resource["identifier"]
    result = {"resource_id": resource["resource_id"], "repository": repo, "identifier": ident,
              "url": resource.get("url", ""), "parent_resource": resource.get("parent_resource"),
              "resource_type": resource.get("resource_type", "other"),
              "child_resources": [], "inspection_status": "inspected", "metadata": {}, "assets": [], "inspection_error": None}
    try:
        if repo == "GEO" and re.fullmatch(r"GSE\d+", ident, re.I):
            meta = inspect_geo(ident)
            result["metadata"] = {k: meta.get(k) for k in ("title", "summary", "organism", "likely_modality", "is_superseries", "sra_accessions")}
            result["assets"] = [asset("GEO", ident, f["filename"], f.get("url", ""), f.get("size_bytes"), context=f"{meta.get('title','')} {meta.get('summary','')}") for f in meta.get("supplementary_files", [])]
            result["child_resources"] = [{"repository": "GEO", **child} for child in meta.get("subseries", [])]
            result["child_resources"] += [{"repository": "SRA", "identifier": s} for s in meta.get("sra_accessions", [])]
            for child in meta.get("subseries", []):
                child_id = child.get("accession", "")
                if child_id:
                    child_meta = inspect_geo(child_id, inspect_subseries=False)
                    result["assets"].extend(asset("GEO", child_id, f["filename"], f.get("url", ""), f.get("size_bytes"), context=f"{child_meta.get('title','')} {child_meta.get('summary','')}") for f in child_meta.get("supplementary_files", []))
        elif repo == "Zenodo" and ident.isdigit():
            meta = fetch_json(f"https://zenodo.org/api/records/{ident}")
            md = meta.get("metadata", {}); result["metadata"] = {"title": md.get("title"), "description": md.get("description"), "doi": md.get("doi"), "version": md.get("version")}
            for f in meta.get("files", []):
                links = f.get("links", {}); checksum = f.get("checksum")
                result["assets"].append(asset(repo, ident, f.get("key", ""), links.get("self", links.get("download", "")), f.get("size"), checksum, f"{resource.get('resource_type','')} {md.get('title','')} {md.get('description','')}"))
        elif repo == "GitHub" and "/" in ident:
            meta = fetch_json(f"https://api.github.com/repos/{ident}")
            branch = meta.get("default_branch")
            tree = fetch_json(f"https://api.github.com/repos/{ident}/git/trees/{branch}?recursive=1") if branch else {"tree": []}
            result["metadata"] = {"title": meta.get("full_name"), "description": meta.get("description"), "default_branch": meta.get("default_branch"), "html_url": meta.get("html_url"), "archived": meta.get("archived")}
            for f in tree.get("tree", []):
                if f.get("type") == "blob": result["assets"].append(asset(repo, ident, f.get("path", ""), f.get("url", ""), f.get("size"), f.get("sha"), meta.get("description", "")))
        elif repo == "CELLxGENE" and re.fullmatch(r"[0-9a-f-]+", ident):
            meta = fetch_json(f"https://api.cellxgene.cziscience.com/curation/v1/collections/{ident}")
            result["metadata"] = {k: meta.get(k) for k in ("name", "description", "doi", "contact_name")}
            for dataset in meta.get("datasets", []):
                did = dataset.get("dataset_id", "")
                result["child_resources"].append({"repository": repo, "identifier": did, "title": dataset.get("title")})
                for a in dataset.get("assets", []):
                    kind = str(a.get("filetype", "data")).lower()
                    filename = f"{did}.{kind}" if did else kind
                    result["assets"].append(asset(repo, did or ident, filename, a.get("url", ""), a.get("filesize"), context=dataset.get("title", "")))
        else:
            result["inspection_status"] = "metadata_preserved_automated_inspection_unsupported"
            result["metadata"] = {"reason": f"No version-1 automated inspector implemented for {repo}."}
    except Exception as error:
        result["inspection_status"] = "inspection_failed"
        result["inspection_error"] = f"{type(error).__name__}: {error}"
    return result


def build_inventory(public_resources):
    inspected = [inspect_one(resource) for resource in public_resources.get("resources", [])]
    return {"schema_version": "1.0", "paper_id": public_resources.get("paper_id", ""), "resources": inspected}


def main():
    parser = argparse.ArgumentParser(description="Inspect discovered public-resource metadata.")
    parser.add_argument("--resources", required=True); parser.add_argument("--output", required=True)
    args = parser.parse_args(); discovered = json.loads(Path(args.resources).read_text())
    result = build_inventory(discovered)
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    ok = sum(x["inspection_status"] == "inspected" for x in result["resources"])
    print(f"Inspected {ok}/{len(result['resources'])} resource(s): {output}")


if __name__ == "__main__": main()
