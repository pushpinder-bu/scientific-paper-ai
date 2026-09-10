"""Paper-wide completeness resolution and conservative evidence-layer grouping."""
from __future__ import annotations

import re

REPORTING_STATUSES={"EXPLICITLY_REPORTED","PARTIALLY_REPORTED","REPORTED_FOR_SOME_ASSAYS_ONLY","NOT_RECOVERED_FROM_AVAILABLE_TEXT","NOT_REPORTED"}


def resolve_reporting_status(full_text, experiments=None):
    """Reconcile reader-facing reproducibility facts across the complete paper text."""
    text=full_text or "";experiments=experiments or []
    counts=[]
    for match in re.finditer(r"(\d+)\s+(?:non[- ]EL|control)[\s\S]{0,120}?(\d+)\s+EL\s+(?:iPSC\s+)?(?:cell\s+)?lines?",text,re.I):
        if max(int(match.group(1)),int(match.group(2)))>50:continue
        window=text[max(0,match.start()-180):match.end()+180]
        assay="calcium imaging" if re.search(r"calcium",window,re.I) else "MitoTracker" if re.search(r"MitoTracker",window,re.I) else "reported assay"
        record={"non_el_lines":int(match.group(1)),"el_lines":int(match.group(2)),"assay":assay,"source_section":"figure legend"}
        if record not in counts:counts.append(record)
    experiment_count=max(len(experiments),len(set(re.findall(r"\b(?:calcium|mitotracker|seahorse|RNA-seq|imaging|flow cytometry)\b",text,re.I))))
    if counts:
        sample_status="REPORTED_FOR_SOME_ASSAYS_ONLY" if experiment_count>len({x['assay'] for x in counts}) else "EXPLICITLY_REPORTED"
    else:sample_status="NOT_RECOVERED_FROM_AVAILABLE_TEXT" if text.strip() else "NOT_REPORTED"
    availability=re.search(r"Data and materials availability\s*:\s*([^\n]+(?:\n(?!\s*\n)[^\n]+)?)",text,re.I)
    availability_text=re.sub(r"\s+"," ",availability.group(1)).strip() if availability else ""
    availability_status="EXPLICITLY_REPORTED" if availability_text else ("NOT_RECOVERED_FROM_AVAILABLE_TEXT" if text.strip() else "NOT_REPORTED")
    return {"schema_version":"1.0","sample_size":{"status":sample_status,"assay_counts":counts},"data_availability":{"status":availability_status,"statement":availability_text},"code_availability":{"status":"EXPLICITLY_REPORTED" if re.search(r"code availability\s*:",text,re.I) else "NOT_RECOVERED_FROM_AVAILABLE_TEXT"}}


def reconcile_reader_facing_uncertainty(text,completeness):
    """Prevent local extraction gaps from becoming paper-wide absence claims."""
    result=text or ""
    if completeness.get("sample_size",{}).get("assay_counts"):
        result=re.sub(r"donor/line counts,\s*independent differentiations", "donor/line counts for every assay and independent differentiations",result,flags=re.I)
    if completeness.get("data_availability",{}).get("status")=="EXPLICITLY_REPORTED":
        result=re.sub(r"code/data (?:availability|access)", "code availability and repository-level access details",result,flags=re.I)
        result=re.sub(r"data availability (?:is |was )?(?:not specified|not stated|not provided)", "repository-level data access details were not recovered",result,flags=re.I)
    return result


def evidence_dimensions(item):
    text=" ".join(str(item.get(k,"")) for k in ("evidence_type","experiment","result","source")).casefold()
    modality="transcriptomic" if re.search(r"rna-seq|transcript",text) else "functional_imaging" if re.search(r"calcium|gcamp|functional imaging",text) else "metabolic" if re.search(r"mitotracker|seahorse|bioenerget",text) else "genetic" if re.search(r"knockout|knockdown|genetic",text) else "protein" if re.search(r"protein|western|elisa",text) else "other"
    perturbation="perturbed" if re.search(r"thapsigargin|treat|stress|knock|rescue",text) else "baseline"
    readout="expression" if modality=="transcriptomic" else "calcium_dynamics" if modality=="functional_imaging" else "mitochondrial_function" if modality=="metabolic" else modality
    experiment=re.sub(r"\([^)]*\)|\b(?:baseline|bulk|rna-seq|of|vs|and|the)\b"," ",str(item.get("experiment") or item.get("source") or "").casefold())
    experiment=re.sub(r"\W+"," ",experiment).strip()
    return {"experiment":experiment,"modality":modality,"biological_level":"molecular" if modality in {"transcriptomic","protein"} else "cellular_function","perturbation_status":perturbation,"readout_type":readout}


def evidence_layers(items):
    layers=[];seen=set()
    for item in items:
        dimensions=evidence_dimensions(item)
        key=(dimensions["experiment"],dimensions["modality"],dimensions["perturbation_status"],dimensions["readout_type"])
        if key in seen:continue
        seen.add(key);layers.append({"item":item,"dimensions":dimensions})
    return layers


def are_orthogonal(first,second):
    a=evidence_dimensions(first);b=evidence_dimensions(second)
    if a["modality"]==b["modality"] and a["perturbation_status"]==b["perturbation_status"]:return False
    return (a["modality"],a["readout_type"])!=(b["modality"],b["readout_type"])
