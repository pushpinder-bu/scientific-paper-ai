"""Generate a strict, auditable scientific_claims.json record."""

import argparse
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv

from .llm import LLMClient

from .scientific_claims_prompts import (
    SCIENTIFIC_CLAIMS_SYSTEM_PROMPT,
    build_scientific_claims_prompt,
)
from .scientific_claims_schema import SCIENTIFIC_CLAIMS_GENERATION_SCHEMA
from .experimental_contrast import enrich_claims_with_contrasts


load_dotenv()


def read_text(path):
    input_path = Path(path)
    if not input_path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    return input_path.read_text(encoding="utf-8")


def read_json(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in evidence file: {path}") from error


def _figure_sort_key(path):
    match = re.search(r"Figure[_\s-]*(\d+)", path.name, re.IGNORECASE)
    return (int(match.group(1)) if match else 10**9, path.name)


def load_figure_analyses(directory):
    """Load production image-plus-legend Markdown analyses."""

    figure_dir = Path(directory)
    if not figure_dir.is_dir():
        raise FileNotFoundError(
            f"Figure-analysis directory not found: {directory}"
        )
    paths = sorted(
        figure_dir.glob("*image_plus_legend*.md"), key=_figure_sort_key
    )
    return [
        {"name": path.stem, "path": str(path), "content": read_text(path)}
        for path in paths
    ]


def infer_paper_id(evidence_path, evidence):
    """Resolve an ID from content when available, otherwise the paper folder."""

    candidates = [
        evidence.get("paper_id"),
        evidence.get("evidence", {}).get("paper_id")
        if isinstance(evidence.get("evidence"), dict)
        else None,
    ]
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()

    parent = Path(evidence_path).resolve().parent
    if parent.name and parent.name != "outputs":
        return parent.name
    return Path(evidence_path).stem.removesuffix("_evidence")


def generate_scientific_claims(
    paper_id,
    evidence,
    summary,
    figure_analyses,
    model="gpt-5",
    reasoning_effort="medium",
):
    prompt = build_scientific_claims_prompt(
        paper_id=paper_id,
        evidence=json.dumps(evidence, ensure_ascii=False, indent=2),
        summary=summary,
        figure_analyses=figure_analyses,
    )
    claims, _usage, _response_id = LLMClient().generate_structured(
        system_prompt=SCIENTIFIC_CLAIMS_SYSTEM_PROMPT,
        user_prompt=prompt,
        schema=SCIENTIFIC_CLAIMS_GENERATION_SCHEMA,
        schema_name="scientific_claims",
        schema_description="Grounded scientific claims and their evidence.",
        model=model,
        reasoning_effort=reasoning_effort,
        task="scientific_claims",
    )
    if claims.get("paper_id") != paper_id:
        raise RuntimeError("The API returned an unexpected paper_id.")
    return claims


def save_json(data, output_path):
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def print_diagnostics(paper_id, evidence_path, summary, figures, output, model):
    figure_chars = sum(len(item["content"]) for item in figures)
    print("\n" + "=" * 70)
    print("SCIENTIFIC CLAIM INPUT")
    print("=" * 70)
    print(f"\nPaper ID: {paper_id}")
    print(f"Evidence: {evidence_path}")
    print(f"Summary characters: {len(summary):,}")
    print(f"Figure analyses: {len(figures)}")
    print(f"Figure-analysis characters: {figure_chars:,}")
    print(f"Model: {model}")
    print(f"Output: {output}")
    if figures:
        print("\nFigures loaded:")
        for item in figures:
            print(f"  - {item['name']}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract strict, evidence-grounded scientific claims."
    )
    parser.add_argument("--evidence", required=True, help="paper_evidence.json path")
    parser.add_argument("--summary", required=True, help="paper_summary.md path")
    parser.add_argument(
        "--figure-analysis-dir", required=True, help="Figure-analysis directory"
    )
    parser.add_argument("--output", required=True, help="scientific_claims.json path")
    parser.add_argument("--experiments", help="experiments.json path used for deterministic contrast decomposition")
    parser.add_argument("--experimental-context", help="experimental_context.json path used for contrast provenance")
    parser.add_argument(
        "--model", default=os.getenv("SCIENTIFIC_CLAIMS_MODEL", "gpt-5")
    )
    parser.add_argument(
        "--reasoning",
        default="medium",
        choices=["none", "low", "medium", "high", "xhigh"],
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Inspect inputs without calling the API"
    )
    args = parser.parse_args()

    evidence = read_json(args.evidence)
    summary = read_text(args.summary)
    figures = load_figure_analyses(args.figure_analysis_dir)
    paper_id = infer_paper_id(args.evidence, evidence)
    print_diagnostics(
        paper_id, args.evidence, summary, figures, args.output, args.model
    )

    if args.dry_run:
        print("\nDRY RUN — API NOT CALLED; OUTPUT NOT WRITTEN.")
        return

    print("\nGenerating scientific claims...")
    claims = generate_scientific_claims(
        paper_id=paper_id,
        evidence=evidence,
        summary=summary,
        figure_analyses=figures,
        model=args.model,
        reasoning_effort=args.reasoning,
    )
    if args.experiments:
        experiments = read_json(args.experiments).get("experiments", [])
        context = read_json(args.experimental_context) if args.experimental_context else {}
        claims = enrich_claims_with_contrasts(claims, experiments, evidence, context)
    save_json(claims, args.output)
    print(f"\nSaved {len(claims['claims'])} claims to: {args.output}")


if __name__ == "__main__":
    main()
