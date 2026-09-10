import os
import pytest
from app.literature_retrieval import configured_retriever

pytestmark=pytest.mark.literature_integration


@pytest.mark.skipif(os.getenv("RUN_LITERATURE_INTEGRATION")!="1",reason="Live provider test is opt-in")
def test_live_biomedical_retrieval_finds_known_ipsc_anchor(tmp_path):
    retriever=configured_retriever(tmp_path/"cache")
    records=retriever.search("human induced pluripotent stem cells lentiviral reprogramming",5,year_max=2011)
    assert records and any(x.get("doi") or x.get("pmid") for x in records)
    assert any("pluripotent" in (x.get("title") or "").casefold() for x in records)


@pytest.mark.skipif(os.getenv("RUN_LITERATURE_INTEGRATION")!="1",reason="Live provider test is opt-in")
def test_live_clinical_retrieval_normalizes_identifiers(tmp_path):
    retriever=configured_retriever(tmp_path/"cache")
    records=retriever.search("indwelling pleural catheter talc pleurodesis randomized trial",5)
    assert records and any(x.get("doi") or x.get("pmid") for x in records)
    assert all(x.get("retrieved_via") and x.get("retrieval_route")=="claim_search" for x in records)
