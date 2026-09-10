from app.query.identity import canonical_id
from app.query.intent import parse_query_intent
from app.query.library import discover_library,generate_paper_index


def test_canonical_identity_prefers_publication_identifiers(tmp_path):
    assert canonical_id({"doi":"10.1/ABC"})=="doi:10.1/abc"
    assert canonical_id({"pmid":"123"})=="pmid:123"
    assert canonical_id({"pmcid":"pmc456"})=="pmcid:PMC456"
    first=canonical_id({"title":"A title","year":2020,"first_author":"Smith"})
    second=canonical_id({"title":"A title","year":2020,"first_author":"Smith"})
    assert first==second and first.startswith("internal:")


def test_existing_library_has_canonical_metadata_and_alias_resolution():
    library=discover_library("outputs")
    assert library
    for paper in library:
        assert paper["canonical_id"]
        assert paper["display_name"]
        assert paper["title"]
        assert paper["authors"]
        assert paper["first_author"]
        assert paper["aliases"]
        if paper.get("doi"):assert paper["canonical_id"].startswith("doi:")
    somers=parse_query_intent("What did the Somers paper report?",library)
    assert somers.paper_scope==["Somers_2010_STEM_CELLS"]
    entity=parse_query_intent("What effect did KMT2D loss have in Somers?",library)
    assert entity.paper_scope==["Somers_2010_STEM_CELLS"]
    assert entity.biological_entities==["KMT2D"]

