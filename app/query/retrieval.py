"""Deterministic structured retrieval without a vector database."""
from __future__ import annotations
import json,math,re
from .filters import apply_filters
from .library import evidence_payload, resource_class, unique
from .capabilities import CAPABILITY_PATTERNS,record_is_answer_compatible
from app.query_normalization import normalized_labels

# A source is retained as one non-duplicated external_evidence record per
# (claim, source) pair below only if it clears the same relevance bar the
# BUILD-side literature report (app/report_generator.py's
# literature_narrative) already applies -- so a claim's "supported by
# subsequent literature" answer through QUERY matches what the generated
# report says, rather than exposing raw, unfiltered retrieval noise
# (mention-only/unclear sources) that the report deliberately excludes.
_EXTERNAL_EVIDENCE_REVIEW_SUBTYPES={"REVIEW","SYSTEMATIC_REVIEW","META_ANALYSIS","GUIDELINE_OR_CONSENSUS"}

def _source_identity(source):
    return source.get("doi") or source.get("pmid") or re.sub(r"[^a-z0-9]+"," ",(source.get("title") or "").casefold()).strip()

def _citation_label(source):
    authors=source.get("authors") or []; year=source.get("year") or "n.d."
    if not authors: return f"{source.get('journal') or 'Unknown source'} ({year})"
    first=str(authors[0]); parts=first.replace(","," ").split()
    surname=(parts[0] if len(parts)>1 and parts[-1].isupper() and len(parts[-1])<=3 else (parts[-1] if parts else first))
    return f"{surname} et al. ({year})" if len(authors)>1 else f"{surname} ({year})"

STOP={"which","what","where","when","were","with","that","this","from","have","used","show","each","papers","paper","studies","study","selected","across","major","main","the","and","for","are","does",
      # Generic quantifier/category filler: no topical content on their
      # own ("what are different cell TYPES in brain" should be judged
      # on "cell" and "brain", not "different"/"types"), but formal
      # scientific prose rarely spells them out, so a naive
      # document-frequency count sees them as *rare* across the corpus
      # (misread as highly specific) even though they carry no meaning.
      "different","types","type","kind","kinds","various","numerous","multiple","other","others","certain",
      # Same class of bug as above, caught live: "what are the applications
      # of STEMCCA" matched a completely unrelated paper's limitation
      # record purely because it happened to contain the sentence "Limits
      # standalone applications..." -- "applications"/"uses" are generic
      # meta-words about what something is *used for*, not topical content,
      # and (like "types"/"kind") are rare enough in this small library's
      # prose to be misread by document-frequency as highly specific.
      "applications","application","uses","use","usage","utility",
      # Same class of bug again, caught live: "other publications that
      # TALK ABOUT STEMCCA" matched unrelated papers' limitation records
      # purely on the word "about" -- generic discourse verbs/prepositions
      # about *how a topic is being discussed*, not topical content.
      "about","talk","talks","discuss","discusses","mention","mentions","describe","describes","address","addresses","cover","covers",
      # A 115-word stress test of generic English words not yet in STOP
      # (discourse verbs, generic nouns, relational/connector words,
      # general adjectives) found 28 that clear the specificity floor and
      # pull in an unrelated paper's limitation/method/resource record --
      # the same failure class as "applications" and "about" above, just
      # unfound until tested systematically instead of one live bug report
      # at a time. Cross-checked: none of the 28 is the sole match for a
      # genuinely relevant claim/experiment/paper record anywhere in this
      # library either -- each shows up diffusely across many unrelated
      # papers' own claim/experiment/paper text too, confirming they carry
      # no real topical content here, not just in limitation/method text.
      "associate","background","case","complete","component","content","demonstrate",
      "details","example","final","further","information","known","later","link","normal",
      "observe","overview","possible","provide","relate","related","relevant","report",
      "standard","supplementary","term","unknown"}

def text(value):
    if value is None:return ""
    if isinstance(value,str):return value
    if isinstance(value,(list,tuple,set)):return " ".join(text(x) for x in value)
    if isinstance(value,dict):return " ".join(text(x) for x in value.values())
    return str(value)
def labels(items): return unique(x for item in items or [] for x in normalized_labels(item))
def tokens(value):
    normalized=re.sub(r"[_\-/]+"," ",text(value).lower())
    result={x for x in re.findall(r"[a-z0-9]+",normalized) if len(x)>2 and x not in STOP}
    if result & {"sequencing","seq"}: result.update({"sequencing","seq"})
    if result & {"scrna","snrna"}: result.update({"single","rna","sequencing","seq"})
    if "single" in result and result & {"sequencing","seq"}: result.update({"rna","scrna","snrna","nucleus"})
    return result

def _common(record,index):
    return {"paper_id":index.get("paper_id"),"canonical_id":index.get("canonical_id"),"paper_display_name":index.get("display_name") or index.get("paper_id"),"paper_title":index.get("title"),"year":index.get("year"),"journal":index.get("journal"),"paper_type":index.get("paper_type"),"query_ready":index.get("query_ready"),"independent_analysis_available":index.get("independent_analysis_available"),
            "query_capabilities":index.get("query_capabilities") or {},
            **{k:index.get(k,[]) for k in ("species","biological_models_or_systems","cell_types","tissues","assays","experimental_factors","comparisons","perturbations")},**record}

def records_from_backend(backend):
    index=backend.get("paper_index",{}); evidence=evidence_payload(backend.get("paper_evidence",{}))
    claims=backend.get("scientific_claims",{}).get("claims",[]); experiments=backend.get("experiments",{}).get("experiments",[]); experiment_by_id={x.get("experiment_id"):x for x in experiments}
    findings={x.get("finding_id"):x for x in backend.get("paper_finding_evidence_map",{}).get("findings",[])}
    graph=backend.get("query_readiness",{}).get("claim_experiment_graph",{})
    result=[]
    result.append(_common({"record_type":"paper","record_id":index.get("paper_id"),"title":index.get("title"),"content":text([index,evidence.get("scientific_objective"),evidence.get("quick_read")]),"public_data_available":index.get("public_data_available"),"public_code_available":index.get("public_code_available")},index))
    for claim in claims:
        cid=claim.get("claim_id"); finding=findings.get(cid,{})
        sources=unique(x.get("source") for x in claim.get("supporting_evidence",[]) if x.get("source"))
        linked_ids=graph.get("claim_to_experiments",{}).get(cid,finding.get("experiment_ids",[])); linked=[experiment_by_id[x] for x in linked_ids if x in experiment_by_id]
        contrasts=claim.get("experimental_contrasts",[])
        result.append(_common({"record_type":"claim","record_id":cid,"claim_id":cid,"title":claim.get("claim"),"content":text(claim),"importance":claim.get("claim_importance"),"evidence_strength":claim.get("evidence_strength"),"associated_experiments":linked_ids,"assays":labels([a for exp in linked for a in exp.get("assays",[])]),"experimental_factors":labels([f.get("factor") for exp in linked for f in exp.get("experimental_factors",[])]),"comparisons":unique(c for exp in linked for f in exp.get("experimental_factors",[]) for c in f.get("comparisons",[])),"experimental_contrasts":contrasts,"contrast_classes":unique(x.get("contrast_class") for x in contrasts),"attribution_scope":unique(y for x in contrasts for y in x.get("attribution_scope",[])),"potential_alternative_attributions":[y for x in contrasts for y in x.get("potential_alternative_attributions",[])],"perturbations":labels([p.get("name",p) for exp in linked for p in exp.get("perturbations",[])]),"figure_or_source":sources,"supporting_evidence":claim.get("supporting_evidence",[]),"alternative_interpretations":claim.get("alternative_interpretations",[]),"missing_evidence":claim.get("missing_evidence",[]),"independent_validation_status":finding.get("independent_validation_result") or finding.get("independent_validation_status"),"public_resources":claim.get("public_data",[])},index))
    for exp in experiments:
        factors=exp.get("experimental_factors",[])
        result.append(_common({"record_type":"experiment","record_id":exp.get("experiment_id"),"experiment_id":exp.get("experiment_id"),"title":exp.get("name"),"content":text(exp),"purpose":exp.get("scientific_purpose"),"model_system":normalized_labels(exp.get("biological_model_or_system") or exp.get("experimental_model")),"species":labels(exp.get("species")),"cell_types":labels(exp.get("cell_types")),"tissues":labels(exp.get("tissues")),"experimental_factors":labels([x.get("factor") for x in factors]),"groups":labels([g for x in factors for g in x.get("groups",[])]),"comparisons":unique(c for x in factors for c in x.get("comparisons",[])),"perturbations":labels([x.get("name",x) for x in exp.get("perturbations",[])]),"controls":labels(exp.get("controls")),"protocols":labels(exp.get("protocols")),"timepoints":labels(exp.get("timepoints")),"assays":labels(exp.get("assays")),"readouts":labels(exp.get("readouts")),"replicate_structure":{"biological":exp.get("biological_replicates"),"technical":exp.get("technical_replicates"),"unit_of_inference":exp.get("unit_of_inference")},"sample_size_or_sequencing_depth":exp.get("sample_size_or_sequencing_depth"),"figure_or_source":exp.get("figure_panels",[]),"associated_claims":graph.get("experiment_to_claims",{}).get(exp.get("experiment_id"),exp.get("associated_claim_ids",[])),"statistics":exp.get("statistics",[]),"public_resources":exp.get("public_resources",[])},index))
    limitations=evidence.get("limitations") or []
    if limitations: result.append(_common({"record_type":"limitation","record_id":"limitations","title":"Major limitations","content":text(limitations),"limitations":limitations},index))
    # Paper-level workflow_steps/controls/experimental_design (distinct
    # from any per-experiment controls/protocols above -- a paper can have
    # these even with no experiments.json at all, e.g. Kim_NatureComm) sat
    # entirely unindexed until now: no record type carried them, so a
    # methodology question about such a paper had nothing to find even
    # though paper_evidence.json plainly has the answer.
    methods=evidence.get("methods") or []
    workflow_steps=evidence.get("workflow_steps") or []
    paper_level_controls=evidence.get("controls") or []
    experimental_design=evidence.get("experimental_design") or []
    if methods or workflow_steps or paper_level_controls or experimental_design:
        result.append(_common({"record_type":"method","record_id":"methods","title":"Methods, workflow, and controls","content":text([methods,workflow_steps,paper_level_controls,experimental_design]),"methods":methods,"workflow_steps":workflow_steps,"paper_level_controls":paper_level_controls,"experimental_design":experimental_design},index))
    for resource in backend.get("public_resources",{}).get("resources",[]):
        # "content" is this record's free-text search surface -- every
        # other record type builds it from curated, record-specific fields
        # (a claim's own text, an experiment's own purpose/readouts), never
        # by dumping its whole raw source dict. A resource's raw dict is
        # the one exception: text(resource) serialized paper_text_evidence
        # verbatim -- a raw excerpt around wherever the resource was found
        # in the PDF, which routinely spans into adjacent, unrelated
        # reference-list text (journal names, other papers' titles). That
        # let a resource record (a bare GEO/Zenodo/GitHub link) register as
        # a keyword match for essentially any topic mentioned anywhere near
        # it in the references, unrelated to what the resource actually
        # is. paper_text_evidence is still on record["resource"] for
        # provenance/display; it just isn't part of what free-text search
        # matches against.
        result.append(_common({"record_type":"resource","record_id":resource.get("resource_id") or resource.get("identifier"),"title":f"{resource.get('repository','')} {resource.get('identifier','')}".strip(),"content":text([resource.get("repository"),resource.get("identifier"),resource.get("resource_type"),resource.get("url")]),"resource_class":resource_class(resource),"resource":resource},index))
    for number,item in enumerate(backend.get("analysis_results",[]),1):
        data=item.get("data",{})
        result.append(_common({"record_type":"analysis_result","record_id":f"analysis-{number}","title":data.get("claim_id") or data.get("validation_result") or "Independent analysis result","content":text(data),"analysis_result":data,"source_path":item.get("path"),"claim_id":data.get("claim_id")},index))
    for entity in backend.get("entities",{}).get("entities",[]):
        result.append(_common({"record_type":"entity","record_id":entity.get("entity_id"),"title":entity.get("canonical_symbol"),"content":text([entity.get("canonical_symbol"),entity.get("aliases"),entity.get("roles_summary")]),"canonical_symbol":entity.get("canonical_symbol"),"aliases":entity.get("aliases",[]),"entity_type":entity.get("entity_type"),"roles_summary":entity.get("roles_summary"),"mentions":entity.get("mentions",[])},index))
    # External literature evidence (app/literature_context.py, consumed on
    # the BUILD side by report_generator.literature_narrative) was
    # previously invisible to QUERY entirely -- claim_context.json was
    # never loaded into a backend or turned into a record, so a question
    # like "what papers published after my study support this claim" had
    # no record type to retrieve, even though the exact same data already
    # renders in the generated report's "Context Within the Field"
    # section. One record per (claim, retained source) pair closes that
    # gap and lets QUERY cite the same external papers the report does.
    for claim in backend.get("claim_context",{}).get("claims",[]) or []:
        claim_id=claim.get("claim_id"); claim_text=claim.get("claim_text") or ""
        seen=set()
        for source in (claim.get("current_context") or {}).get("all_sources",[]) or []:
            if source.get("evidence_level")=="FIELD_CONTEXT" and source.get("publication_subtype") not in _EXTERNAL_EVIDENCE_REVIEW_SUBTYPES: continue
            if source.get("relationship_class") in {"UNCLEAR","FIELD_CONTEXT"}: continue
            identity=_source_identity(source)
            if identity in seen: continue
            seen.add(identity)
            result.append(_common({
                "record_type":"external_evidence","record_id":f"{claim_id}::{identity or (source.get('title') or '')[:40]}",
                "claim_id":claim_id,"claim_text":claim_text,"associated_claims":[claim_id] if claim_id else [],
                "title":source.get("title"),"content":text([source.get("title"),source.get("relevant_excerpt_or_summary"),claim_text]),
                "authors":source.get("authors") or [],"year":source.get("year"),"journal":source.get("journal"),
                "doi":source.get("doi"),"pmid":source.get("pmid"),
                "temporal_relationship":source.get("temporal_relationship"),
                "relationship_class":source.get("relationship_class"),"evidence_level":source.get("evidence_level"),
                "relevant_excerpt_or_summary":source.get("relevant_excerpt_or_summary"),
                "retrieval_route":source.get("retrieval_route"),"citation_label":_citation_label(source),
            },index))
    return result

def searchable_records(backends): return [record for backend in backends for record in records_from_backend(backend)]

def _is_sample_size_question(q):
    if any(x in q for x in ("sample size","sequencing depth")): return True
    return any(x in q for x in ("how many","number of")) and any(x in q for x in ("sample","samples","cell","cells","nuclei","nucleus","replicate","replicates","sequenced","profiled","collected"))

def _intent_boost(question,record,intent=None):
    q=question.lower(); kind=record.get("record_type"); boost=0
    # A literature-supports/subsequent-evidence question ("what papers
    # published after my study support this claim") carries almost no
    # topical keyword overlap with a specific external source's title/
    # summary -- the question is about the RELATIONSHIP (subsequent,
    # supporting) rather than the claim's own scientific vocabulary. Score
    # external_evidence records on that relationship instead of keyword
    # overlap, the same way "limitation"/"public data" questions already
    # bypass keyword scoring above via field-aware boosts.
    if intent is not None and getattr(intent,"query_type",None)=="external_literature" and kind=="external_evidence":
        boost+=50
        relation=getattr(intent,"literature_relation",None)
        if relation=="supporting" and record.get("relationship_class") in {"DIRECT_SUPPORTING","RELATED_SUPPORTING"}: boost+=20
        if relation=="contrasting" and record.get("relationship_class") in {"DIRECT_CONTRASTING","RELATED_CONTRASTING"}: boost+=20
        if record.get("evidence_level")=="DIRECT_CLAIM_EVIDENCE": boost+=10
    if any(x in q for x in ("experiment","study design","experimental design")) and kind=="experiment": boost+=5
    if "claim" in q or "evidence support" in q or "what evidence" in q:
        if kind=="claim": boost+=5
    if "limitation" in q and kind=="limitation": boost+=10
    if any(x in q for x in ("publicly available","public data","reusable data")):
        if kind=="resource" and record.get("resource_class")=="data_repository": boost+=12
        if kind=="paper" and record.get("public_data_available"): boost+=8
    if "compare" in q and kind in {"paper","experiment"}: boost+=4
    if "perturbation" in q and kind=="experiment": boost+=4
    # Methodology questions ("what controls were used", "tell me the
    # workflow/protocol") name a field an experiment record actually
    # carries (controls/protocols), but neither the field name itself nor
    # a generic keyword-overlap pass over free text reliably surfaces it --
    # e.g. a control literally labeled "WT" never contains the word
    # "control". Boost directly on the field being both requested and
    # populated, the same pattern already used above for public data and
    # limitations.
    if any(x in q for x in ("control","controls")) and ((kind=="experiment" and record.get("controls")) or (kind=="method" and record.get("paper_level_controls"))): boost+=12
    if any(x in q for x in ("workflow","protocol","protocols","procedure")) and ((kind=="experiment" and record.get("protocols")) or (kind=="method" and record.get("workflow_steps"))): boost+=12
    # "How many samples were sequenced" / "what was the sequencing depth"
    # / "how many replicates" name a literal count that only lives on an
    # experiment's own sample_size_or_sequencing_depth or
    # replicate_structure fields -- never in its free text, since a value
    # like "9,604 cells per genotype" or "2 biological replicates" doesn't
    # repeat the word "samples" or "replicates" itself. Same pattern as
    # the controls/protocols boost above: bypass the token-overlap gate
    # for this question shape (see sample_size_intent below) and reward
    # the field being both requested and actually populated.
    if _is_sample_size_question(q) and kind=="experiment" and (record.get("sample_size_or_sequencing_depth") or (record.get("replicate_structure") or {}).get("biological") or (record.get("replicate_structure") or {}).get("technical")): boost+=12
    if "method" in q and kind in {"method","experiment"}: boost+=6
    if "design" in q and kind=="method" and record.get("experimental_design"): boost+=8
    return boost

def _modality_compatibility(intent,record):
    requested=getattr(intent,"requested_assays_or_modalities",[]) if intent else []
    if not requested:return 0
    hay=text([record.get("assays"),record.get("readouts"),record.get("content")]).casefold().replace("_"," ")
    matched=0
    for capability in requested:
        if any(pattern in hay for pattern in CAPABILITY_PATTERNS.get(capability,())): matched+=1
    return matched

def retrieve(question,backends,filters=None,record_types=None,limit=None,intent=None):
    records=apply_filters(searchable_records(backends),filters or {})
    if intent and intent.paper_scope:
        allowed=set(intent.paper_scope); records=[x for x in records if x.get("paper_id") in allowed]
    if intent and intent.requested_assays_or_modalities:
        required=set(intent.requested_assays_or_modalities)
        records=[x for x in records if all(x.get("query_capabilities",{}).get(capability,False) for capability in required)]
    if intent and (intent.required_capabilities or intent.requested_measurement):
        records=[x for x in records if record_is_answer_compatible(intent,x)]
    if record_types: records=[x for x in records if x.get("record_type") in set(record_types)]
    else:
        # Entity records are a canonicalization index over claim/finding text
        # (see app/entity_index.py, app/query/grounding.py's ground_entity),
        # not narrative evidence in their own right -- their content
        # duplicates claim/experiment text, so leaving them in default
        # free-text retrieval would let a gene-heavy roles_summary outrank
        # or crowd out the actual evidence records a question is asking
        # about. They are reached explicitly instead: via ground_entity, or
        # by passing record_types=["entity"].
        records=[x for x in records if x.get("record_type") not in {"entity","external_evidence"}]
    # "papers published after my study" / "historical precedent" name a
    # direction (subsequent vs. historical relative to this paper's own
    # publication date) that the retained source's own temporal_relationship
    # field (app/literature_context.py) already carries precisely -- a hard
    # filter here is more reliable than leaving it to keyword scoring, which
    # has no vocabulary for "before"/"after" relative to an arbitrary date.
    if intent is not None and getattr(intent,"query_type",None)=="external_literature":
        direction=getattr(intent,"literature_direction",None)
        if direction=="subsequent":records=[x for x in records if x.get("record_type")!="external_evidence" or x.get("temporal_relationship")=="SUBSEQUENT"]
        elif direction=="historical":records=[x for x in records if x.get("record_type")!="external_evidence" or x.get("temporal_relationship")=="HISTORICAL"]
        relation=getattr(intent,"literature_relation",None)
        if relation=="supporting":records=[x for x in records if x.get("record_type")!="external_evidence" or x.get("relationship_class") in {"DIRECT_SUPPORTING","RELATED_SUPPORTING"}]
        elif relation=="contrasting":records=[x for x in records if x.get("record_type")!="external_evidence" or x.get("relationship_class") in {"DIRECT_CONTRASTING","RELATED_CONTRASTING"}]
    qlower=question.lower()
    if intent and intent.query_type=="cross_paper_inventory" and not (intent.required_capabilities or intent.requested_measurement) and any(x in qlower for x in ("which papers","which paper","which studies","which study")):
        records=[x for x in records if x.get("record_type")=="paper"]
    if intent and "primary_outcome" in intent.requested_fields:
        records=[x for x in records if x.get("record_type") in {"claim","experiment"} and "primary" in text([x.get("title"),x.get("purpose"),x.get("content")]).casefold()]
    if "experimental perturbation" in qlower or "which experiments" in qlower: records=[x for x in records if x.get("record_type")=="experiment"]
    if "limitation" in qlower: records=[x for x in records if x.get("record_type")=="limitation"]
    public_intent=any(x in qlower for x in ("publicly available","public data","reusable data"))
    if public_intent:
        records=[x for x in records if (x.get("record_type")=="resource" and x.get("resource_class")=="data_repository") or (x.get("record_type")=="paper" and x.get("public_data_available"))]
    single_seq="single" in qlower and any(x in qlower for x in ("sequencing","seq"))
    # Scoring must see every field a methodology question could plausibly
    # ask about (controls, protocols, readouts, groups, the model system,
    # ...), not just title/content -- otherwise a term like "workflow" or
    # "controls" never overlaps with an experiment record that literally
    # has that data, because the field's own values don't happen to repeat
    # the field's name in prose.
    #
    # assays/perturbations/comparisons/cell_types/tissues are genuinely
    # record-specific only for "experiment" records, "claim" records (for
    # assays/perturbations/comparisons -- records_from_backend builds a
    # claim's values for these from its own linked experiments), and the
    # one "paper" summary record per paper (which is meant to represent
    # the whole paper, so inheriting its whole catalog there is correct).
    # resource/method/limitation records never set their own value for
    # these, so _common() silently backfills the *paper's whole catalog*
    # onto them instead: its full list of tissues, cell types, assays, and
    # every experimental comparison anywhere in the paper. That let a
    # paper touching a topic anywhere in its catalog (e.g. Choksi's
    # comparisons list includes "E2f7_knockout_vs_WT_in_brain_ventricle"
    # for one incidental ependymal-cell experiment) make literally every
    # one of its resource links and method/limitation records register as
    # a match for that topic, regardless of whether that specific record
    # has anything to do with it -- drowning out a paper that is actually
    # about the topic throughout (e.g. Todd2025 for a "cell types in
    # brain" question). Keyword scoring should only trust these fields
    # where they are specific; apply_filters ("only mouse studies"
    # filters) reads the record's own field directly and is unaffected.
    def _hay(record):
        fields=[record.get("title"),record.get("content"),record.get("controls"),record.get("protocols"),record.get("groups"),record.get("readouts"),record.get("model_system"),record.get("workflow_steps"),record.get("paper_level_controls"),record.get("experimental_design")]
        # A "paper" record (the one per-paper summary row) is meant to
        # represent the whole paper, so it legitimately inherits the
        # paper's own catalog fields -- that's correct, not a false
        # positive, and "which papers/studies discuss X" questions
        # (retrieve() narrows to record_type=="paper" for that phrasing)
        # depend on exactly this to find a paper by something only its
        # perturbations/assays/comparisons catalog mentions. The problem
        # was every *other* non-owning type (resource, method, limitation)
        # inheriting the same paper-wide catalog despite representing only
        # one narrow slice of the paper.
        if record.get("record_type") in {"experiment","claim","paper"}: fields.extend([record.get("assays"),record.get("perturbations"),record.get("comparisons")])
        if record.get("record_type") in {"experiment","paper"}: fields.extend([record.get("cell_types"),record.get("tissues")])
        return tokens(fields)
    haystacks=[(record,_hay(record)) for record in records]
    # A broad conceptual question ("what are different cell types in
    # brain?") used to score purely on raw token-overlap count, with no
    # regard for how common a token is across the *papers* actually in
    # scope. "cell" is mentioned by nearly every cell-biology paper, while
    # "brain" is mentioned only by papers actually about the brain -- so a
    # paper with many records that each pick up a generic-word match (e.g.
    # Choksi's lung/multiciliated-cell claims, all mentioning "cell") could
    # tie with, or crowd out of the result budget, the paper that actually
    # addresses the question (e.g. Todd2025's brain/neuron content).
    #
    # Document frequency here is deliberately counted per *paper*, not per
    # record: a paper that is genuinely about differentiation will have
    # "differentiation" in most of its own records, and that repetition
    # inside the one relevant paper is exactly what specific, on-topic
    # content looks like -- it must not itself be read as "this word is
    # generic". Only how many *different* papers use a term distinguishes
    # a broadly generic term from a paper-specific one.
    paper_doc_frequency={}
    all_papers=set()
    for record,hay in haystacks:
        pid=record.get("paper_id"); all_papers.add(pid)
        for token in hay: paper_doc_frequency.setdefault(token,set()).add(pid)
    total_papers=len(all_papers) or 1
    def _idf(token): return math.log((total_papers+1)/(len(paper_doc_frequency.get(token,()))+1))+1
    # Specificity is only a meaningful signal when there are enough
    # candidate papers for a term to actually discriminate between them --
    # with one or two papers in scope (a single-paper question, or a small
    # test fixture) every term that appears at all is trivially "common"
    # to 100% of the (tiny) candidate set, and gating on that would wrongly
    # reject genuine single-token matches that have nowhere else to lose
    # to. The floor below only engages once there is real crowding-out risk.
    specificity_floor_active=total_papers>=3
    query_tokens=tokens(question); ranked=[]
    for record,hay in haystacks:
        if single_seq and not ("single" in hay and bool(hay & {"sequencing","seq"})): continue
        matched=query_tokens & hay
        overlap=len(matched)
        # "the controls used" vs. a control literally labeled "wild-type
        # control" never share the token "controls" (plural vs singular --
        # tokens() does no stemming), so a pure token-overlap gate would
        # discard the record before _intent_boost's field-aware boost below
        # ever runs. Methodology-question keywords join the existing
        # broad-intent bypass list for the same reason "limitation" and
        # "public data" already do.
        broad_intent=any(x in qlower for x in ("compare","each paper","limitation","publicly available","public data","reusable data","control","controls","workflow","protocol","protocols","procedure")) or _is_sample_size_question(qlower) or (intent is not None and getattr(intent,"query_type",None)=="external_literature")
        if overlap==0 and not broad_intent: continue
        # A single matched token that is itself unremarkable (shared by
        # most in-scope papers, e.g. "cell" in a cell-biology library) says
        # almost nothing about relevance on its own -- it is the
        # combination, or a genuinely distinctive term, that should earn a
        # spot. Two or more independent token matches stay accepted as
        # before (that agreement is itself a meaningful signal); a lone
        # match must clear a low specificity floor instead, when that
        # floor is even meaningful (see specificity_floor_active above).
        #
        # Exception: when intent.required_capabilities is set, every record
        # reaching this loop already passed record_is_answer_compatible
        # (app/query/capabilities.py) a few lines above -- a structured
        # check against the record's own measurement-capability flags, a
        # far more precise relevance signal than freetext specificity. A
        # real case this fixes: "genetic perturbations affecting
        # differentiation" resolves to required_capabilities=
        # ["differentiation_measurement"]; Kang2025's only capability-
        # compatible record happens to match just the single word
        # "differentiation" in free text, and "differentiation" is common
        # enough across the library that the floor would otherwise reject
        # it -- even though capability compatibility already confirmed
        # it's genuinely about differentiation, for this paper specifically.
        capability_prevalidated=bool(intent and getattr(intent,"required_capabilities",None))
        if overlap==1 and not broad_intent and not capability_prevalidated and specificity_floor_active and _idf(next(iter(matched)))<1.5: continue
        compatibility=_modality_compatibility(intent,record)
        specificity=sum(_idf(token) for token in matched)
        score=compatibility*20+specificity*2+_intent_boost(question,record,intent)
        if score>0: ranked.append({**record,"retrieval_score":score,"matched_keywords":sorted(matched)})
    # A literature question's "papers" are external citations, not the
    # user's own BUILD-library papers, so the per-BUILD-paper dedup/balance
    # logic below (built for "which of MY papers discuss X") does not apply
    # -- it would silently cap a single paper's own external evidence at 4
    # citations even when many more genuinely qualify, and reorder by the
    # wrong grouping key. Sort by relevance (already reflecting the
    # supporting/contrasting/direct-evidence boosts above) and, as a
    # secondary preference for "most recent"/"since publication" framing,
    # by publication year descending.
    literature_query=intent is not None and getattr(intent,"query_type",None)=="external_literature"
    if literature_query:
        def _year_key(x):
            # Year is stored as int on external_evidence records but as a
            # raw string on paper/claim records (e.g. "2010") -- a mixed
            # ranked list (a literature question can still surface the
            # paper's own matching paper/claim records alongside external
            # sources) must not crash sorted() on `-str`.
            y=x.get("year")
            try:return -int(y)
            except(TypeError,ValueError):return 0
        ranked=sorted(ranked,key=lambda x:(-x["retrieval_score"],_year_key(x),x.get("record_id","") or ""))
        return ranked[:limit if limit is not None else 15]
    ranked=sorted(ranked,key=lambda x:(-x["retrieval_score"],x.get("paper_id","") or "",x.get("record_id","") or ""))
    if any(x in qlower for x in ("which papers","which paper","which studies","which study","each paper","compare","across the selected")):
        first=[]; seen=set()
        for item in ranked:
            if item.get("paper_id") not in seen: first.append(item); seen.add(item.get("paper_id"))
        ranked=first+[x for x in ranked if x not in first]
    cross=bool(getattr(intent,"cross_paper",False)) or any(x in qlower for x in ("which papers","which paper","which studies","which study","each paper","compare","across the selected","across all"))
    budget=limit if limit is not None else (20 if cross else 8)
    if cross:
        balanced=[]; per_paper={}
        for item in ranked:
            pid=item.get("paper_id"); count=per_paper.get(pid,0)
            if count<4: balanced.append(item); per_paper[pid]=count+1
        ranked=balanced
    return ranked[:budget]
