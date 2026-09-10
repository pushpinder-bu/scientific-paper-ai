"""Safely download allowlisted processed GEO supplementary files."""

import argparse
import json
import shutil
import urllib.error
import urllib.request
from pathlib import Path


ALLOWED_SUFFIXES = (
    ".csv", ".csv.gz", ".tsv", ".tsv.gz", ".txt", ".txt.gz",
    ".mtx", ".mtx.gz", ".h5", ".h5ad", ".rds", ".rds.gz",
)
BLOCKED_SUFFIXES = (".fastq", ".fastq.gz", ".fq", ".fq.gz", ".bam", ".cram")
DEFAULT_MAX_DOWNLOAD_GB = 2.0


def candidate_category(filename):
    lower = filename.lower()
    if lower.endswith(BLOCKED_SUFFIXES):
        return "raw_or_alignment"
    if lower.endswith(ALLOWED_SUFFIXES):
        return "processed_or_supplementary"
    return "unsupported"


def download_from_metadata(
    metadata,
    output_dir,
    max_download_gb=DEFAULT_MAX_DOWNLOAD_GB,
    allow_large_processed=False,
):
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    limit = int(max_download_gb * 1024**3)
    remaining = limit
    records = []
    for source in metadata.get("supplementary_files", []):
        filename = source.get("filename", "")
        url = source.get("url", "")
        size = source.get("size_bytes")
        category = candidate_category(filename)
        is_large_processed = (
            category == "processed_or_supplementary"
            and size is not None
            and size > int(DEFAULT_MAX_DOWNLOAD_GB * 1024**3)
        )
        record = {
            "filename": filename,
            "url": url,
            "size_bytes": size,
            "category": category,
            "downloaded": False,
            "reason": "",
            "potentially_required_for_validation": is_large_processed,
        }
        if category == "raw_or_alignment":
            record["reason"] = "Raw sequencing/alignment files are never downloaded automatically."
        elif category == "unsupported":
            record["reason"] = "File extension is not on the processed-data allowlist."
        elif size is None:
            record["reason"] = "File size is unavailable; skipped to enforce the download cap safely."
        elif size > limit:
            record["reason"] = "File exceeds --max-download-gb."
        elif is_large_processed and not allow_large_processed:
            record["reason"] = (
                "Large processed file requires --allow-large-processed as well "
                "as a sufficient --max-download-gb value."
            )
        elif size > remaining:
            record["reason"] = "File would exceed the cumulative download cap."
        else:
            target = destination / Path(filename).name
            partial = target.with_name(target.name + ".part")
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "scientific-paper-ai/0.1"})
                with urllib.request.urlopen(request, timeout=120) as response:
                    with partial.open("wb") as handle:
                        shutil.copyfileobj(response, handle)
                actual_size = partial.stat().st_size
                if actual_size > remaining:
                    partial.unlink(missing_ok=True)
                    record["reason"] = "Received file exceeded the remaining download cap."
                else:
                    partial.replace(target)
                    remaining -= actual_size
                    record["size_bytes"] = actual_size
                    record["downloaded"] = True
                    record["reason"] = "Downloaded processed/supplementary file."
            except (OSError, urllib.error.URLError) as error:
                partial.unlink(missing_ok=True)
                record["reason"] = f"Download failed: {error}"
        records.append(record)
    return {
        "accession": metadata.get("accession", ""),
        "max_download_gb": max_download_gb,
        "allow_large_processed": allow_large_processed,
        "downloaded_bytes": limit - remaining,
        "files": records,
    }


def main():
    parser = argparse.ArgumentParser(description="Download safe processed GEO files.")
    parser.add_argument("--metadata", required=True, help="geo_metadata.json")
    parser.add_argument("--output-dir", required=True, help="Destination data directory")
    parser.add_argument("--manifest", required=True, help="download_manifest.json")
    parser.add_argument(
        "--max-download-gb", type=float, default=DEFAULT_MAX_DOWNLOAD_GB
    )
    parser.add_argument(
        "--allow-large-processed",
        action="store_true",
        help="Explicitly permit processed files larger than the conservative default.",
    )
    args = parser.parse_args()
    if args.max_download_gb <= 0:
        parser.error("--max-download-gb must be positive")
    metadata = json.loads(Path(args.metadata).read_text(encoding="utf-8"))
    manifest = download_from_metadata(
        metadata,
        args.output_dir,
        args.max_download_gb,
        args.allow_large_processed,
    )
    output = Path(args.manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    downloaded = sum(item["downloaded"] for item in manifest["files"])
    print(f"Downloaded {downloaded}/{len(manifest['files'])} candidate files; manifest: {output}")


if __name__ == "__main__":
    main()
