# `generate_paper_reports.py` command guide

`scripts/generate_paper_reports.py` is the canonical resumable BUILD entry
point for a scientific publication PDF:

```text
PDF → paper parsing → figure/visual extraction → scientific evidence
→ scientific claims → public-resource discovery
→ optional independent-analysis eligibility/existing results
→ claim-level external literature context → Quick Review → Deep Review
```

BUILD creates structured backend artifacts rather than only summarizing the
paper. A normal rerun reuses valid stage outputs whose recorded inputs have not
changed. Refresh and force options provide narrower or broader recomputation.
An `OPENAI_API_KEY` is required only when uncached AI evidence must be created.

## Recommended routine BUILD

```bash
python scripts/generate_paper_reports.py paper.pdf \
  --paper-id Smith2026 \
  --analysis-policy selective \
  --literature-context targeted \
  --visual-policy curated
```

This is a sensible routine configuration: `selective` makes supported
high-value independent checks eligible where resources and existing results
permit them, `targeted` retrieves focused context for important claims, and
`curated` keeps visuals useful without flooding the reports. The actual
analysis-policy default is `off`, so request `selective` explicitly when
wanted.

Important limitation: `selective` and `full` govern eligibility and reuse of
supported independent analyses. This entry point does not currently launch new
modality-specific independent-analysis runners.

## Synopsis

```text
python scripts/generate_paper_reports.py PDF
    [--paper-id ID] [--output-root DIR]
    [--analysis-policy {off,selective,full}]
    [--literature-context {off,targeted,full,deep}]
    [--visual-policy {none,curated,full}]
    [--paper-type {auto,basic_science,clinical_trial,bioinformatics,methods,review,observational,other}]
    [--refresh-resources] [--refresh-literature]
    [--force] [--force-report] [--dry-run] [--skip-public-resources]
    [--figure-model MODEL] [--evidence-model MODEL]
    [--reasoning {none,low,medium,high,xhigh}]
    [--dpi N] [--verbose] [--full-visuals]
```

## Input and output

| Argument | Default | Meaning |
|---|---|---|
| `PDF` | Required | Path to the scientific publication PDF. |
| `--paper-id ID` | Derived from PDF stem | Stable identifier for `outputs/<paper-id>/`. If omitted, BUILD takes the filename stem, replaces runs of characters other than letters, numbers, `_`, and `-` with `_`, then strips leading/trailing `_` or `-`. Use a short safe value such as `Choksi2024`, `KMT2D_CarlyG`, or `Smith2026`. |
| `--output-root DIR` | `outputs` | Root beneath which the paper folder is created. Relative paths resolve from the current working directory. |

`--output-dir` remains a hidden compatibility alias for `--output-root`.

## Analysis policies

### `--analysis-policy {off,selective,full}`

Default: `off`.

- `off`: skip independent re-analysis while still running normal parsing,
  evidence extraction, separately configured literature context, and reports.
- `selective`: recommended when independent validation is wanted; mark only
  supported, useful checks for important claims as eligible and reuse existing
  results where available.
- `full`: mark every applicable supported analysis as eligible; potentially
  more data- and compute-intensive and intended for deeper validation.

The canonical runner does not currently launch new modality-specific analysis
runners, and no policy makes unsuitable data analyzable.

### `--literature-context {off,targeted,full,deep}`

Default: `targeted`.

- `off`: do not retrieve external claim-level literature.
- `targeted`: recommended/default; precision-focused retrieval for major or
  high-value claims.
- `full`: broader retrieval for all eligible claims; potentially slower and
  more verbose.
- `deep`: compatibility alias for `full`; prefer `full` in new commands.

This stage produces `claim_context.json` and
`literature_context/retrieval_manifest.json`.

### `--visual-policy {none,curated,full}`

Default: `curated`.

- `none`: exclude extracted paper figures from reports.
- `curated`: recommended/default; select high-value evidence regions and avoid
  duplicate visual evidence.
- `full`: permit the broader available visual set for debugging or detailed
  inspection; reports may be longer.

Visual budgets are maxima. Failed, unreadable, duplicate, or low-priority
crops may still be omitted.

### `--paper-type {auto,basic_science,clinical_trial,bioinformatics,methods,review,observational,other}`

Default: `auto`.

- `auto`: recommended; infer the paper type.
- `basic_science`: mechanistic/experimental laboratory study.
- `clinical_trial`: interventional clinical study.
- `bioinformatics`: computational/data-analysis-centered study.
- `methods`: method, tool, or platform paper.
- `review`: review or synthesis paper.
- `observational`: non-interventional human/cohort study.
- `other`: fallback when no category fits.

Paper type is passed into structured evidence generation and may influence
review/validation logic. Override `auto` only when clearly inappropriate.

## Refresh and cache control

| Option | Default | Meaning |
|---|---|---|
| `--refresh-resources` | Disabled | Rerun public-resource discovery, inspection, claim-resource mapping, and download planning. Unrelated upstream stages remain reusable. |
| `--refresh-literature` | Disabled | Rerun claim-level literature retrieval, refresh `claim_context.json` and `retrieval_manifest.json`, and regenerate dependent Quick/Deep reports without forcing unrelated stages. |
| `--force` | Disabled | Rerun every BUILD stage command, including parsing, figures, evidence, claims, resource stages, literature, QC, and reports. It does not clear lower-level provider/download caches. |
| `--force-report` | Disabled | Regenerate Quick Review, Deep Review, and report QC from current structured artifacts without forcing upstream stages. |
| `--dry-run` | Disabled | Resolve the paper ID and inputs and print RUN/SKIP decisions without running commands or writing artifacts. The PDF must exist. |
| `--skip-public-resources` | Disabled | Skip public data/code discovery and write empty resource/inventory artifacts. Resource-dependent mapping or validation therefore has no discovered resources; other stages continue. |

Use the narrowest refresh option that fits. `--force` makes
`--force-report` unnecessary. Do not combine `--skip-public-resources` with
`--refresh-resources`.

## Models and reasoning (advanced)

| Option | Default | Meaning |
|---|---|---|
| `--figure-model MODEL` | `gpt-5.6-terra` | Model for figure/visual interpretation. Most users should leave it unchanged. |
| `--evidence-model MODEL` | `gpt-5` | Model for structured evidence and claim synthesis. Most users should leave it unchanged. |
| `--reasoning LEVEL` | `medium` | `none` is minimal/fastest; `low` is light; `medium` is balanced; `high` is deeper/slower/more expensive; `xhigh` is maximum effort/cost. Higher is not automatically better. |

The configured account must have access to any model override.

## Rendering, diagnostics, and compatibility

| Option | Default | Meaning |
|---|---|---|
| `--dpi N` | `150` | PDF page/figure extraction DPI. Higher values can improve detail but increase runtime, memory, and storage. Most users should keep the default. |
| `--verbose` | Disabled | Reserved compatibility diagnostics flag. Subprocess progress currently streams in both modes, so it does not otherwise change execution. |
| `--full-visuals` | Disabled | Compatibility alias for `--visual-policy full`; prefer the explicit policy in new commands. |

## Resume behavior and outputs

Stage status and input hashes are recorded in
`outputs/<paper-id>/pipeline_manifest.json`. A stage is skipped when its
required outputs are valid and its recorded inputs are unchanged.

Major outputs include:

```text
summary/extracted_text.txt
summary/paper_summary.md
layout_debug/figure_registry.json
figure_analysis/
paper_evidence.json
experimental_context.json
experiments.json
scientific_claims.json
public_data/public_resources.json
public_data/resource_inventory.json
public_data/claim_resource_map.json
public_data/resource_download_plan.json
paper_finding_evidence_map.json
claim_context.json
literature_context/retrieval_manifest.json
query_readiness.json
reports/quick_review.pdf
reports/deep_review.pdf
reports/report_qc.json
pipeline_manifest.json
```

## Common workflows

Recommended routine BUILD:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --analysis-policy selective --literature-context targeted \
  --visual-policy curated
```

No independent-analysis policy:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --analysis-policy off
```

Disable literature context:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --literature-context off
```

Broader literature search:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --literature-context full
```

Refresh literature only:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --refresh-literature
```

Refresh public resources only:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --refresh-resources
```

Regenerate reports only:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --force-report
```

Dry run:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 --dry-run
```

Complete rebuild:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 --force
```

Custom output root:

```bash
python scripts/generate_paper_reports.py paper.pdf --paper-id Smith2026 \
  --output-root review_outputs
```

The installed command is the source of truth:

```bash
python scripts/generate_paper_reports.py --help
```
