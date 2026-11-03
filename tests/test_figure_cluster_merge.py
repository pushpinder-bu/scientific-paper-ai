"""Regression tests for should_merge_visual_clusters.

A degenerate visual cluster — one with zero width or zero height — reaches the
similarity ratios at the end of should_merge_visual_clusters and used to raise
ZeroDivisionError there. Real PDFs produce these: hairline rules, link
rectangles, and clipped image regions all land as zero-extent boxes.

Found by running BUILD over a pandoc/xelatex-produced manuscript, which
crashed in PASS 3 of analyze_pdf_layout.
"""
import pytest

from app.figure_extractor import should_merge_visual_clusters


def box(x0, y0, x1, y1):
    return {"x0": x0, "y0": y0, "x1": x1, "y1": y1}


PAGE_W, PAGE_H = 595.0, 842.0


def test_two_zero_width_clusters_do_not_raise():
    a = box(100.0, 100.0, 100.0, 200.0)
    b = box(300.0, 100.0, 300.0, 200.0)
    assert should_merge_visual_clusters(a, b, PAGE_W, PAGE_H) in (True, False)


def test_two_zero_height_clusters_do_not_raise():
    a = box(100.0, 100.0, 200.0, 100.0)
    b = box(100.0, 300.0, 200.0, 300.0)
    assert should_merge_visual_clusters(a, b, PAGE_W, PAGE_H) in (True, False)


def test_fully_degenerate_points_do_not_raise():
    a = box(10.0, 10.0, 10.0, 10.0)
    b = box(400.0, 700.0, 400.0, 700.0)
    assert should_merge_visual_clusters(a, b, PAGE_W, PAGE_H) in (True, False)


def test_one_degenerate_one_real_does_not_raise():
    a = box(100.0, 100.0, 100.0, 100.0)
    b = box(120.0, 100.0, 400.0, 400.0)
    assert should_merge_visual_clusters(a, b, PAGE_W, PAGE_H) in (True, False)


def test_identical_adjacent_panels_still_merge():
    """The guard must not change behaviour for ordinary boxes."""
    a = box(50.0, 100.0, 250.0, 300.0)
    b = box(260.0, 100.0, 460.0, 300.0)
    assert should_merge_visual_clusters(a, b, PAGE_W, PAGE_H) is True


def test_distant_dissimilar_panels_still_do_not_merge():
    a = box(50.0, 50.0, 90.0, 90.0)
    b = box(500.0, 700.0, 560.0, 830.0)
    assert should_merge_visual_clusters(a, b, PAGE_W, PAGE_H) is False
