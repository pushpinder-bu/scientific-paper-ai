"""Evidence-grounded decomposition of comparative experimental groups."""
from __future__ import annotations

import re

CONTRAST_CLASSES = {
    "CLEAN_SINGLE_VARIABLE_COMPARISON", "MOSTLY_MATCHED_WITH_MINOR_DIFFERENCES",
    "COMPOSITE_STRATEGY_COMPARISON", "ASYMMETRIC_POPULATION_DEFINITION",
    "INSUFFICIENT_INFORMATION",
}

GROUP_FIELDS = (
    "positive_conditions", "negative_conditions", "treatments", "perturbations",
    "genotype", "cell_type", "tissue_source", "timepoint", "culture_condition",
    "preprocessing", "assay_readout", "other_defining_variables",
)

INTERVENTION_FIELDS = ("type", "target", "dose", "duration", "timing", "vehicle_control")
INTERVENTION_SCHEMA={"type":"object","additionalProperties":False,"properties":{field:{"type":"array","items":{"type":"string"}} for field in INTERVENTION_FIELDS},"required":list(INTERVENTION_FIELDS)}

GROUP_SCHEMA={"type":"object","additionalProperties":False,"properties":{"label":{"type":"string"},"focal_variable":{"type":"string"},"intervention":INTERVENTION_SCHEMA,**{field:{"type":"array","items":{"type":"string"}} for field in GROUP_FIELDS}},"required":["label","focal_variable","intervention",*GROUP_FIELDS]}
EXPERIMENTAL_CONTRAST_SCHEMA={"type":"object","additionalProperties":False,"properties":{"claim_id":{"type":["string","null"]},"comparison_id":{"type":"string"},"comparison_text":{"type":"string"},"group_a":GROUP_SCHEMA,"group_b":GROUP_SCHEMA,"shared_variables":{"type":"array","items":{"type":"object"}},"differing_variables":{"type":"array","items":{"type":"object"}},"intended_experimental_variables":{"type":"array","items":{"type":"object"}},"additional_co_defining_variables":{"type":"array","items":{"type":"object"}},"unresolved_variables":{"type":"array","items":{"type":"string"}},"contrast_class":{"type":"string","enum":sorted(CONTRAST_CLASSES)},"attribution_scope":{"type":"array","items":{"type":"string","enum":["STRATEGY_LEVEL_SUPPORTED","FOCAL_VARIABLE_ISOLATED","FOCAL_VARIABLE_NOT_ISOLATED","ATTRIBUTION_UNCERTAIN"]}},"potential_alternative_attributions":{"type":"array","items":{"type":"object"}},"evidence_provenance":{"type":"array","items":{"type":"object"}},"confidence":{"type":"string","enum":["HIGH","MODERATE","LOW"]}},"required":["claim_id","comparison_id","comparison_text","group_a","group_b","shared_variables","differing_variables","intended_experimental_variables","additional_co_defining_variables","unresolved_variables","contrast_class","attribution_scope","potential_alternative_attributions","evidence_provenance","confidence"]}


def _strings(value):
    if isinstance(value, str): return [value]
    if isinstance(value, list): return [x for item in value for x in _strings(item)]
    if isinstance(value, dict):
        return _strings(value.get("raw_labels", [])) + _strings(value.get("raw_label")) + _strings(value.get("normalized_labels", []))
    return []


def _unique(values):
    result=[]
    for value in values:
        value=str(value or "").strip()
        if value and value.casefold() not in {x.casefold() for x in result}: result.append(value)
    return result


def _marker_conditions(labels):
    positive=[]; negative=[]
    for label in labels:
        compact=re.sub(r"\s+", "", label).replace("–", "−")
        for marker,sign in re.findall(r"([A-Za-z][A-Za-z0-9α-ωΑ-Ω/]*)\s*([+−])", compact):
            (positive if sign=="+" else negative).append(marker)
    return _unique(positive),_unique(negative)


def _tokens(text):
    return {x.casefold().rstrip("+-") for x in re.findall(r"[A-Za-z][A-Za-z0-9+/-]{1,}", text or "") if x.casefold().rstrip("+-") not in {"versus","than","with","after","before","strategy","panel","group"}}


def _group(label, factor_type, experiment, enriched_labels):
    labels=_unique(_strings(label)+enriched_labels)
    kind=(factor_type or "").casefold()
    marker_factor=any(x in kind for x in ("phenotype","marker","sorting","selection","gate","panel"))
    positive,negative=_marker_conditions(labels) if marker_factor else ([],[])
    result={"label":next(iter(_strings(label)), labels[0] if labels else ""),"focal_variable":next(iter(_strings(label)), "")}
    for field in GROUP_FIELDS: result[field]=[]
    result["intervention"]={field:[] for field in INTERVENTION_FIELDS}
    result["positive_conditions"],result["negative_conditions"]=positive,negative
    if any(x in kind for x in ("treat","drug","dose","exposure")):
        result["treatments"]=_unique(part.strip() for x in labels for part in re.split(r"\s+\+\s+|\s+and\s+",x) if part.strip())
        intervention=result["intervention"]
        intervention["type"]=["treatment"]
        intervention["dose"]=_unique(m.group(0) for x in labels for m in re.finditer(r"\b\d+(?:\.\d+)?\s*(?:nM|uM|µM|mM|ng/ml|ug/ml|mg/ml|mg/kg)\b",x,re.I))
        intervention["duration"]=_unique(m.group(0) for x in labels for m in re.finditer(r"\b\d+(?:\.\d+)?\s*(?:h|hr|hrs|hours?|d|days?|weeks?)\b",x,re.I))
        controls=r"\b(?:untreated|no\s+\w+|vehicle|control|ctrl|NT)\b"
        intervention["vehicle_control"]=_unique(x for x in labels if re.search(controls,x,re.I))
        intervention["target"]=_unique(re.sub(r"\b\d+(?:\.\d+)?\s*(?:nM|uM|µM|mM|ng/ml|ug/ml|mg/ml|mg/kg|h|hr|hrs|hours?|d|days?|weeks?)\b","",x,flags=re.I).strip(" ,-") for x in labels if not re.search(controls,x,re.I))
    if any(x in kind for x in ("perturb","knock","intervention")):result["perturbations"]=labels
    if any(x in kind for x in ("genotype","genetic","mutation","strain")):
        result["genotype"]=labels;result["intervention"]["type"]=["genetic perturbation"]
        result["intervention"]["target"]=_unique(re.findall(r"[A-Za-z][A-Za-z0-9-]*(?=−/−|-/-|\s+(?:KO|knockout))",x,re.I)[0] for x in labels if re.findall(r"[A-Za-z][A-Za-z0-9-]*(?=−/−|-/-|\s+(?:KO|knockout))",x,re.I))
    if any(x in kind for x in ("method","preprocess","normalization","pipeline","analysis")):result["preprocessing"]=labels
    result["cell_type"]=_unique(_strings(experiment.get("cell_types",[])))
    result["tissue_source"]=_unique(_strings(experiment.get("tissues",[])))
    result["culture_condition"]=_unique(_strings(experiment.get("biological_model_or_system",{})))
    result["assay_readout"]=_unique(_strings(experiment.get("assays",[]))+_strings(experiment.get("readouts",[])))
    return result


def _definition_index(experiments):
    index={}
    for experiment in experiments:
        for factor in experiment.get("experimental_factors",[]):
            for group in factor.get("groups",[]):
                labels=_unique(_strings(group)); rich=max(labels,key=lambda x:len(_marker_conditions([x])[0])+len(_marker_conditions([x])[1]),default="")
                keys=_unique([group.get("raw_label","")]+[x for x in labels if sum(len(y) for y in _marker_conditions([x]))<=2])
                for label in keys:
                    for token in _tokens(label):
                        if rich and ("+" in rich or "−" in rich): index.setdefault(token,[]).append(rich)
    return index


def _shared_and_different(a,b):
    shared=[]; differing=[]
    for field in GROUP_FIELDS:
        av=a.get(field,[]);bv=b.get(field,[])
        common=[x for x in av if x.casefold() in {y.casefold() for y in bv}]
        shared.extend({"variable":field,"value":x} for x in common)
        only_a=[x for x in av if x.casefold() not in {y.casefold() for y in bv}]
        only_b=[x for x in bv if x.casefold() not in {y.casefold() for y in av}]
        if only_a or only_b:differing.append({"variable":field,"group_a":only_a,"group_b":only_b})
    return shared,differing


def _material_differences(differences):
    return [x for x in differences if x["variable"] in {"positive_conditions","negative_conditions","treatments","perturbations","genotype","preprocessing","other_defining_variables"}]


def _decompose_variables(material, factor, a, b, comparison):
    """Separate the manipulation being tested from genuine co-defining differences."""
    kind=(factor.get("factor_type") or "").casefold();marker_like=any(x in kind for x in ("phenotype","marker","sorting","selection","gate","panel"))
    focal=_tokens(comparison or f'{a.get("focal_variable","")} {b.get("focal_variable","")}')
    intended=[];additional=[]
    for difference in material:
        values=_unique(difference["group_a"]+difference["group_b"])
        if marker_like:
            focal_values=[x for x in values if _tokens(x)&focal]
            extra_values=[x for x in values if x not in focal_values]
            if focal_values:intended.append({**difference,"values":focal_values})
            if extra_values:additional.append({**difference,"group_a":[x for x in difference["group_a"] if x in extra_values],"group_b":[x for x in difference["group_b"] if x in extra_values],"values":extra_values})
        elif any(x in kind for x in ("treat","drug","dose","exposure","perturb","genotype","genetic","mutation","strain")):
            genuine=[x for x in values if re.search(r"\b(?:background|media|medium|passage|unrelated|co-?treat|rescue)\b",x,re.I)]
            intended_values=[x for x in values if x not in genuine]
            if intended_values:intended.append({**difference,"values":intended_values,"intervention":True})
            if genuine:additional.append({**difference,"group_a":[x for x in difference["group_a"] if x in genuine],"group_b":[x for x in difference["group_b"] if x in genuine],"values":genuine})
        else:additional.append({**difference,"values":values})
    return intended,additional


def decompose_claim_contrasts(claim, experiments, evidence=None, experimental_context=None):
    """Return conservative structured contrasts supported by existing experiment records."""
    text=claim.get("claim",""); wanted=_tokens(text); definitions=_definition_index(experiments)
    named={x.casefold() for x in re.findall(r"\b(?:[A-Z]{2,}[A-Za-z0-9+/-]*|[A-Za-z]+\d+[A-Za-z0-9+/-]*)\b",text)}
    candidates=[]
    for experiment in experiments:
        for fi,factor in enumerate(experiment.get("experimental_factors",[]),1):
            groups=factor.get("groups",[])
            if len(groups)<2:continue
            comparisons=factor.get("comparisons",[])
            haystack=" ".join(_strings(groups)+comparisons+_strings(experiment.get("name","")))
            overlap=len(wanted & _tokens(haystack))
            if overlap<2:continue
            group_overlap=len(wanted & _tokens(" ".join(_strings(groups))))
            named_overlap=len(named&_tokens(" ".join(_strings(groups))))
            candidates.append((overlap+group_overlap*4+named_overlap*20,experiment,fi,factor,groups[0],groups[1],comparisons))
    if not candidates:
        if not re.search(r"\b(?:versus|vs\.?|than|compared with|compared to)\b",text,re.I):return []
        empty={"label":"","focal_variable":"","intervention":{field:[] for field in INTERVENTION_FIELDS},**{field:[] for field in GROUP_FIELDS}}
        return [{"claim_id":claim.get("claim_id"),"comparison_id":f'{claim.get("claim_id","C")}-UNRESOLVED',"comparison_text":text,"group_a":dict(empty),"group_b":dict(empty),"shared_variables":[],"differing_variables":[],"intended_experimental_variables":[],"additional_co_defining_variables":[],"unresolved_variables":["operational group definitions were not recoverable"],"contrast_class":"INSUFFICIENT_INFORMATION","attribution_scope":["ATTRIBUTION_UNCERTAIN"],"potential_alternative_attributions":[],"evidence_provenance":[],"confidence":"LOW"}]
    candidates.sort(key=lambda x:x[0],reverse=True)
    _,experiment,fi,factor,raw_a,raw_b,comparisons=candidates[0]
    def enrich(raw):
        labels=_unique([raw.get("raw_label","")] if isinstance(raw,dict) else _strings(raw));tokens=set().union(*(_tokens(x) for x in labels)) if labels else set()
        return _unique(x for token in tokens for x in definitions.get(token,[]))
    a=_group(raw_a,factor.get("factor_type"),experiment,enrich(raw_a));b=_group(raw_b,factor.get("factor_type"),experiment,enrich(raw_b))
    shared,differing=_shared_and_different(a,b); material=_material_differences(differing)
    marker_like=bool(a["positive_conditions"] or a["negative_conditions"] or b["positive_conditions"] or b["negative_conditions"])
    intended,additional=_decompose_variables(material,factor,a,b,comparisons[0] if comparisons else "")
    if not a["label"] or not b["label"]:contrast_class="INSUFFICIENT_INFORMATION"
    elif not additional:contrast_class="CLEAN_SINGLE_VARIABLE_COMPARISON"
    elif marker_like or "panel" in " ".join(_strings(factor)).casefold():contrast_class="COMPOSITE_STRATEGY_COMPARISON"
    else:contrast_class="ASYMMETRIC_POPULATION_DEFINITION"
    attribution=["STRATEGY_LEVEL_SUPPORTED"]
    attribution.append("FOCAL_VARIABLE_ISOLATED" if contrast_class=="CLEAN_SINGLE_VARIABLE_COMPARISON" else "ATTRIBUTION_UNCERTAIN" if contrast_class=="INSUFFICIENT_INFORMATION" else "FOCAL_VARIABLE_NOT_ISOLATED")
    alternatives=[]
    for difference in additional:
        values=_unique(difference["group_a"]+difference["group_b"])
        focal_tokens=_tokens(comparisons[0] if comparisons else a["focal_variable"]+" "+b["focal_variable"])
        values=[x for x in values if not (_tokens(x)&focal_tokens)]
        if values:
            joined=values[0] if len(values)==1 else ", ".join(values[:-1])+f" and {values[-1]}"
            alternatives.append({"variables":values,"hypothesis":f"The observed group difference may partly reflect {joined} rather than the named focal variable alone.","interpretation":"potential_alternative_attribution"})
    unresolved=[]
    if not any(x.get("timepoint") for x in (a,b)):unresolved.append("group-specific timepoint was not recoverable")
    if marker_like and not any("viab" in x.casefold() for x in _strings(experiment)):unresolved.append("viability gating was not recoverable")
    confidence="HIGH" if material and any(len(x)>1 for x in (a["positive_conditions"],b["positive_conditions"])) else "MODERATE"
    return [{"claim_id":claim.get("claim_id"),"comparison_id":f'{claim.get("claim_id","C")}-{experiment.get("experiment_id","EXP")}-F{fi}',"comparison_text":comparisons[0] if comparisons else f'{a["label"]} versus {b["label"]}',"group_a":a,"group_b":b,"shared_variables":shared,"differing_variables":differing,"intended_experimental_variables":intended,"additional_co_defining_variables":additional,"unresolved_variables":unresolved,"contrast_class":contrast_class,"attribution_scope":attribution,"potential_alternative_attributions":alternatives,"evidence_provenance":[{"artifact":"experiments.json","experiment_id":experiment.get("experiment_id"),"factor":next(iter(_strings(factor.get("factor"))),"")},{"artifact":"paper_evidence.json","evidence":"operational group definitions and linked methods"}],"confidence":confidence}]


def enrich_claims_with_contrasts(claims_package, experiments, evidence=None, experimental_context=None):
    package=dict(claims_package); enriched=[]; all_contrasts=[]
    for claim in claims_package.get("claims",[]):
        item=dict(claim); contrasts=decompose_claim_contrasts(item,experiments,evidence,experimental_context)
        item["experimental_contrasts"]=contrasts; enriched.append(item);all_contrasts.extend(contrasts)
    package["schema_version"]="1.2";package["claims"]=enriched;package["experimental_contrasts"]=all_contrasts
    return package


def main():
    import argparse,json
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claims",required=True);parser.add_argument("--experiments",required=True);parser.add_argument("--evidence");parser.add_argument("--experimental-context");parser.add_argument("--output",required=True)
    args=parser.parse_args();load=lambda p:json.loads(Path(p).read_text()) if p else {}
    result=enrich_claims_with_contrasts(load(args.claims),load(args.experiments).get("experiments",[]),load(args.evidence),load(args.experimental_context))
    Path(args.output).write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")


if __name__=="__main__":main()
