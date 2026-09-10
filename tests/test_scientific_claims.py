import json

import pytest

from app.scientific_claims import infer_paper_id, load_figure_analyses, read_json
from app.scientific_claims_schema import SCIENTIFIC_CLAIMS_SCHEMA


def test_infer_paper_id_from_evidence_directory(tmp_path):
    evidence_path = tmp_path / "paper_alpha" / "paper_evidence.json"
    evidence_path.parent.mkdir()
    evidence_path.write_text("{}", encoding="utf-8")
    assert infer_paper_id(evidence_path, {}) == "paper_alpha"


def test_explicit_paper_id_takes_precedence(tmp_path):
    path = tmp_path / "folder" / "paper_evidence.json"
    assert infer_paper_id(path, {"paper_id": "explicit-id"}) == "explicit-id"


def test_loads_only_production_figure_analyses_in_numeric_order(tmp_path):
    (tmp_path / "Figure_10_image_plus_legend.md").write_text("ten")
    (tmp_path / "Figure_2_image_plus_legend.md").write_text("two")
    (tmp_path / "Figure_1_image_only.md").write_text("ignored")
    loaded = load_figure_analyses(tmp_path)
    assert [item["content"] for item in loaded] == ["two", "ten"]


def test_read_json_reports_invalid_input(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("not json")
    with pytest.raises(ValueError, match="Invalid JSON"):
        read_json(path)


def test_external_validation_has_component_level_structure():
    claim_schema = SCIENTIFIC_CLAIMS_SCHEMA["properties"]["claims"]["items"]
    validation = claim_schema["properties"]["external_validation"]

    assert set(claim_schema["properties"]) == set(claim_schema["required"])
    assert validation["additionalProperties"] is False
    assert validation["properties"]["status"]["enum"] == [
        "full",
        "partial",
        "none",
        "unclear",
    ]
    assert validation["required"] == [
        "status",
        "testable_components",
        "untestable_components",
        "required_data",
    ]
