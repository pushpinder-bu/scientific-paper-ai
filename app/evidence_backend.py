"""Materialize standalone context and experiment packages from paper evidence."""
import argparse, json
from pathlib import Path
from .query_normalization import (
    deduplicate_experiment_entities, deduplicate_labeled_entities, normalized_labels,
    upgrade_labeled_values,
)

def labeled(raw): return {"raw_label":raw,"normalized_labels":[raw] if raw else []}
def _looks_like_platform(value):
    text=" ".join(normalized_labels(value)+[str((value or {}).get("raw_label", "")) if isinstance(value,dict) else str(value or "")]).lower()
    return any(term in text for term in ("vector", "construct", "cassette", "transgene", "allele", "plasmid", "reporter"))
def distinguish_model_and_platform(record):
    """Upgrade the ambiguous legacy model field without discarding it."""
    item=dict(record); legacy=item.get("experimental_model") or labeled(None)
    biological=item.get("biological_model_or_system")
    platform=item.get("experimental_platform_or_construct")
    if not biological and not platform:
        if _looks_like_platform(legacy):
            platform=legacy
            cell_types=[x for value in item.get("cell_types",[]) for x in normalized_labels(value)]
            species=[x for value in item.get("species",[]) for x in normalized_labels(value)]
            protocols=[x for value in item.get("protocols",[]) for x in normalized_labels(value)]
            labels=list(dict.fromkeys([*species, *cell_types, *protocols[:1]]))
            biological={"raw_label":item.get("name"),"normalized_labels":labels}
        else:
            biological=legacy; platform=labeled(None)
    item["biological_model_or_system"]=biological or labeled(None)
    item["experimental_platform_or_construct"]=platform or labeled(None)
    return item
def words(text):
    import re
    return {x for x in re.findall(r"[a-z0-9]+",(text or "").lower()) if len(x)>4}
def migrate_legacy(evidence):
    """Loss-minimized migration for valid pre-v5 evidence; no new facts inferred."""
    models=evidence.get("study_models",[]); basic=evidence.get("basic_science",{})
    populations=list(dict.fromkeys(x.get("species_or_population") for x in models if x.get("species_or_population")))
    species=[{"raw_label":x,"normalized_labels":[x],"source_evidence":["paper_evidence.study_models"],"uncertainty":None,"name":x,"strain":None,"sex":None,"age":None} for x in populations]
    context={"schema_version":"2.0","species":species,"cell_types":[],"tissues":[],"experimental_models":[{"model_id":f"M{i:03d}","name":x.get("model"),"raw_label":x.get("model"),"normalized_labels":[x.get("model")],"model_type":None,"species":x.get("species_or_population"),"cell_type":None,"tissue":None,"description":x.get("role"),"source_evidence":["paper_evidence.study_models"],"uncertainty":None} for i,x in enumerate(models,1)],"protocols":[],"experimental_factors":[],"perturbations":[],"controls":[],"timepoints":[],"assays":[{"assay_id":f"A{i:03d}","name":x,"raw_label":x,"normalized_labels":[x],"modality":None,"purpose":None,"associated_factor_ids":[],"associated_models":[],"source_evidence":["paper_evidence.basic_science.major_assays"],"uncertainty":None} for i,x in enumerate(basic.get("major_assays",[]),1)],"replicate_structure":[]}
    experiments=[]
    for i,description in enumerate(evidence.get("experimental_design",[]),1):
        assays=[labeled(x) for x in basic.get("major_assays",[]) if any(t in description.lower() for t in x.lower().replace("+"," ").split() if len(t)>4)]
        related=[f"C{j:03d}" for j,f in enumerate(evidence.get("major_findings",[]),1) if len(words(description)&words(f.get("finding")))>=2]
        perturbations=[{"name":labeled(x),"target":None,"type":None,"dose":None,"duration":None,"start_time":None,"end_time":None} for x in basic.get("perturbations",[]) if words(x)&words(description)]
        experiments.append({"experiment_id":f"EXP{i:03d}","name":description.split(";")[0][:120],"scientific_purpose":description,"associated_claim_ids":related,"species":species,"tissues":[],"cell_types":[],"experimental_model":labeled(None),"protocols":[],"experimental_factors":[],"perturbations":perturbations,"controls":[],"timepoints":[],"assays":assays,"readouts":[],"biological_replicates":None,"technical_replicates":None,"unit_of_inference":None,"figure_panels":[],"statistics":[],"public_resources":[],"source_evidence":["paper_evidence.experimental_design"],"uncertainties":["Migrated from a valid legacy evidence record; omitted fields were not inferred."]})
    return context,experiments

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--evidence",required=True); p.add_argument("--paper-id",required=True); p.add_argument("--context-output",required=True); p.add_argument("--experiments-output",required=True); a=p.parse_args()
    raw=json.loads(Path(a.evidence).read_text()); evidence=raw.get("evidence",raw)
    context, records=(evidence.get("experimental_context"),evidence.get("experiments"))
    if not isinstance(context,dict) or not isinstance(records,list): context,records=migrate_legacy(evidence)
    context=upgrade_labeled_values(context)
    for field in ("species","cell_types","tissues","protocols","perturbations","controls","timepoints","assays"):
        context[field]=deduplicate_labeled_entities(context.get(field,[]))
    records=[deduplicate_experiment_entities(distinguish_model_and_platform(x)) for x in records]
    experiments=upgrade_labeled_values({"schema_version":"2.1","paper_id":a.paper_id,"experiments":records})
    for path,data in ((a.context_output,context),(a.experiments_output,experiments)):
        out=Path(path); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    print(f"Materialized {len(experiments['experiments'])} experiments for {a.paper_id}")
if __name__=="__main__": main()
