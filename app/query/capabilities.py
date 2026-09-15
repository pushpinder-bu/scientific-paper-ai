"""Derive per-paper query capabilities and assess whether a question is answerable."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re


CAPABILITY_PATTERNS = {
    "gene_expression": ("rna sequencing","rna-seq","rna_seq","scrna","snrna","transcriptom","gene expression","expression matrix","qpcr","qrt-pcr","rt-pcr","microarray"),
    "single_cell_expression": ("single cell rna","single-cell rna","single_cell_rna","scrna","single nucleus rna","single-nucleus rna","snrna"),
    "chromatin_accessibility": ("atac", "chromatin accessibility"),
    "chromatin_binding": ("cut and run","cut&run","cut_and_run","chip-seq","chip seq"),
    "proteomics": ("proteom","mass spectrom"),
    "imaging": ("imaging","microscopy","radiograph","ultrasound","fucci","electron microscopy","histology"),
    "flow_cytometry": ("flow cytometry","facs"),
    "clinical_outcomes": ("pleurodesis","clinical outcome","mortality","survival","adverse event","hospital","drainage","safety"),
    "patient_reported_outcomes": ("quality of life","eortc","eq-5d","questionnaire","visual analogue","symptom"),
    "survival_or_time_to_event": ("survival","time-to-event","hazard ratio","mortality","pleurodesis"),
}

# Measurement capabilities are intentionally defined from assay/readout
# classes, never from paper names or biological-topic mentions.
MEASUREMENT_CAPABILITY_PATTERNS = {
    "gene_expression_measurement": CAPABILITY_PATTERNS["gene_expression"],
    "cell_population_quantification": ("flow cytometry","facs","cytof","single cell rna","single-cell rna","single nucleus rna","single-nucleus rna","scrna","snrna","cell count","cell counting","cell proportion","cell composition","cell population","spatial cell quantification","cbc","differential count","quantitative immunofluorescence","quantitative ihc"),
    "protein_measurement": ("proteom","mass spectrom","western blot","immunoblot","elisa","protein abundance","protein level","quantitative immunofluorescence","flow cytometry"),
    "chromatin_accessibility_measurement": CAPABILITY_PATTERNS["chromatin_accessibility"],
    "survival_time_to_event_measurement": CAPABILITY_PATTERNS["survival_or_time_to_event"],
    "imaging_morphology_measurement": ("microscopy","imaging","histology","electron microscopy","tem","morphology","cell shape","cell size","structural phenotype"),
    "clinical_outcome_measurement": ("pleurodesis success","clinical outcome","adverse event","safety and utilization","treatment response","primary outcome","secondary outcome"),
    "patient_reported_outcome_measurement": CAPABILITY_PATTERNS["patient_reported_outcomes"],
    "fluid_quantification": ("fluid drainage quantification","drainage volume","fluid volume","drainage logs"),
    "differentiation_measurement": ("differentiation","lineage progression","cell state","cell identity","lineage marker","immunofluorescence","flow cytometry","single cell rna","single-cell rna","scrna","snrna"),
    "reprogramming_efficiency_measurement": ("reprogramming efficiency","colony count","colony formation","alkaline phosphatase staining"),
    "genetic_modification_measurement": ("cassette excision","vector excision","transgene excision","pcr","southern blot","genotyping"),
}

RESOLUTION_CAPABILITY_PATTERNS = {
    "targeted_gene_expression": ("qpcr","qrt-pcr","rt-pcr","targeted expression","marker expression","gene expression level"),
    "global_gene_expression_profiling": ("rna sequencing","rna-seq","rna seq","scrna","snrna","transcriptom","expression matrix","microarray"),
    "statistical_differential_analysis": ("differential expression","differentially expressed","deg table","deseq","edger","limma","fold change","adjusted p","fdr"),
}


def _flat(value):
    if isinstance(value,dict): return " ".join(_flat(x) for x in value.values())
    if isinstance(value,(list,tuple,set)): return " ".join(_flat(x) for x in value)
    return str(value or "")


def derive_capabilities(index, experiments=None, resources=None, analysis_results=None):
    experiments=experiments or []; resources=resources or []; analysis_results=analysis_results or []
    source=" ".join((_flat(index.get("assays")),_flat(experiments),_flat(resources))).casefold().replace("_"," ")
    capabilities={name:any(pattern in source for pattern in patterns) for name,patterns in {**CAPABILITY_PATTERNS,**MEASUREMENT_CAPABILITY_PATTERNS,**RESOLUTION_CAPABILITY_PATTERNS}.items()}
    readouts=[]
    for exp in experiments:
        for item in exp.get("readouts",[]) or []:
            if isinstance(item,dict):
                values=item.get("normalized_labels") or item.get("normalized_label") or item.get("raw_label") or []
                readouts.extend(values if isinstance(values,list) else [values])
            elif item: readouts.append(item)
    return {
        **capabilities,
        "assays":index.get("assays") or [],
        "readouts":list(dict.fromkeys(str(x) for x in readouts if x)),
        "public_data_suitable_for_analysis":bool(index.get("public_data_available")),
        "independent_analysis_results_indexed":bool(analysis_results) or bool(index.get("independent_analysis_available")),
    }


def capabilities_for_backend(backend):
    """Return current capabilities, augmenting indexes from older schemas."""
    index=backend.get("paper_index",{})
    stored=index.get("query_capabilities") or {}
    derived=derive_capabilities(
        index,backend.get("experiments",{}).get("experiments",[]),
        backend.get("public_resources",{}).get("resources",[]),backend.get("analysis_results",[]))
    # Persisted indexes may predate measurement capabilities.  Boolean support
    # is additive; current assay/readout derivation must not be skipped merely
    # because an older query_capabilities object exists.
    merged={**stored,**derived}
    for name,value in stored.items():
        if isinstance(value,bool): merged[name]=value or bool(derived.get(name))
    return merged


def perturbation_present(backend,requested):
    """Check a requested perturbation inside evidence, excluding paper identity."""
    if not requested:return True
    source=_flat([
        backend.get("paper_index",{}).get("perturbations"),
        backend.get("paper_index",{}).get("comparisons"),
        backend.get("experiments",{}).get("experiments",[]),
        backend.get("scientific_claims",{}).get("claims",[]),
    ]).casefold().replace("_"," ")
    request=requested.casefold().replace("_"," ")
    tokens=[x for x in re.findall(r"[a-z0-9]+",request) if x not in {"mediated"}]
    entity=next((x for x in tokens if x not in {"loss","knockout","deletion","deficiency","excision"}),None)
    if entity and not re.search(rf"\b{re.escape(entity)}\b",source):return False
    if any(x in tokens for x in {"loss","knockout","deletion","deficiency"}):
        return bool(re.search(r"\b(loss|knockout|deleted|deletion|deficien|crispr)\b|-/ -|−/−",source))
    if "excision" in tokens:return "excision" in source and (not entity or entity in source)
    return all(re.search(rf"\b{re.escape(x)}\b",source) for x in tokens)


@dataclass
class Answerability:
    status: str
    reason: str
    paper_scope: list[str]
    required_capabilities: list[str] = field(default_factory=list)
    available_evidence: dict = field(default_factory=dict)
    compatible_evidence_records: int = 0
    constraint_checks: dict = field(default_factory=dict)

    def to_dict(self): return asdict(self)


def assess_answerability(intent, scoped_backends):
    paper_ids=[x.get("paper_id") for x in scoped_backends]
    required=list(dict.fromkeys(intent.required_capabilities or intent.requested_assays_or_modalities))
    if not scoped_backends:
        return Answerability("NOT_ANSWERABLE","No paper remains after intersecting the question scope with the UI-selected papers.",[],required,{})
    perturbation_matches=[x for x in scoped_backends if perturbation_present(x,intent.requested_perturbation)]
    if intent.requested_perturbation and not perturbation_matches:
        scope=", ".join(paper_ids)
        result=Answerability("NOT_ANSWERABLE",f"The indexed {scope} evidence does not contain the requested {intent.requested_perturbation} perturbation.",paper_ids,required,{x.get("paper_id"):capabilities_for_backend(x) for x in scoped_backends})
        result.constraint_checks["perturbation_present_in_scope"]=False
        return result
    available={}
    compatible=[]
    deposited_only=[]
    for backend in scoped_backends:
        cap=capabilities_for_backend(backend)
        available[backend.get("paper_id")]=cap
        if not required or all(cap.get(name,False) for name in required): compatible.append(backend.get("paper_id"))
        if required and all(cap.get(name,False) for name in required) and cap.get("public_data_suitable_for_analysis") and not cap.get("independent_analysis_results_indexed"):
            deposited_only.append(backend.get("paper_id"))
    if required and not compatible:
        label=" or ".join(x.replace("_"," ") for x in required)
        scope=", ".join(paper_ids)
        return Answerability("NOT_ANSWERABLE",f"Selected paper{'s' if len(paper_ids)>1 else ''} {scope} contain{'s' if len(paper_ids)==1 else ''} no indexed capability for {label}.",paper_ids,required,available)
    if intent.entity_type=="gene" and intent.requested_measurement=="expression" and intent.measurement_scope=="global_profiling":
        global_papers=[pid for pid in compatible if available[pid].get("global_gene_expression_profiling")]
        targeted_papers=[pid for pid in compatible if available[pid].get("targeted_gene_expression")]
        if not global_papers and targeted_papers:
            return Answerability("PARTIALLY_ANSWERABLE","The indexed evidence contains targeted expression measurements for selected genes, but no genome-wide expression profiling; targeted markers cannot be interpreted as an unrestricted differential-expression result.",paper_ids,required,available)
        if not global_papers:
            return Answerability("NOT_ANSWERABLE","No indexed genome-wide gene-expression profiling can support the requested unrestricted result.",paper_ids,required,available)
        if intent.requested_operation=="differential_analysis" and not any(available[pid].get("statistical_differential_analysis") for pid in global_papers):
            has_data=any(available[pid].get("public_data_suitable_for_analysis") for pid in global_papers)
            status="REQUIRES_ADDITIONAL_ANALYSIS" if has_data else "PARTIALLY_ANSWERABLE"
            return Answerability(status,"Genome-wide expression profiling is indexed, but no explicit differential-expression result is indexed.",paper_ids,required,available)
    result_query=intent.query_type in {"data_result","comparative_measurement","ranking_comparative_measurement"} and bool(intent.requested_measurement or set(intent.requested_fields)&{"expression","direction","effect_size"})
    if result_query and deposited_only and len(deposited_only)==len(compatible):
        return Answerability("REQUIRES_ADDITIONAL_ANALYSIS","The required deposited data are indexed, but the requested result has not been calculated in the structured evidence.",paper_ids,required,available)
    # Paper-reported structured claims/experiments can directly answer result
    # questions.  Their compatibility is decided by the record-level gate;
    # absence of an independent result table does not make clinical or other
    # reported measurements partial by itself.
    if required and len(compatible)<len(paper_ids):
        return Answerability("PARTIALLY_ANSWERABLE",f"Only {', '.join(compatible)} contain the requested evidence modality.",paper_ids,required,available)
    return Answerability("ANSWERABLE","The selected structured evidence contains the requested evidence type.",paper_ids,required,available)


def available_evidence_labels(capability):
    labels=[]
    labels.extend(capability.get("assays") or [])
    labels.extend(capability.get("readouts") or [])
    return list(dict.fromkeys(str(x) for x in labels if x))


def measurement_capabilities_for_record(record):
    """Infer measurement support from this record's own assays/readouts."""
    source=_flat([record.get("assays"),record.get("readouts")]).casefold().replace("_"," ")
    if record.get("record_type")=="analysis_result": source+=" "+_flat(record.get("analysis_result")).casefold().replace("_"," ")
    return {name:any(pattern in source for pattern in patterns) for name,patterns in {**MEASUREMENT_CAPABILITY_PATTERNS,**RESOLUTION_CAPABILITY_PATTERNS}.items()}


def record_is_answer_compatible(intent,record):
    required=intent.required_capabilities or []
    if required:
        # A paper summary is useful for scope discovery, but is not itself a
        # result-bearing evidence record for a requested measurement.
        if record.get("record_type") in {"paper","method","limitation","resource"}: return False
        capabilities=measurement_capabilities_for_record(record)
        if not all(capabilities.get(name,False) for name in required): return False
    if intent.requested_comparison and intent.query_type in {"data_result","comparative_measurement","ranking_comparative_measurement"}:
        comparison_tokens={x for x in re.findall(r"[a-z0-9]+",intent.requested_comparison.casefold()) if len(x)>2 and x not in {"versus","control"}}
        record_comparison=_flat([record.get("comparisons"),record.get("groups")]).casefold()
        if comparison_tokens and not comparison_tokens & set(re.findall(r"[a-z0-9]+",record_comparison)): return False
    target=(intent.target_entity or "").casefold().strip()
    generic={"","gene","protein","chromatin region","participant","cell","cell type","immune cell population","clinical outcome","fluid"}
    if target not in generic and intent.query_type in {"data_result","comparative_measurement","ranking_comparative_measurement"}:
        normalized_target=re.sub(r"[^a-z0-9]+"," ",target)
        target_tokens={x for x in normalized_target.split() if len(x)>2 and x not in {"successful","abundance"}}
        record_text=_flat([record.get("title"),record.get("purpose"),record.get("readouts"),record.get("supporting_evidence"),record.get("analysis_result")]).casefold()
        if target_tokens and not target_tokens.issubset(set(re.findall(r"[a-z0-9]+",record_text))): return False
    return True


def finalize_answerability(intent,answerability,records):
    """Apply the record-level compatibility gate after candidate retrieval."""
    answerability.compatible_evidence_records=len(records)
    if answerability.status in {"NOT_ANSWERABLE","REQUIRES_ADDITIONAL_ANALYSIS"}: return answerability
    if not records:
        if intent.required_capabilities or intent.requested_measurement:
            capability=(intent.required_capabilities or ["compatible measurement"])[0].replace("_"," ")
            public=any(x.get("public_data_suitable_for_analysis") for x in answerability.available_evidence.values())
            answerability.status="REQUIRES_ADDITIONAL_ANALYSIS" if public else "NOT_ANSWERABLE"
            answerability.reason=f"No indexed evidence record contains a measurement of {intent.target_entity or intent.entity_type or 'the requested entity'} compatible with {capability}."
        elif intent.query_type=="external_literature":
            # A literature-relationship question ("what papers published
            # after my study support this claim") failing to retrieve
            # anything usually means literature retrieval genuinely
            # retained no qualifying external source for the claim(s) in
            # scope -- not that the wrong keywords were used, which is what
            # the generic message below implies. Name the actual
            # direction/relation that was requested so the reason is
            # specific rather than sounding like a keyword-matching miss.
            direction={"subsequent":"published after this study","historical":"published before this study"}.get(intent.literature_direction,"")
            relation={"supporting":"supporting","contrasting":"contrasting"}.get(intent.literature_relation,"")
            qualifier=" ".join(x for x in (relation,direction) if x)
            answerability.status="NOT_ANSWERABLE"
            answerability.reason=f"No external literature evidence{(' '+qualifier) if qualifier else ''} was retained for the claim(s) in scope during literature retrieval."
        else:
            # assess_answerability's generic "ANSWERABLE" default (used
            # whenever the question implies no specific capability or
            # measurement) is set *before* real keyword/entity retrieval
            # runs. If that retrieval then comes back with nothing, leaving
            # the earlier ANSWERABLE status stand produces a real, reported
            # bug: an "ANSWERABLE" badge sitting above an answer that says
            # no evidence was found -- e.g. a question naming a gene this
            # library's selected papers simply never discuss.
            answerability.status="NOT_ANSWERABLE"
            answerability.reason="No indexed evidence matched this question within the currently selected paper scope."
    return answerability
