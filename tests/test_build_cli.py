from pathlib import Path

from scripts.generate_paper_reports import parser, safe_id


def test_build_cli_defaults_and_paper_id_derivation():
    args=parser().parse_args(["Smith paper 2026.pdf"])
    assert args.analysis_policy=="off"
    assert args.literature_context=="targeted"
    assert args.visual_policy=="curated"
    assert args.output_root==Path("outputs")
    assert safe_id(args.pdf,args.paper_id)=="Smith_paper_2026"


def test_build_cli_compatibility_aliases_still_parse():
    args=parser().parse_args(["paper.pdf","--full-visuals","--literature-context","deep"])
    assert args.full_visuals and args.literature_context=="deep"


def test_build_cli_current_and_legacy_options_parse_together():
    args=parser().parse_args(["paper.pdf","--paper-id","Smith2026","--analysis-policy","selective","--literature-context","full","--visual-policy","full","--refresh-resources","--refresh-literature","--force-report","--dry-run"])
    assert args.paper_id=="Smith2026" and args.analysis_policy=="selective"
    assert args.refresh_resources and args.refresh_literature and args.force_report and args.dry_run
