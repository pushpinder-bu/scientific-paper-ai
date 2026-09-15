"""Rule-based QUERY intent and paper-scope parsing.

The parser is deliberately deterministic for QUERY v0.2.  It extracts the
constraints needed to keep retrieval inside the user's requested papers and
evidence modalities; it does not attempt to answer the scientific question.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re


def _norm(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").casefold()).strip()


def _contains_term(question,term):
    normalized=_norm(term)
    return bool(normalized and re.search(rf"\b{re.escape(normalized)}\b",_norm(question)))


# Maps the entity_type vocabulary produced by app/entity_index.py (and
# aggregated per-paper as paper_index["entity_vocabulary"] by
# app.query.library.generate_paper_index) onto the narrower entity_type
# vocabulary this module's phrase-pattern parsing already uses (see
# MEASUREMENT_CAPABILITY_ONTOLOGY above). Unrecognized entity_index types
# fall back to "gene" -- the most common case and a safe default for
# grounding purposes (entity_type only matters for the measurement-capability
# gate, which requires an exact (entity_type, requested_measurement) match
# and is simply skipped when it doesn't apply).
_ENTITY_INDEX_TYPE_TO_INTENT_TYPE = {
    "gene_or_protein": "gene",
    "gene": "gene",
    "protein": "protein",
    "cell_surface_marker": "protein",
    "receptor": "protein",
    "transcription_factor": "gene",
    "pathway": "pathway",
    "pathway_or_process": "pathway",
    "signaling_pathway": "pathway",
    "compound": "compound",
    "drug": "compound",
    "drug_or_compound": "compound",
    "chromatin_region": "chromatin_region",
    "other_molecular_entity": "gene",
}


def _entity_vocabulary(paper_indexes):
    """Aggregate {name: entity_type} across every paper's entity_vocabulary
    (built from its entities.json, see app/entity_index.py), keyed by the
    normalized name so lookups are independent of the user's own casing.
    When the same normalized name appears under different original casings
    across papers, the longer/more specific original spelling wins."""
    vocabulary = {}
    for index in paper_indexes or []:
        for name, entity_type in (index.get("entity_vocabulary") or {}).items():
            key = _norm(name)
            if not key:
                continue
            existing = vocabulary.get(key)
            if existing is None or len(name) > len(existing[0]):
                vocabulary[key] = (name, entity_type)
    return vocabulary


def _match_known_entity(question, paper_indexes):
    """Recognize a question as being about a known entity purely from the
    library's own vocabulary, independent of sentence phrasing. This is
    what lets "What is the role of kmt2d?" (lowercase, no identifier regex
    match) and "How is NKX2-1 useful?" (no "role of"/"effect does" phrase)
    both resolve to grounded entity questions, instead of depending on the
    hand-written phrase patterns above to happen to cover the wording.
    Returns (canonical_name_as_indexed, entity_index_type) or (None, None)."""
    vocabulary = _entity_vocabulary(paper_indexes)
    if not vocabulary:
        return None, None
    normalized_question = _norm(question)
    best = None
    for key, (name, entity_type) in vocabulary.items():
        if re.search(rf"\b{re.escape(key)}\b", normalized_question):
            if best is None or len(key) > len(best[0]):
                best = (key, name, entity_type)
    if best is None:
        return None, None
    return best[1], best[2]


@dataclass
class QueryIntent:
    paper_scope: list[str] = field(default_factory=list)
    resolved_paper_references: dict[str,str] = field(default_factory=dict)
    biological_entities: list[str] = field(default_factory=list)
    target_entity: str | None = None
    entity_type: str | None = None
    requested_measurement: str | None = None
    measurement_scope: str | None = None
    requested_operation: str | None = None
    selected_entities: list[str] = field(default_factory=list)
    required_capabilities: list[str] = field(default_factory=list)
    requested_entity_types: list[str] = field(default_factory=list)
    requested_fields: list[str] = field(default_factory=list)
    requested_assays_or_modalities: list[str] = field(default_factory=list)
    requested_comparison: str | None = None
    requested_perturbation: str | None = None
    requested_outcome: str | None = None
    query_type: str = "factual"
    cross_paper: bool = False
    scope_source: str | None = None
    conversation_reference: str | None = None
    referenced_turn_id: str | None = None
    entity_grounding_required: bool = False
    entity_grounding_status: str | None = None
    literature_direction: str | None = None
    literature_relation: str | None = None

    def to_dict(self):
        return asdict(self)


MODALITY_TERMS = {
    "single_cell_expression": ("single cell", "single-cell", "scrna", "snrna", "single nucleus", "single-nucleus"),
    "gene_expression": ("gene", "genes", "gene expression", "transcript", "transcriptom", "rna-seq", "rna sequencing", "qpcr", "microarray", "upregulated", "downregulated"),
    "chromatin_accessibility": ("atac", "chromatin accessibility"),
    "chromatin_binding": ("cut&run", "cut and run", "cut_and_run", "chip-seq", "chip seq"),
    "proteomics": ("proteom", "mass spectrom"),
    "imaging": ("imaging", "microscopy", "radiograph", "ultrasound", "electron microscopy", "tem"),
    "flow_cytometry": ("flow cytometry", "facs"),
    "clinical_outcomes": ("primary outcome", "clinical outcome", "pleurodesis", "survival", "adverse event", "mortality", "quality of life", "symptom"),
}

MEASUREMENT_CAPABILITY_ONTOLOGY = {
    ("gene","expression"): "gene_expression_measurement",
    ("cell_type","abundance"): "cell_population_quantification",
    ("cell_type","abundance_change"): "cell_population_quantification",
    ("protein","abundance"): "protein_measurement",
    ("chromatin_region","accessibility"): "chromatin_accessibility_measurement",
    ("participant","survival"): "survival_time_to_event_measurement",
    ("cell","morphology"): "imaging_morphology_measurement",
    ("cell_type","morphology"): "imaging_morphology_measurement",
    ("clinical_outcome","outcome"): "clinical_outcome_measurement",
    ("participant","patient_reported_outcome"): "patient_reported_outcome_measurement",
    ("fluid","quantity"): "fluid_quantification",
    ("cell","differentiation"): "differentiation_measurement",
    ("cell_type","differentiation"): "differentiation_measurement",
    ("cell","reprogramming_efficiency"): "reprogramming_efficiency_measurement",
    ("genetic_construct","excision"): "genetic_modification_measurement",
}


def _entity_measurement(question):
    """Extract what is measured separately from the requested property.

    Also returns ``category_signal``: True when the target/entity_type were
    derived from an unambiguous "asking about a whole category" cue --
    either an explicit WH-word directly governing the category noun ("what
    gene", "which protein"), or the population_match/abundance_match
    phrasings (both already interrogative/measurement-shaped by
    construction: "which X population changes", "increase X abundance").
    This lets the caller distinguish a genuine category question from an
    incidental bare-word match (e.g. "protein" inside "unfolded protein
    response", a real named entity) so a real vocabulary entity is not
    mistaken for the perturbation/treatment mentioned in passing (e.g.
    "talc" in "what gene ... after talc treatment").
    """
    q=_norm(question); target=None; entity_type=None; measurement=None; category_signal=False
    wh_category=bool(re.search(r"\b(?:what|which)\s+(?:genes?|proteins?|chromatin regions?|participants?|subjects?)\b",q))
    if re.search(r"\b(genes?|transcriptome|transcriptional)\b",q): target="gene"; entity_type="gene"; category_signal=wh_category
    elif re.search(r"\bproteins?\b",q): target="protein"; entity_type="protein"; category_signal=wh_category
    elif re.search(r"\b(chromatin regions?|chromatin accessibility)\b",q): target="chromatin region"; entity_type="chromatin_region"; category_signal=wh_category
    elif re.search(r"\b(patient|participant|subject)s?\b",q): target="participant"; entity_type="participant"; category_signal=wh_category

    population_match=re.search(r"\bwhich\s+(.+?\b(?:population|cell type|cells?))\s+(?:changes?|increases?|decreases?|differs?)\b",q)
    abundance_match=re.search(r"\b(?:increase|decrease|change|affect)\s+(.+?)\s+abundance\b",q)
    if population_match:
        target=population_match.group(1).strip(); entity_type="cell_type"; category_signal=True
    elif abundance_match:
        candidate=abundance_match.group(1).strip()
        candidate=re.sub(r"^(?:the|a|an)\s+","",candidate)
        target=candidate
        # Cell-type names commonly use these taxonomic/morphologic forms. The
        # rule is class-based rather than a list of named cell populations.
        if re.search(r"(?:cell|cells|population|cyte|blast|phage)$",candidate):
            entity_type="cell_type"; category_signal=True

    if re.search(r"\b(expression|expressed|upregulated|downregulated|transcript levels?|transcriptome|transcriptional)\b",q): measurement="expression"
    elif "abundance" in q: measurement="abundance"
    elif population_match and re.search(r"\b(changes?|most|increase|decrease)\b",q): measurement="abundance_change"
    elif re.search(r"\b(accessible|accessibility|open chromatin)\b",q): measurement="accessibility"
    elif re.search(r"\b(survival|time to event|time-to-event|mortality)\b",q): measurement="survival"
    elif re.search(r"\b(morphology|shape|size|structure)\b",q): measurement="morphology"
    elif re.search(r"\b(reprogramming efficiency|colony formation efficiency)\b",q): measurement="reprogramming_efficiency"
    elif re.search(r"\b(cassette excision|vector excision|transgene excision)\b",q): measurement="excision"
    elif re.search(r"\b(differentiation|lineage progression)\b",q): measurement="differentiation"

    if measurement in {"abundance","abundance_change"} and entity_type is None and target:
        entity_type="cell_type"
    # These outcome/endpoint cues name the thing being measured just as
    # explicitly as a WH+category question does ("effect on pleurodesis" is
    # unambiguously asking about pleurodesis, the clinical outcome, not
    # about whatever incidental entity like "talc" also appears in the
    # question as the perturbation) -- so they are category_signal cues too.
    if re.search(r"\b(pleurodesis|clinical outcome|adverse events?|safety outcome)\b",q):
        named=next((x for x in ("successful pleurodesis","pleurodesis","adverse events","clinical outcome") if x in q),None)
        target=named or target; entity_type="clinical_outcome"; measurement="outcome"; category_signal=True
    elif re.search(r"\b(quality of life|patient reported outcome|symptom score)\b",q):
        target=next((x for x in ("quality of life","symptom score","patient reported outcome") if x in q),target); entity_type="participant"; measurement="patient_reported_outcome"; category_signal=True
    elif re.search(r"\b(fluid drainage|drainage volume|fluid volume)\b",q):
        target="fluid"; entity_type="fluid"; measurement="quantity"; category_signal=True
    if measurement=="morphology" and entity_type is None: entity_type="cell"
    if measurement is None and entity_type=="protein" and re.search(r"\b(increased|decreased|higher|lower|most)\b",q): measurement="abundance"
    if measurement is None and entity_type=="gene" and re.search(r"\b(increased|decreased|higher|lower|most)\b",q): measurement="expression"
    if measurement=="differentiation" and entity_type is None: entity_type="cell"
    if measurement=="reprogramming_efficiency": entity_type="cell"
    if measurement=="excision": entity_type="genetic_construct"
    return target,entity_type,measurement,category_signal


def _paper_mentions(question, indexes):
    q=_norm(question); mentions=[]; resolved={}
    alias_owners={}; declared_alias_owners={}
    for paper in indexes:
        pid=str(paper.get("paper_id") or "")
        declared=list(paper.get("aliases") or [])
        aliases=list(declared)
        pid_words=_norm(pid).split()
        if pid_words and len(pid_words[0])>=4: aliases.append(pid_words[0])
        for alias in aliases:
            normalized=_norm(alias)
            if normalized:alias_owners.setdefault(normalized,set()).add(pid)
        for alias in declared:
            normalized=_norm(alias)
            if normalized:declared_alias_owners.setdefault(normalized,set()).add(pid)
    for paper in indexes:
        pid=str(paper.get("paper_id") or "")
        pid_norm=_norm(pid)
        if pid_norm and re.search(rf"\b{re.escape(pid_norm)}\b",q):
            mentions.append(pid); resolved[pid_norm]=pid; continue
        unique_aliases=[a for a,owners in alias_owners.items() if owners=={pid}]
        # compare_aliases below is intentionally restricted to *declared*
        # aliases only (paper_index["aliases"], typically author-citation
        # forms). The auto-derived pid_words[0] fallback alias exists only
        # to catch a bare paper-id mention; letting it also satisfy the
        # blanket "compare" catch-all was a real bug: paper ids are
        # frequently named after their focal gene (e.g. "KMT2D_CarlyG"), so
        # an ordinary "Compare the role of KMT2D and NKX2-1" question was
        # silently mis-scoped to KMT2D_CarlyG alone -- a false paper-name
        # match on a gene mention that had nothing to do with comparing
        # named papers.
        unique_declared_aliases=[a for a,owners in declared_alias_owners.items() if owners=={pid}]
        # A citation-shaped alias ("... et al", or "<Surname> <Year>", e.g.
        # "vanuytsel et al" / "golden 2025") is distinctive enough to
        # recognize wherever it appears in the question -- no surrounding
        # preposition should be required. Real bug this fixes: "Tell me the
        # workflow used BY Vanuytsel et al." was never resolved to that
        # paper, because the contextual check below only recognized
        # "in/from/within X", and the list of prepositions someone might
        # naturally use to introduce an author reference was never going to
        # be complete. A bare surname alias ("Golden") stays gated behind
        # the contextual check, since alone it could collide with an
        # ordinary word.
        strong_aliases=[a for a in unique_aliases if re.search(r"\bet al\b",a) or re.search(r"^[a-z][a-z-]+ (?:19|20)\d\d$",a)]
        strong=[a for a in strong_aliases if re.search(rf"\b{re.escape(a)}\b",q)]
        contextual=[alias for alias in unique_aliases if re.search(rf"(?:\b(?:in|from|within|by|per)\s+(?:the\s+)?{re.escape(alias)}\b|\b{re.escape(alias)}\s+(?:study|paper|workflow|protocol|methods?)\b)",q)]
        compare_aliases=[alias for alias in unique_declared_aliases if re.search(r"\bcompare\b",q) and re.search(rf"\b{re.escape(alias)}\b",q)]
        matched=strong or contextual or compare_aliases
        if matched:
            mentions.append(pid); resolved[matched[0]]=pid; continue
        title_tokens=[x for x in _norm(paper.get("title")).split() if len(x)>4]
        # Resolve a title only when enough distinctive title words were supplied.
        if len(title_tokens)>=3 and sum(re.search(rf"\b{re.escape(x)}\b",q) is not None for x in title_tokens)>=3:
            mentions.append(pid); resolved[paper.get("title") or pid]=pid
    return mentions,resolved


def _explicit_perturbation(question):
    q=_norm(question)
    match=re.search(r"\b([a-z][a-z0-9-]*)\s+(loss|knockout|deletion|deficiency)\b",q)
    if match:return f"{match.group(1)} {match.group(2)}"
    match=re.search(r"\b(cre(?: mediated)?\s+excision)\b",q)
    if match:return match.group(1)
    match=re.search(r"\beffect\s+(?:did|of)\s+([a-z][a-z0-9-]*)\b",q)
    if match:return match.group(1)
    return None


def _matching_value(question, indexes, field):
    q=_norm(question); candidates=[]
    for index in indexes:
        values=index.get(field) or []
        values=values if isinstance(values,list) else [values]
        for value in values:
            normalized=_norm(value)
            meaningful=[x for x in normalized.split() if len(x)>2 and x not in {"versus","control","treatment","instillation","cell","cells","single","sequencing","rna","study","paper"}]
            overlap=sum(re.search(rf"\b{re.escape(x)}\b",q) is not None for x in meaningful)
            if meaningful and overlap:
                candidates.append((overlap/len(meaningful),overlap,str(value)))
    return max(candidates,default=(0,0,None))[2]


def parse_query_intent(question, paper_indexes):
    q=question.casefold(); intent=QueryIntent()
    intent.paper_scope,intent.resolved_paper_references=_paper_mentions(question,paper_indexes)
    intent.cross_paper=bool(re.search(r"\b(compare|across|all papers|each paper|which papers?|which studies?|these papers)\b",q)) or len(intent.paper_scope)>1
    _vocab_name,_vocab_index_type=_match_known_entity(question,paper_indexes)
    _em_target,_em_entity_type,intent.requested_measurement,_em_category_signal=_entity_measurement(question)
    # A real vocabulary entity normally wins (it is the most specific match
    # available), UNLESS the question itself carries an unambiguous "asking
    # about a whole category" cue (_em_category_signal) -- in that case the
    # vocab match is very likely an incidentally-mentioned perturbation or
    # treatment name (e.g. "talc" in "what gene ... after talc treatment")
    # rather than the thing the question is actually about.
    if _vocab_name and not _em_category_signal:
        intent.target_entity=_vocab_name
        intent.entity_type=_ENTITY_INDEX_TYPE_TO_INTENT_TYPE.get(_vocab_index_type,"gene")
        intent.entity_grounding_required=True
        if _vocab_name not in intent.biological_entities:
            intent.biological_entities=intent.biological_entities+[_vocab_name]
    else:
        intent.target_entity,intent.entity_type=_em_target,_em_entity_type
    differential=bool(re.search(r"\b(differential(?:ly)?\s+(?:expressed|abundant|accessible)|degs?|deps?|dars?)\b",q))
    genome_wide=bool(re.search(r"\b(genome[ -]wide|transcriptome[ -]wide|proteome[ -]wide|all genes|which genes|what genes)\b",q))
    identifiers=[x for x in re.findall(r"\b[A-Z][A-Z0-9-]{2,}\b",question) if x not in {"RNA","DNA","PCR","DEG","DEGS"}]
    intent.biological_entities=list(dict.fromkeys(identifiers))
    entity_centered=bool(re.search(r"\b(role\s+(?:of|does?|do)|what happens to|effect does|which papers? (?:discuss|study|investigate))\b",q))
    if entity_centered and identifiers:
        intent.target_entity=identifiers[0]; intent.entity_type="pathway" if re.search(rf"\b{re.escape(identifiers[0].casefold())}\s+signaling\b",q) else "gene"
        intent.entity_grounding_required=True
    lower_entity=re.search(r"\brole\s+(?:do|does)\s+(?:the\s+)?([a-z][a-z0-9-]*(?:\s+cells?)?)\s+(?:have|play)\b",q)
    effect_entity=re.search(r"\beffect\s+does\s+([a-z][a-z0-9-]*)\s+have\b",q)
    if entity_centered and not identifiers and (lower_entity or effect_entity):
        candidate=(lower_entity or effect_entity).group(1); intent.target_entity=candidate; intent.biological_entities=[candidate]
        intent.entity_type="cell_type" if re.search(r"(cells?|cyte|blast|phage)s?$",candidate) else "intervention"; intent.entity_grounding_required=True
    named_expression=bool(identifiers and (intent.requested_measurement=="expression" or re.search(r"\b(higher|lower|increased|decreased|expression)\b",q)))
    if named_expression:
        intent.selected_entities=list(dict.fromkeys(identifiers))
        if intent.entity_type is None: intent.entity_type="gene"; intent.requested_measurement="expression"
        intent.target_entity=", ".join(intent.selected_entities)
    if differential:
        intent.requested_operation="differential_analysis"
        intent.measurement_scope="global_profiling" if genome_wide or not intent.selected_entities else "targeted_measurement"
    elif genome_wide:
        intent.requested_operation="comparative"
        intent.measurement_scope="global_profiling"
    elif intent.selected_entities:
        intent.requested_operation="direct_comparison"
        intent.measurement_scope="targeted_measurement"
    required=MEASUREMENT_CAPABILITY_ONTOLOGY.get((intent.entity_type,intent.requested_measurement))
    if required:intent.required_capabilities=[required]

    if re.search(r"\b(gene|genes|transcript|upregulated|downregulated)\b",q): intent.requested_entity_types.append("gene")
    if re.search(r"\b(patient|participant|subject)s?\b",q): intent.requested_entity_types.append("participant")
    if re.search(r"\b(cell|cells|cell state|cluster)s?\b",q): intent.requested_entity_types.append("cell_or_cell_state")
    if re.search(r"\b(experiment|assay|method)s?\b",q): intent.requested_entity_types.append("experiment")

    for capability,terms in MODALITY_TERMS.items():
        if any(_contains_term(q,term) for term in terms): intent.requested_assays_or_modalities.append(capability)
    # Single-cell expression is also gene-expression evidence.
    if "single_cell_expression" in intent.requested_assays_or_modalities and "gene_expression" not in intent.requested_assays_or_modalities:
        intent.requested_assays_or_modalities.append("gene_expression")

    if re.search(r"\b(upregulated|increased|higher|induced)\b",q): intent.requested_fields.extend(["expression","direction"])
    if re.search(r"\b(downregulated|decreased|lower|reduced)\b",q): intent.requested_fields.extend(["expression","direction"])
    if re.search(r"\b(most|strongest|effect size|fold change|hazard ratio|\bhr\b|odds ratio)\b",q): intent.requested_fields.append("effect_size")
    if "primary outcome" in q: intent.requested_fields.append("primary_outcome")

    scoped=[x for x in paper_indexes if not intent.paper_scope or x.get("paper_id") in intent.paper_scope]
    intent.requested_comparison=_matching_value(question,scoped,"comparisons")
    intent.requested_perturbation=_matching_value(question,scoped,"perturbations")
    if not intent.requested_perturbation:intent.requested_perturbation=_explicit_perturbation(question)
    outcome_terms=("primary outcome","pleurodesis","quality of life","symptoms","mortality","survival","adverse events","expression")
    intent.requested_outcome=next((x for x in outcome_terms if x in q),None)

    # External literature evidence (BUILD's app/literature_context.py,
    # exposed to QUERY as record_type=="external_evidence" -- see
    # app/query/retrieval.py) answers a fundamentally different question
    # from the "which of MY papers discuss X" cross_paper_inventory
    # handling below: it is asking what OTHER, un-selected papers in the
    # wider literature say about a claim in the scoped paper(s), tagged
    # HISTORICAL/SUBSEQUENT relative to that paper's own publication date.
    # This must be classified before the inventory/comparative checks
    # below, since "what papers ... support my claims" would otherwise be
    # misread as cross_paper_inventory over the user's own library.
    subsequent_literature=bool(re.search(r"\b(published after (?:this|the|my) (?:study|paper|publication)|since (?:this|the|my) (?:study|paper|publication|it was published)|since publication|subsequent (?:studies|literature|research|work|papers)|follow[- ]?up (?:studies|research|work)|more recent (?:studies|work|research|papers)|later (?:studies|research|papers|work)|papers published since)\b",q))
    historical_literature=bool(re.search(r"\b(published before (?:this|the|my) (?:study|paper|publication)|prior to (?:this|the|my) (?:study|paper|publication)|historical precedent|earlier (?:studies|work|research|papers)|prior (?:studies|literature|research|work)|preceding (?:studies|research)|papers published before)\b",q))
    # "What other publications/papers/studies have used/cited/built on
    # STEMCCA?" is one of the most natural ways to ask this -- arguably
    # more natural than "published after"/"since publication" -- and was
    # missing entirely at first: it fell through to ordinary free-text
    # retrieval, which has no way to reach claim_context.json's external
    # sources at all (see app/query/retrieval.py, records_from_backend),
    # so the answer just repeated the paper's own claim back instead of
    # listing who else used the method.
    #
    # An earlier version of this enumerated specific verbs ("used",
    # "cited", "built on", ...) after "other publications/papers/studies".
    # A live stress test of 54 natural paraphrases ("talk about", "engage
    # with", "corroborate", "is there literature on X", "has this been
    # cited elsewhere", ...) found that approach missed 59% of them --
    # every new verb a user reaches for needs its own pattern. This is a
    # structural replacement: match the SUBJECT ("other/further/
    # subsequent/prior/... publications/papers/studies/research/
    # literature/work", or a noun-first "is there literature/research on
    # X" / "has anyone else used X" construction) instead of the verb that
    # follows it, since the verb varies far more than the subject phrase
    # does. Re-running the same 54-question stress test against this
    # version caught 46/54 (85%) with zero false positives against the
    # negative-control set (ordinary factual/cross_paper_inventory/
    # independent_validation questions). The residual misses are bare
    # "what papers/research USE X" constructions with no "other"/"is
    # there" framing -- genuinely ambiguous with an internal factual
    # question about the CURRENT paper's own use of X, so left
    # unclassified rather than risking new false positives.
    _LIT_NOUN=r"(?:publications?|papers?|studies|research|literature|work)"
    _library_scope_phrase=bool(re.search(r"\b(in my library|across (?:my|the) library|my (?:selected|own) papers?)\b",q))
    _external_subject_first=bool(re.search(
        rf"\b(?:other|any other|some other|further|additional|subsequent|later|more recent|recent|prior|earlier|historical|past|follow[- ]?up)\s+{_LIT_NOUN}\b",q))
    _external_noun_first=bool(re.search(
        rf"\b(?:is there|are there|has there been)\s+(?:any\s+)?{_LIT_NOUN}\b"
        rf"|\bwho\s+else\s+has\b"
        rf"|\bhas\s+(?:this|it)\s+been\s+(?:cited|discussed|mentioned|referenced|replicated)\b"
        rf"|\bhas\s+anyone\s+(?:else\s+)?(?:used|cited|applied|adopted|employed|replicated)\b"
        rf"|\bdoes\s+the\s+literature\s+(?:support|show|say|indicate|suggest)\b"
        # "cited"/"citing" this/it is an unambiguous external-reference
        # signal on its own -- a paper cannot cite itself, so no "other"/
        # "is there" framing is needed for this one verb, unlike the
        # ambiguous bare "papers use/involve X" constructions above.
        rf"|\b(?:papers?|studies)\s+(?:have\s+|has\s+)?cit(?:ed|ing)\s+(?:this|it)\b",q))
    other_publications_used=(_external_subject_first or _external_noun_first) and not _library_scope_phrase
    general_literature=bool(re.search(r"\b(external (?:evidence|literature|studies|validation)|independent studies|independently (?:replicated|confirmed|validated)|has (?:this|it) been replicated|literature (?:review|search|context)|what does the literature say|outside (?:evidence|studies|literature))\b",q)) or other_publications_used
    supports_claim=bool(re.search(r"\b(?:support|supports|supporting|confirm|confirms|confirming|corroborat\w*|validat\w*)\s+(?:my|this|the|our)\s+(?:claims?|findings?|results?|conclusions?)\b",q))
    contradicts_claim=bool(re.search(r"\b(?:contradict|contradicts|contradicting|challenge|challenges|challenging|dispute|disputes|refute|refutes|conflicts?\s+with)\s+(?:my|this|the|our)\s+(?:claims?|findings?|results?|conclusions?)\b",q))
    external_literature=(subsequent_literature or historical_literature or general_literature or supports_claim or contradicts_claim) and not re.search(r"\b(independently validated|independent validation)\b",q)
    if external_literature:
        intent.query_type="external_literature"
        intent.literature_direction="subsequent" if subsequent_literature else ("historical" if historical_literature else None)
        intent.literature_relation="supporting" if supports_claim else ("contrasting" if contradicts_claim else None)
    ranked=bool(re.search(r"\b(which|what).+\b(most|strongest|largest|highest|lowest)\b",q))
    comparative=bool(intent.requested_comparison or re.search(r"\b(after|versus|\bvs\b|compared|effect of|increase|decrease|change)\b",q))
    inventory=bool(re.search(r"\b(which|what)\s+(?:of\s+(?:those|these)\s+)?(?:papers|studies)\b",q))
    causal=bool(re.search(r"\b(causal relationship|causal evidence|causality)\b",q))
    resource_method=bool(re.search(r"\b(what|which)\s+(dataset|data set|resource|repository|method|assay)\b",q))
    if external_literature:pass
    elif causal:intent.query_type="causal_evidence"
    elif resource_method:intent.query_type="resource_or_method"
    elif inventory:intent.query_type="cross_paper_inventory"
    elif differential: intent.query_type="ranking_comparative_measurement"
    elif ranked and intent.requested_measurement: intent.query_type="ranking_comparative_measurement"
    elif comparative and intent.requested_measurement: intent.query_type="comparative_measurement"
    elif intent.cross_paper: intent.query_type="cross_paper_comparison" if "compare" in q else "cross_paper_inventory"
    elif re.search(r"\b(what evidence|evidence supports?|supporting evidence|basis)\b",q): intent.query_type="supporting_evidence"
    elif re.search(r"\b(limitations?|weaknesses?|caveats?)\b",q): intent.query_type="limitations"
    elif re.search(r"\b(statistically significant|statistical evidence|p[ -]?value|confidence interval)\b",q): intent.query_type="statistical_evidence"
    elif re.search(r"\b(independently validated|independent validation)\b",q): intent.query_type="independent_validation"
    elif re.search(r"\b(which genes?|most strongly|upregulated|downregulated|rate|primary outcome|hazard ratio|effect)\b",q): intent.query_type="data_result"
    elif re.search(r"\b(which experiments?|study design|methods?)\b",q): intent.query_type="experiment_or_method"
    return intent


def effective_paper_scope(intent, ui_selected_ids):
    """Apply explicit-question scope over (and within) the UI selection."""
    selected=list(ui_selected_ids or [])
    if intent.paper_scope:
        requested=set(intent.paper_scope)
        return [x for x in selected if x in requested]
    return selected
