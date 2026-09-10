import json

from app.experimental_contrast import decompose_claim_contrasts,enrich_claims_with_contrasts
from app.finding_evidence_map import build as build_finding_map
from app.literature_context import challenge_intents,challenge_queries,contextualize_claim,search_representation
from app.report_generator import experimental_contrast_caveat


def labeled(raw,*more):return {"raw_label":raw,"raw_labels":[raw,*more],"normalized_labels":[]}
def experiment(kind,a,b,comparison="A versus B",extra=None):
    item={"experiment_id":"E1","name":"Comparison","cell_types":[],"tissues":[],"assays":[labeled("functional assay")],"readouts":[labeled("functional outcome")],"biological_model_or_system":labeled("matched system"),"experimental_factors":[{"factor":labeled(kind),"factor_type":kind,"groups":[a,b],"reference_group":b,"comparisons":[comparison]}]}
    item.update(extra or {});return item
def claim(text="Strategy A outperforms strategy B."):return {"claim_id":"C001","claim":text,"claim_importance":"central","supporting_evidence":[],"external_validation":{}}


def test_clean_single_variable_comparison():
    result=decompose_claim_contrasts(claim("DrugA performs better than Vehicle."),[experiment("treatment",labeled("DrugA"),labeled("Vehicle"),"DrugA versus Vehicle")])[0]
    assert result["contrast_class"]=="CLEAN_SINGLE_VARIABLE_COMPARISON"
    assert "FOCAL_VARIABLE_ISOLATED" in result["attribution_scope"]


def test_treatment_attributes_are_one_intended_intervention():
    result=decompose_claim_contrasts(claim("DrugX changes the outcome compared with untreated cells."),[experiment("treatment",labeled("Untreated"),labeled("DrugX 10 uM 24 h"),"Untreated versus DrugX 10 uM 24 h")])[0]
    assert result["contrast_class"]=="CLEAN_SINGLE_VARIABLE_COMPARISON"
    assert result["additional_co_defining_variables"]==[]
    assert result["group_b"]["intervention"]["dose"]==["10 uM"]
    assert result["group_b"]["intervention"]["duration"]==["24 h"]


def test_vehicle_vs_treatment_is_clean():
    result=decompose_claim_contrasts(claim("CompoundZ changes output compared with vehicle."),[experiment("drug treatment",labeled("Vehicle"),labeled("CompoundZ 5 µM"),"Vehicle versus CompoundZ")])[0]
    assert result["contrast_class"]=="CLEAN_SINGLE_VARIABLE_COMPARISON"


def test_wild_type_vs_knockout_is_clean():
    result=decompose_claim_contrasts(claim("GeneX knockout reduces the phenotype versus WT."),[experiment("genetic perturbation",labeled("WT","Wild type"),labeled("GeneX KO","GeneX−/−","Knockout"),"WT versus GeneX KO")])[0]
    assert result["contrast_class"]=="CLEAN_SINGLE_VARIABLE_COMPARISON"
    assert result["potential_alternative_attributions"]==[]
    c=claim("GeneX knockout reduces the phenotype versus WT.");c["claim_type"]="mechanistic";c["experimental_contrasts"]=[result]
    assert search_representation(c)["contrast_anchors"]==[]


def test_composite_cell_sorting_and_alternative_attribution():
    a=labeled("MarkerA+","Base+Helper+MarkerA+");b=labeled("MarkerB+","Base+Exclude−MarkerB+")
    result=decompose_claim_contrasts(claim("MarkerA sorting outperforms MarkerB sorting."),[experiment("phenotype selection",a,b,"MarkerA versus MarkerB")])[0]
    assert result["contrast_class"]=="COMPOSITE_STRATEGY_COMPARISON"
    assert "FOCAL_VARIABLE_NOT_ISOLATED" in result["attribution_scope"]
    assert any("Helper" in x["variables"] or "Exclude" in x["variables"] for x in result["potential_alternative_attributions"])


def test_treatment_cotreatment_asymmetry():
    result=decompose_claim_contrasts(claim("DrugA performs better than DrugB."),[experiment("treatment",labeled("DrugA + Rescue"),labeled("DrugB"),"DrugA versus DrugB")])[0]
    assert result["contrast_class"]=="ASYMMETRIC_POPULATION_DEFINITION"
    assert any("Rescue" in x["variables"] for x in result["potential_alternative_attributions"])


def test_genetic_background_asymmetry():
    a=labeled("Knockout", "Knockout", "Background-1");b=labeled("Wild type", "Wild type", "Background-2")
    result=decompose_claim_contrasts(claim("Knockout differs from Wild type."),[experiment("genotype",a,b,"Knockout versus Wild type")])[0]
    assert result["contrast_class"]=="ASYMMETRIC_POPULATION_DEFINITION"
    assert any("Background" in value for x in result["additional_co_defining_variables"] for value in x["values"])


def test_method_preprocessing_asymmetry():
    a=labeled("MethodA","MethodA","normalized input");b=labeled("MethodB","MethodB","raw input")
    result=decompose_claim_contrasts(claim("MethodA outperforms MethodB."),[experiment("preprocessing method",a,b,"MethodA versus MethodB")])[0]
    assert result["contrast_class"]=="ASYMMETRIC_POPULATION_DEFINITION"


def test_incomplete_comparison_is_explicit():
    result=decompose_claim_contrasts(claim("A performs better than B."),[])[0]
    assert result["contrast_class"]=="INSUFFICIENT_INFORMATION" and result["unresolved_variables"]


def test_contrast_propagates_to_claim_and_finding_map():
    package=enrich_claims_with_contrasts({"paper_id":"P","claims":[claim("StrategyA outperforms StrategyB.")]},[experiment("treatment",labeled("StrategyA"),labeled("StrategyB"),"StrategyA versus StrategyB")])
    assert package["claims"][0]["experimental_contrasts"]==package["experimental_contrasts"]
    finding=build_finding_map(package,{"major_findings":[]},{"experiments":[]})["findings"][0]
    assert finding["experimental_contrasts"]


def test_co_defining_variables_become_challenge_anchors():
    a=labeled("MarkerA+","Base+Helper+MarkerA+");b=labeled("MarkerB+","Base+MarkerB+")
    c=claim("MarkerA sorting identifies functional cells better than MarkerB sorting.")
    c["claim_type"]="marker";c["experimental_contrasts"]=decompose_claim_contrasts(c,[experiment("phenotype selection",a,b,"MarkerA versus MarkerB")])
    rep=search_representation(c);queries=challenge_queries(rep,challenge_intents(rep))
    assert "Helper" in rep["contrast_anchors"]
    assert any(q.get("alternative_attribution_anchor")=="Helper" for q in queries)


def test_covariable_source_is_not_automatically_contradiction():
    c=claim();c["experimental_contrasts"]=[]
    source={"title":"Helper supports function","year":2020,"doi":"10.1/x","relationship_to_claim":"SUPPORTING","source_text":"Helper marks functional cells.","alternative_attribution_anchor":"Helper","retrieval_route":"critical_challenge"}
    retained=contextualize_claim(c,[source],2021)["current_context"]["all_sources"][0]
    assert retained["relationship_class"]!="DIRECT_CONTRASTING" and retained["relationship_class"]!="RELATED_CONTRASTING"


def test_reader_wording_is_strategy_level():
    contrast={"contrast_class":"COMPOSITE_STRATEGY_COMPARISON","attribution_scope":["STRATEGY_LEVEL_SUPPORTED","FOCAL_VARIABLE_NOT_ISOLATED"],"group_a":{"label":"MethodA"},"group_b":{"label":"MethodB"},"differing_variables":[]}
    text=experimental_contrast_caveat({"claims":[{"experimental_contrasts":[contrast]}]})
    assert "strategy" in text and "uniquely attributable" in text


def test_lin_regression_reconstructs_full_panels_without_named_rules():
    claims=json.load(open("outputs/Lin2026/scientific_claims.json"));experiments=json.load(open("outputs/Lin2026/experiments.json"))["experiments"]
    result=enrich_claims_with_contrasts(claims,experiments)
    contrast=next(c for x in result["claims"] for c in x["experimental_contrasts"] if c["contrast_class"]=="COMPOSITE_STRATEGY_COMPARISON")
    assert contrast["contrast_class"]=="COMPOSITE_STRATEGY_COMPARISON"
    assert set(contrast["group_a"]["positive_conditions"])>={"CD34","CD90","EPCR","CD133","ITGA3"}
    assert set(contrast["group_b"]["positive_conditions"])>={"CD34","CD90","CD49f"}
    assert "CD38" in contrast["group_b"]["negative_conditions"]
    assert {x for d in contrast["additional_co_defining_variables"] for x in d["values"]}>={"EPCR","CD133","CD38"}
