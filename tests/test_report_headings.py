"""Regression tests for finding-heading shortening in generated reports.

Headings in v4 reports were being cut mid-phrase, so each finding read
"Finding 1. ... can yield opposing" with the full sentence repeating directly
underneath. Three separate causes:

  1. A bare comma was treated as a clause boundary. It is not: it also
     separates coordinate adjectives ("opposing, defensible verdicts").
  2. A leading adverbial phrase ("In a screened example panel, ...") could be
     the only thing that survived, stripping the heading of its subject.
  3. Hard word-limit truncation left trailing function words ("... varied
     run-to-run within").

Observed on a meta-research manuscript whose finding sentences are long and
clause-heavy.
"""
import pytest

from app.report_generator import DANGLING_HEAD_WORDS, short_finding_heading


LONG_FINDINGS = [
    "Under-specified captions about the aggregation/comparison target can yield "
    "opposing, defensible reproduction verdicts even with identical data access, "
    "as demonstrated by the control (C0) figure.",
    "Modern reporting practices close most apparent incompleteness in this sample: "
    "denominators are recoverable by inspection, and thresholds for counts are "
    "usually present in deposited code; only one class remained unresolved.",
    "Retrieval behavior was unstable across identically configured runs: attempts "
    "and successes varied run-to-run within the same figure under a no-retrieval "
    "(restricted) condition.",
    "In a screened example scatter panel, a vector probe counted 270,775 path-fill "
    "operations, supporting that denominators can be recovered by inspection when "
    "every unit is plotted.",
    "For the control figure, recomputing sensitivity from deposited per-sample "
    "values gave 0.886 across 48 samples versus the published 0.993, with 13 "
    "samples near 0.59.",
]


@pytest.mark.parametrize("sentence", LONG_FINDINGS)
def test_heading_never_ends_on_a_function_word(sentence):
    heading = short_finding_heading(sentence)
    last = heading.split()[-1].strip(".,;:").casefold()
    assert last not in DANGLING_HEAD_WORDS, heading


@pytest.mark.parametrize("sentence", LONG_FINDINGS)
def test_heading_respects_the_word_budget(sentence):
    assert len(short_finding_heading(sentence).split()) <= 14


def test_leading_adverbial_phrase_is_not_the_whole_heading():
    heading = short_finding_heading(LONG_FINDINGS[3])
    assert not heading.casefold().startswith("in a screened example scatter panel")
    assert "vector probe" in heading


def test_colon_is_preferred_over_a_bare_comma():
    heading = short_finding_heading(LONG_FINDINGS[2])
    assert heading == "Retrieval behavior was unstable across identically configured runs"


def test_coordinate_adjective_comma_does_not_end_the_heading():
    heading = short_finding_heading(LONG_FINDINGS[0])
    assert not heading.rstrip(".").endswith("opposing")


def test_thousands_separator_is_not_a_clause_boundary():
    heading = short_finding_heading(LONG_FINDINGS[3])
    assert not heading.rstrip(".").endswith("270")


def test_short_sentence_is_returned_essentially_unchanged():
    assert short_finding_heading("Culture shifts cells toward a stem-like state.") == (
        "Culture shifts cells toward a stem-like state"
    )
