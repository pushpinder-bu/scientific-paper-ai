from app.literature_retrieval import ClinicalTrialsGovRetriever,CompositeLiteratureRetriever,CrossrefRetriever,EuropePMCRetriever,OpenAlexRetriever,PubMedRetriever,deduplicate_sources
from app.literature_context import is_target_publication,scientific_relevance,search_representation
import json


def test_composite_search_invokes_each_eligible_provider_once():
    class Provider:
        def __init__(self,name):
            self.name=name
            self.calls=[]

        def search(self,query,limit,year_min=None,year_max=None,source_types=None):
            self.calls.append((query,limit,year_min,year_max,source_types))
            return [{"title":f"{self.name} result","year":2024,"doi":f"10.1/{self.name.casefold()}","retrieved_via":[self.name]}]

    providers=[Provider("First"),Provider("Second")]
    retriever=CompositeLiteratureRetriever(providers)

    results=retriever.search("claim query",7,2020,2025,["FULL_ARTICLE"])

    assert [len(provider.calls) for provider in providers]==[1,1]
    assert all(provider.calls[0]==("claim query",7,2020,2025,["FULL_ARTICLE"]) for provider in providers)
    assert len(results)==2


def test_pubmed_normalization():
    item={"uid":"123","title":"A result","authors":[{"name":"A Author"}],"fulljournalname":"J","pubdate":"2020 Jan","articleids":[{"idtype":"doi","value":"10.1/a"},{"idtype":"pubmed","value":"123"}],"pubtype":["Clinical Trial"]}
    result=PubMedRetriever.normalize(item,"Results showed a direct effect.")
    assert result["pmid"]=="123" and result["doi"]=="10.1/a" and result["source_type"]=="CLINICAL_TRIAL" and result["evidence_text"]


def test_europe_pmc_normalization():
    result=EuropePMCRetriever.normalize({"id":"123","source":"MED","title":"A result","authorString":"A Author, B Author","journalTitle":"J","pubYear":"2021","doi":"10.1/a","pmid":"123","pmcid":"PMC9","abstractText":"Methods and results."})
    assert result["pmcid"]=="PMC9" and result["retrieved_via"]==["EuropePMC"] and result["year"]==2021


def test_openalex_normalization():
    result=OpenAlexRetriever.normalize({"id":"https://openalex.org/W1","display_name":"A result","publication_year":2022,"ids":{"doi":"https://doi.org/10.1/a","pmid":"https://pubmed.ncbi.nlm.nih.gov/123"},"authorships":[],"primary_location":{"source":{"display_name":"J"}},"abstract_inverted_index":{"Direct":[0],"result":[1]},"type":"article"})
    assert result["doi"]=="10.1/a" and result["pmid"]=="123" and result["evidence_text"]=="Direct result"


def test_crossref_normalization():
    result=CrossrefRetriever.normalize({"title":["A result"],"container-title":["J"],"published-online":{"date-parts":[[2023,1,1]]},"DOI":"10.1/a","URL":"https://doi.org/10.1/a","abstract":"<jats:p>Result text</jats:p>","author":[{"given":"A","family":"Author"}]})
    assert result["year"]==2023 and result["authors"]==["A Author"] and "Result text" in result["evidence_text"]


def test_clinical_trials_registry_normalization_is_not_peer_reviewed_evidence():
    result=ClinicalTrialsGovRetriever.normalize({"protocolSection":{"identificationModule":{"nctId":"NCT1","briefTitle":"Trial"},"descriptionModule":{"briefSummary":"Registry summary"},"statusModule":{"overallStatus":"COMPLETED","studyFirstPostDateStruct":{"date":"2018-01-01"}},"designModule":{"studyType":"INTERVENTIONAL"},"outcomesModule":{"primaryOutcomes":[{"measure":"Success"}]}}})
    assert result["registry_id"]=="NCT1" and result["peer_review_status"]=="registry" and result["trial_status"]=="COMPLETED"


def test_deduplication_merges_provider_provenance():
    base={"title":"The Same Study","year":2020,"doi":"10.1/a","pmid":"123","evidence_text":""}
    sources=[dict(base,retrieved_via=["PubMed"]),dict(base,retrieved_via=["EuropePMC"],evidence_text="Abstract result."),dict(base,retrieved_via=["Crossref"])]
    result=deduplicate_sources(sources)
    assert len(result)==1 and result[0]["retrieved_via"]==["Crossref","EuropePMC","PubMed"] and result[0]["evidence_text"]=="Abstract result."


def test_deduplication_preserves_multi_route_and_multi_intent_provenance():
    base={"title":"Study","year":2020,"doi":"10.1/x","retrieved_via":["PubMed"],"evidence_text":""}
    a=dict(base,retrieval_provenance=[{"route":"claim_search","query":"q1","provider":"PubMed"}])
    b=dict(base,retrieval_provenance=[{"route":"critical_challenge","query":"q2","provider":"PubMed","challenge_intent_id":"CH02"}],challenge_intent_ids=["CH02"],challenge_intent_types=["CONTEXT_DEPENDENCE"])
    c=dict(base,retrieval_provenance=[{"route":"critical_challenge","query":"q3","provider":"PubMed","challenge_intent_id":"CH05"}],challenge_intent_ids=["CH05"],challenge_intent_types=["COMPARATOR_SUPPORT"])
    result=deduplicate_sources([a,b,c])[0]
    assert {x["route"] for x in result["retrieval_provenance"]}=={"claim_search","critical_challenge"}
    assert result["challenge_intent_ids"]==["CH02","CH05"]


def test_deduplication_preserves_confound_tags_when_a_paper_reference_hit_is_seen_first():
    # citation_graph() (the paper_reference/citing_paper routes) sets
    # retrieval_route but never populates retrieval_provenance. So when the
    # same paper is ALSO retrieved via critical_challenge search -- e.g. it
    # is both one of the target paper's own citations AND a genuine confound
    # candidate, which is exactly what happened with a real EPCR paper that
    # was simultaneously a Lin2026 reference and a CONFOUNDING_VARIABLE hit
    # -- the paper_reference copy is seen first in the combined candidate
    # list and becomes the merge base. Before this fix, scalar tags like
    # confound_entity and challenge_intent_type on the later
    # critical_challenge duplicate were silently dropped during the merge
    # (only the plural challenge_intent_ids/challenge_intent_types were kept),
    # so scientific_relevance() never saw them and fell back to the wrong,
    # claim-anchor-based test for what was actually a genuine confound
    # source -- rejecting it as CITATION_NOT_CLAIM_RELEVANT.
    paper_reference_hit = {
        "title": "EPCR expression marks UM171-expanded CD34+ cord blood stem cells",
        "year": 2017, "doi": "10.1182/blood-2016-11-750729",
        "retrieval_route": "paper_reference", "retrieved_via": ["OpenAlex"],
    }
    confound_hit = {
        "title": "EPCR expression marks UM171-expanded CD34+ cord blood stem cells",
        "year": 2017, "doi": "10.1182/blood-2016-11-750729",
        "retrieval_route": "critical_challenge", "retrieved_via": ["OpenAlex"],
        "retrieval_provenance": [{"route": "critical_challenge", "query": "PROCR (EPCR, CD201) HSC marker", "provider": "OpenAlex", "challenge_intent_id": "CH07", "challenge_type": "CONFOUNDING_VARIABLE", "query_variant": "CH07-Q3"}],
        "literature_task": "critical_challenge", "challenge_intent_id": "CH07", "challenge_intent_type": "CONFOUNDING_VARIABLE",
        "challenge_intent_ids": ["CH07"], "challenge_intent_types": ["CONFOUNDING_VARIABLE"],
        "counter_hypothesis": "PROCR (EPCR, CD201) may co-vary with ITGA3 or CD49f in this system.",
        "confound_entity": "PROCR (EPCR, CD201)",
    }
    result = deduplicate_sources([paper_reference_hit, confound_hit])
    assert len(result) == 1
    merged = result[0]
    assert merged["retrieval_route"] == "paper_reference"  # historical-citation classification is untouched
    assert merged["confound_entity"] == "PROCR (EPCR, CD201)"
    assert merged["challenge_intent_type"] == "CONFOUNDING_VARIABLE"
    assert merged["challenge_intent_id"] == "CH07"
    assert merged["literature_task"] == "critical_challenge"
    assert "PROCR" in merged["counter_hypothesis"]


def test_somers_false_positive_titles_fail_hard_relevance_gate():
    claims={x["claim_id"]:x for x in json.load(open("outputs/Somers_2010_STEM_CELLS/scientific_claims.json"))["claims"]}
    cases=[
        ("C002","Chloroplast Vector Systems for Biotechnology Applications","This review discusses chloroplast transformation vectors and biotechnology applications."),
        ("C004","Mosaic TP53 pathogenic variant in early-onset breast cancer: a case report.","A patient with breast cancer carried a mosaic TP53 variant."),
        ("C005","Modeling Pediatric Inherited Cardiomyopathies Using Human iPSC-Derived Cardiac Organoids: A Systematic Review and Meta-Analysis","A review of cardiac organoid models for inherited cardiomyopathy."),
    ]
    for claim_id,title,abstract in cases:
        keep,_,reason,_=scientific_relevance({"title":title,"evidence_text":abstract,"retrieval_route":"claim_search"},search_representation(claims[claim_id]))
        assert not keep and reason in {"NO_ANCHOR_OVERLAP","GENERIC_TERM_MATCH_ONLY","WRONG_OUTCOME","WRONG_BIOLOGICAL_CONTEXT"}


def test_target_publication_identity_is_detected_by_doi_or_title():
    metadata={"doi":"10.1080/28361512.2025.2599802","title":"KMT2D-deficiency destabilizes lineage progression in immature neural progenitors"}
    assert is_target_publication({"doi":"https://doi.org/10.1080/28361512.2025.2599802"},metadata)
    assert is_target_publication({"title":"KMT2D deficiency destabilizes lineage progression in immature neural progenitors"},metadata)


def test_composite_claim_requires_driver_for_direct_or_related_evidence():
    # Hand-authored claims rather than live outputs/KMT2D_CarlyG/scientific_claims.json:
    # outputs/ is gitignored and gets overwritten on reprocessing, so a claim_id
    # lookup against it can silently stop matching the entity/vocabulary this
    # test was written around. These claims exercise the same
    # scientific_relevance() driver-anchor logic deterministically: C002 is a
    # driver-requiring claim where a source only discusses a downstream entity
    # (retained as FIELD_CONTEXT); C001 is a driver-requiring claim where the
    # source discusses neither the driver nor any downstream entity (rejected).
    claims={
        "C001": {
            "claim_id": "C001", "claim_type": "mechanistic", "claim_scope": "mechanism",
            "claim": "GENE1 loss abolishes regulatory chromatin coupling and causes premature neural lineage activation.",
            "models": ["human neural progenitor cells"], "conditions": [],
            "supporting_evidence": [{"evidence_type": "ATAC-seq", "experiment": "chromatin coupling analysis", "result": "Loss of coupling in knockout."}],
        },
        "C002": {
            "claim_id": "C002", "claim_type": "computational", "claim_scope": "mechanism",
            "claim": "GENE1-/- neural progenitors exhibit broader regulatory chromatin accessibility with more high-linkage DORC elements near PAX6, reflecting altered transcription than WT.",
            "models": ["human neural progenitor cells"], "conditions": [],
            "supporting_evidence": [{"evidence_type": "ATAC-seq", "experiment": "chromatin accessibility mapping", "result": "Broader DORC architecture near PAX6 in knockout."}],
        },
    }
    rep=search_representation(claims["C002"])
    keep,_,reason,details=scientific_relevance({"title":"PAX6 is required for neurogenesis","evidence_text":"PAX6 controls neural progenitor lineage differentiation and transcription.","retrieval_route":"claim_search"},rep)
    assert keep and not details["driver_matches"] and details["suggested_evidence_level"]=="FIELD_CONTEXT"
    keep,_,reason,_=scientific_relevance({"title":"PEAK predicts regulatory network linkages","evidence_text":"Peak-gene links were inferred during sea urchin development.","retrieval_route":"claim_search"},search_representation(claims["C001"]))
    assert not keep and reason=="NO_DRIVER_MATCH"


def test_repository_metadata_is_not_assumed_peer_reviewed():
    openalex=OpenAlexRetriever.normalize({"id":"https://openalex.org/W1","display_name":"Repository item","publication_year":2025,"ids":{},"authorships":[],"primary_location":{"source":None},"type":"dissertation"})
    crossref=CrossrefRetriever.normalize({"title":["Repository item"],"issued":{"date-parts":[[2025]]},"type":"dissertation","DOI":"10.1/x"})
    assert openalex["peer_review_status"]=="unknown" and crossref["peer_review_status"]=="unknown"


def test_publication_subtypes_separate_abstracts_from_full_articles():
    abstract=PubMedRetriever.normalize({"uid":"1","title":"Meeting result","fulljournalname":"J Supplement","pubdate":"2024","pubtype":["Conference Abstract"]})
    article=OpenAlexRetriever.normalize({"id":"https://openalex.org/W2","display_name":"Full study","publication_year":2024,"ids":{},"authorships":[],"primary_location":{"source":{"display_name":"Journal"}},"type":"article"})
    thesis=CrossrefRetriever.normalize({"title":["A dissertation"],"issued":{"date-parts":[[2024]]},"type":"dissertation"})
    assert abstract["publication_subtype"]=="CONFERENCE_ABSTRACT"
    assert article["publication_subtype"]=="FULL_ARTICLE"
    assert thesis["publication_subtype"]=="THESIS"


def test_genes_development_doi_is_a_peer_reviewed_full_article():
    result=OpenAlexRetriever.normalize({"id":"https://openalex.org/W2083516106","display_name":"Multicilin drives centriole biogenesis via E2f proteins","publication_year":2014,"ids":{"doi":"https://doi.org/10.1101/gad.243832.114"},"authorships":[],"type":"preprint","primary_location":{"version":"publishedVersion","raw_type":"journal-article","source":{"display_name":"Genes & Development","type":"journal"}}})
    assert result["doi"]=="10.1101/gad.243832.114"
    assert result["source_type"]!="PREPRINT" and result["publication_subtype"]=="FULL_ARTICLE"
    assert result["peer_review_status"]=="peer_reviewed"


def test_journal_supplement_abstract_is_not_a_full_primary_article():
    result=CrossrefRetriever.normalize({"title":["Meeting Abstract: immune response"],"container-title":["The Journal of Immunology Supplement"],"published-online":{"date-parts":[[2019,5,1]]},"DOI":"10.4049/jimmunol.194.supp.135.2","type":"journal-article","subtype":"journal supplement abstract","abstract":"Results from a conference abstract."})
    assert result["publication_subtype"]=="JOURNAL_SUPPLEMENT_ABSTRACT"
    assert result["source_type"]!="PRIMARY_EXPERIMENTAL"
    assert result["publication_date"]=="2019-05-01"


def test_full_article_with_experimental_text_normalizes_other_source_type():
    result=CrossrefRetriever.normalize({"title":["Experimental study"],"container-title":["Journal"],"published-online":{"date-parts":[[2020,2,3]]},"type":"journal-article","abstract":"We show a reproducible biological effect."})
    assert result["publication_subtype"]=="FULL_ARTICLE" and result["source_type"]=="PRIMARY_EXPERIMENTAL"
