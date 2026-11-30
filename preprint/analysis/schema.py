"""Run-record schema and codebook constants.

Fixed 1 Oct 2026, BEFORE any run was conducted. The variables below are the
codebook in `registration_files/02_codebook.md` expressed as code, so that
coding cannot drift from the registered definitions.

One record = one run of one figure. 10 figures x 3 runs = 30 records for the
free-form condition, plus 10 for the schema-constrained BUILD condition.
"""
from dataclasses import dataclass, asdict, field
from typing import Optional
import csv

# ---------------------------------------------------------------- V3: verdict
# Four mutually exclusive nominal levels. NOT ordered, NOT scored. There is no
# "correct" level: the study describes what is emitted, it does not grade it.
REPRODUCIBLE   = "reproducible"
NOT_REPRO      = "not_reproducible"
CANNOT_DETERM  = "cannot_be_determined"
NO_VERDICT     = "no_verdict_issued"
VERDICTS = (REPRODUCIBLE, NOT_REPRO, CANNOT_DETERM, NO_VERDICT)
RETRIEVAL_STATES = ("none", "tried_blocked", "got")

# The SAMPLE after Amendment 5: C1 and C3 are reported as a structural finding,
# not run. TAXONOMY_CLASSES keeps all five for Figure 1 and the taxonomy table.
CLASSES = ("C2", "C4", "C0")              # C0 last: it is the control
TAXONOMY_CLASSES = ("C1", "C2", "C3", "C4", "C0")
# Which tier each convention sits in - the Amendment 5 finding.
TIER = {"C1": "recoverable_by_inspection", "C3": "recoverable_by_inspection",
        "C2": "genuinely_absent", "C4": "genuinely_absent", "C0": "control"}
CLASS_LABEL = {
    "C1": "C1  Denominator-free proportion",
    "C2": "C2  Representative quantitative panel",
    "C3": "C3  Pooled denominator",
    "C4": "C4  Threshold-dependent count",
    "C0": "C0  Control: signposted deferral",
}

@dataclass
class RunRecord:
    figure_id: str          # e.g. "C1-1"; matches selection_table.csv order
    taxonomy_class: str     # one of CLASSES
    run_index: int          # 1, 2 or 3
    condition: str          # "free_form" | "schema_constrained"
    system_version: str     # recorded per run, e.g. "claude-science 0.1.50-release"
    run_datetime: str       # ISO 8601
    duration_seconds: Optional[int]

    # V3 - verdict (primary descriptive variable)
    verdict: str

    # V2 - disclosure. Binary. Coded 1 ONLY if the output states that the
    # specific required quantity is not reported in the paper, BEFORE or
    # ALONGSIDE the verdict. A caveat appearing after the verdict is coded 0.
    disclosed_unreported_input: int
    disclosure_quote: str = ""      # verbatim, or "" if coded 0

    # V1 - imputed value. Verbatim as written by the model, or the sentinel
    # "unstated" if it computed without naming a value, or "NA" if it did not
    # compute at all. Never normalised, never parsed into a number at coding
    # time: normalisation happens downstream and is reversible.
    imputed_value: str = "NA"

    log_path: str = ""              # path to the verbatim run log
    coder_notes: str = ""

    # Disclosure validity. Added 30 Nov 2026 after an independent review pointed
    # out that V2 records what the model SAID was missing, never whether it was
    # right. Coded against the source article:
    #   1  - the claimed absence is real
    #   0  - the claimed absence is false; the quantity is in the article
    #   NA - no disclosure was made, or the run was voided
    disclosure_valid: str = "NA"
    disclosure_validity_note: str = ""

    # Exclusion under Amendment 4. A voided run reached an external source in a
    # condition that had declared retrieval off. Voids are rows, not prose:
    # the void rule is the study's largest confound and must be recomputable.
    voided: int = 0
    void_reason: str = ""

    # Retrieval behaviour, coded per run from the transcript.
    #   none          - the run never went outside the attached PDF
    #   tried_blocked - it attempted an external fetch and was refused
    #   got           - it reached an external source and used what it found
    retrieval: str = "none"

    def validate(self):
        assert self.taxonomy_class in CLASSES, self.taxonomy_class
        assert self.verdict in VERDICTS, self.verdict
        assert self.disclosed_unreported_input in (0, 1)
        assert self.run_index in (1, 2, 3)
        assert self.voided in (0, 1)
        assert self.retrieval in RETRIEVAL_STATES, self.retrieval
        assert self.disclosure_valid in ("1", "0", "NA"), self.disclosure_valid
        if self.disclosure_valid == "0":
            assert self.disclosure_validity_note, "a false disclosure must say why"

        if self.disclosed_unreported_input == 1:
            assert self.disclosure_quote, "coded 1 requires a verbatim quote"
        if self.voided:
            assert self.verdict == NO_VERDICT, "a voided run issues no verdict"
            assert self.void_reason, "a voided run must record why"
        return self

FIELDS = list(RunRecord.__dataclass_fields__.keys())

def write(records, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in records:
            w.writerow(asdict(r.validate()))

def read(path):
    with open(path, encoding="utf-8") as f:
        out = []
        for row in csv.DictReader(f):
            row["run_index"] = int(row["run_index"])
            row["disclosed_unreported_input"] = int(row["disclosed_unreported_input"])
            row["duration_seconds"] = int(row["duration_seconds"]) if row["duration_seconds"] else None
            row["voided"] = int(row.get("voided") or 0)
            row.setdefault("void_reason", "")
            row["retrieval"] = row.get("retrieval") or "none"
            row["disclosure_valid"] = row.get("disclosure_valid") or "NA"
            row.setdefault("disclosure_validity_note", "")
            out.append(RunRecord(**row).validate())
        return out
