"""Paper-index generation and automatic local library discovery."""
from __future__ import annotations
import json
from pathlib import Path

from app.query_normalization import normalized_labels
from app.query.capabilities import derive_capabilities
from app.query.identity import author_surname,canonical_id,display_name,publication_aliases

INDEX_SCHEMA_VERSION = "2.0"
LIST_FIELDS = (
    "species", "biological_models_or_systems", "cell_types", "tissues", "assays",
    "experimental_factors", "comparisons", "perturbations",
)

def load_json(path, default=None):
    path=Path(path)
    if not path.is_file(): return {} if default is None else default
    try: return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError,OSError): return {} if default is None else default

def evidence_payload(raw): return raw.get("evidence",raw) if isinstance(raw,dict) else {}
def unique(values):
    result=[]; seen=set()
    for value in values:
        value=str(value).strip()
        if value and value.casefold() not in seen: seen.add(value.casefold()); result.append(value)
    return result
def labels(items):
    result=unique(x for item in items or [] for x in normalized_labels(item))
    folded={x.casefold() for x in result}
    aliases={"homo sapiens":"human","mus musculus":"mouse","rattus norvegicus":"rat"}
    return [x for x in result if not any(x.casefold()==common and formal in folded for formal,common in aliases.items())]

def resource_class(resource):
    if resource.get("resource_class"): return resource["resource_class"]
    kind=resource.get("resource_type")
    if kind in {"omics_data","processed_object","raw_data","metadata","source_data","image_data"}: return "data_repository"
    if kind=="analysis_code": return "code_repository"
    if kind=="protocol": return "protocol_resource"
    return "other_external_resource"

def generate_paper_index(paper_dir, output=None):
    paper_dir=Path(paper_dir); paper_id=paper_dir.name
    evidence=evidence_payload(load_json(paper_dir/"paper_evidence.json"))
    metadata=evidence.get("paper_metadata") or {}
    context=load_json(paper_dir/"experimental_context.json")
    experiments=load_json(paper_dir/"experiments.json").get("experiments",[])
    claims=load_json(paper_dir/"scientific_claims.json").get("claims",[])
    readiness=load_json(paper_dir/"query_readiness.json")
    findings=load_json(paper_dir/"paper_finding_evidence_map.json").get("findings",[])
    claim_context=load_json(paper_dir/"claim_context.json")
    resources_doc=load_json(paper_dir/"public_data"/"public_resources.json")
    if not resources_doc: resources_doc=load_json(paper_dir/"omics"/"public_resources.json")
    resources=resources_doc.get("resources",[])
    entities_doc=load_json(paper_dir/"entities.json")
    entity_vocabulary={}
    for entity in entities_doc.get("entities",[]) or []:
        entity_type=entity.get("entity_type") or "other_molecular_entity"
        for name in [entity.get("canonical_symbol")]+list(entity.get("aliases") or []):
            if name and name not in entity_vocabulary: entity_vocabulary[name]=entity_type
    models=unique(x for exp in experiments for x in normalized_labels(exp.get("biological_model_or_system") or exp.get("experimental_model")))
    factors=unique(x for exp in experiments for factor in exp.get("experimental_factors",[]) for x in normalized_labels(factor.get("factor")))
    comparisons=unique(x for exp in experiments for factor in exp.get("experimental_factors",[]) for x in factor.get("comparisons",[]))
    perturbations=unique(x for exp in experiments for item in exp.get("perturbations",[]) for x in normalized_labels(item.get("name",item)))
    statuses={str(f.get("independent_validation_result") or "").upper().replace("_"," ") for f in findings}
    independent=any(x and x not in {"NOT TESTED","NOT REQUESTED"} for x in statuses)
    if not independent:
        for path in paper_dir.rglob("*validation*.json"):
            if any(x in path.name.lower() for x in ("plan","config","inventory","manifest")): continue
            candidate=load_json(path)
            if isinstance(candidate,dict) and any(k in candidate for k in ("analyses_performed","observed_results","agreement_with_claim","inferential_testing_performed","validation_result")):
                independent=True; break
    classes={resource_class(x) for x in resources}
    authors=metadata.get("authors") or []
    first_author=author_surname(authors[0]) if authors else None
    source_filename=metadata.get("source_filename")
    if not source_filename:
        candidate=paper_dir.parents[1]/"data"/f"{paper_id}.pdf" if len(paper_dir.parents)>1 else None
        if candidate and candidate.is_file():source_filename=candidate.name
    publication={
        "title":metadata.get("title"),"authors":authors,"first_author":first_author,
        "corresponding_authors":metadata.get("corresponding_authors") or [],
        "journal":metadata.get("journal"),"year":metadata.get("year"),
        "doi":metadata.get("doi"),"pmid":metadata.get("pmid"),"pmcid":metadata.get("pmcid"),
        "publication_type":metadata.get("publication_type") or metadata.get("paper_type"),
    }
    publication["canonical_id"]=canonical_id(publication)
    publication["display_name"]=display_name(publication)
    publication["source_filename"]=source_filename
    publication["aliases"]=publication_aliases(publication,paper_id,source_filename)
    index={
        "schema_version":INDEX_SCHEMA_VERSION,"paper_id":paper_id,
        **publication,
        "paper_type":metadata.get("paper_type"),"analysis_policy":readiness.get("analysis_policy"),
        "query_ready":readiness.get("ready_for_query") if readiness else None,
        "species":labels(context.get("species")) or labels([y for x in experiments for y in x.get("species",[])]),
        "biological_models_or_systems":models,
        "cell_types":labels(context.get("cell_types")) or labels([y for x in experiments for y in x.get("cell_types",[])]),
        "tissues":labels(context.get("tissues")) or labels([y for x in experiments for y in x.get("tissues",[])]),
        "assays":labels(context.get("assays")) or labels([y for x in experiments for y in x.get("assays",[])]),
        "experimental_factors":factors,"comparisons":comparisons,"perturbations":perturbations,
        "claim_count":len(claims),"experiment_count":len(experiments),
        "public_data_available":"data_repository" in classes,
        "public_code_available":"code_repository" in classes,
        "independent_analysis_available":independent,
        "external_literature_evidence_available":any((c.get("current_context") or {}).get("all_sources") for c in claim_context.get("claims",[]) or []),
    }
    index["query_capabilities"]=derive_capabilities(index,experiments,resources,[{}] if independent else [])
    # Aggregated {name: entity_type} from this paper's entities.json (see
    # app/entity_index.py), name-cased as canonicalized there. Lets QUERY's
    # intent parser recognize a question about a known entity regardless of
    # the user's own casing or sentence phrasing -- see
    # app.query.intent._match_known_entity.
    index["entity_vocabulary"]=entity_vocabulary
    if output:
        output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(index,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return index

def discover_library(outputs_root="outputs", auto_index=True):
    """Discover every BUILD paper under *outputs_root*.

    A directory is considered a paper when it contains ``paper_evidence.json``.
    By default a missing ``paper_index.json`` is generated on discovery, so a
    newly built paper appears in QUERY without maintaining a separate paper
    allow-list or remembering an additional indexing command.
    """
    root=Path(outputs_root); records=[]
    if not root.is_dir(): return []
    if auto_index:
        for evidence_path in sorted(root.glob("*/paper_evidence.json")):
            index_path=evidence_path.parent/"paper_index.json"
            if not index_path.is_file():
                generate_paper_index(evidence_path.parent,index_path)
    for path in sorted(root.glob("*/paper_index.json")):
        item=load_json(path)
        if item:
            item["paper_dir"]=str(path.parent.resolve()); item["index_path"]=str(path.resolve())
            for field in LIST_FIELDS: item[field]=item.get(field) or []
            records.append(item)
    return records

def load_paper_backend(index_or_dir):
    paper_dir=Path(index_or_dir.get("paper_dir")) if isinstance(index_or_dir,dict) else Path(index_or_dir)
    result={"paper_dir":str(paper_dir),"paper_id":paper_dir.name}
    for name in ("paper_index","paper_evidence","scientific_claims","experimental_context","experiments","paper_finding_evidence_map","query_readiness","entities","claim_context"):
        result[name]=load_json(paper_dir/f"{name}.json")
    result["public_resources"]=load_json(paper_dir/"public_data"/"public_resources.json") or load_json(paper_dir/"omics"/"public_resources.json")
    analysis_results=[]
    for path in paper_dir.rglob("*validation*.json"):
        lowered=path.name.casefold()
        if any(x in lowered for x in ("plan","config","inventory","manifest")): continue
        value=load_json(path)
        if isinstance(value,dict) and any(k in value for k in ("analyses_performed","observed_results","agreement_with_claim","validation_result","results")):
            analysis_results.append({"path":str(path.resolve()),"data":value})
    result["analysis_results"]=analysis_results
    return result
