#!/usr/bin/env python3
"""Claim-centered, source-grounded external literature contextualization."""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from .literature_retrieval import CompositeLiteratureRetriever, configured_retriever, deduplicate_sources
from .llm import LLMClient
from .literature_fulltext import FullTextFetcher

SCHEMA_VERSION = "1.1"
RELATIONSHIPS = {"SUPPORTING", "CONTRASTING", "CONTEXT_DEPENDENT", "MENTION_ONLY", "REVIEW_OR_CONSENSUS", "UNCLEAR"}
ALIGNMENTS = {"CONSISTENT", "MOSTLY_CONSISTENT", "MIXED", "CONTRADICTORY", "NOVEL_OR_UNRESOLVED"}
GENERIC_ANCHORS={"ipsc","ipscs","stem cell","stem cells","pluripotency","differentiation","disease specific","human fibroblasts","human fibroblast","es like"}
GENERIC_DIMENSIONS={"human","patient","patients","disease","derived","normal","cells","cell","clone","clones","line","lines","days","week","weeks","vivo","vitro","maintain","retains","retain","higher","lower","modestly","efficiently","reported","using","generated"}
ENTITY_ALIASES={"KMT2D":["MLL2"]}
ENTITY_ALIAS_CONTEXT={"KMT2D":["kabuki"]}
CHALLENGE_TYPES={"DIRECT_CONTRADICTION","FAILED_REPLICATION","COMPARATOR_SUPPORT","CONTEXT_DEPENDENCE","ALTERNATIVE_EXPLANATION","METHODOLOGICAL_CHALLENGE","ALTERNATIVE_MARKER_OR_MECHANISM","CONFOUNDING_VARIABLE"}
# Full-text mining is additive and network-heavier than the abstract-only path, so it is
# bounded to the most relevant few candidates per claim and can be disabled or resized via env.
FULLTEXT_ENABLED=os.getenv("LITERATURE_FULLTEXT","1").casefold() not in {"0","false","off"}
FULLTEXT_TOP_N=int(os.getenv("LITERATURE_FULLTEXT_TOP_N","5") or 5)


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def _terms(text):
    stop = {"the","and","that","with","from","during","into","through","compared","paper","study","cells","cell","shows","show","most","suitable","subsequent","reported","several","normal","established","efficiently","efficiency","expression","marker","markers","model","phenotype","for","are","can","pre","post","very","all"}
    return [x for x in re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", text or "") if x.casefold() not in stop]


def select_major_claims(claims, policy):
    if policy == "off": return []
    rank = {"central": 0, "major": 1, "supporting": 2}
    ordered = sorted(claims, key=lambda c: (rank.get(c.get("claim_importance"), 3), c.get("claim_id", "")))
    limit = 6 if policy == "targeted" else 12
    selected = [c for c in ordered if c.get("claim_importance") in ({"central", "major"} if policy == "targeted" else rank)]
    return selected[:limit]


def search_representation(claim):
    text = claim.get("claim", "")
    entities = []
    for raw_token in _terms(text):
        token=raw_token.strip("-")
        if (token.isupper() and len(token) > 2) or re.search(r"\d", token):
            if token not in entities: entities.append(token)
    conditions = claim.get("conditions", [])
    direction=next((x for x in ("increases","decreases","represses","promotes","reduces","improves","impairs","higher","lower","similar") if x in text.casefold()), "")
    pre_direction=text.casefold().split(direction,1)[0] if direction else text
    perturbation=" ".join(_terms(pre_direction)[-10:]) if claim.get("claim_type")=="clinical" else (conditions[0] if conditions else "")
    method_nouns=r"(?:cassette|vector|excision|integration|reprogramming|inhibitor|inhibition|reporter|teratoma|transfection|differentiation|assay|knockout|deletion|treatment|therapy)"
    phrases=[]
    for match in re.finditer(rf"(?:[A-Za-z0-9+-]+[ -]){{0,3}}{method_nouns}",text,re.I):
        phrase=match.group().strip(" -")
        if len(phrase)>4 and phrase.casefold() not in {x.casefold() for x in phrases}:phrases.append(phrase)
    identifiers=[]
    for token in re.findall(r"[A-Za-z][A-Za-z0-9]*(?:[-/][A-Za-z0-9]+)+|[A-Za-z]*[A-Z][A-Za-z]*[A-Z][A-Za-z0-9-]*|[A-Z]{2,}[0-9A-Z-]*",text):
        if len(token)>=3 and token not in identifiers:identifiers.append(token)
    model_terms=[]
    for model in claim.get("models",[])[:4]:
        words=_terms(model)
        if words:model_terms.append(" ".join(words[:8]))
    anchors=[x for x in dict.fromkeys(identifiers+phrases+model_terms) if re.sub(r"[^a-z0-9]+"," ",x.casefold()).strip() not in GENERIC_ANCHORS][:16]
    context_terms=[x for x in dict.fromkeys(_terms(" ".join(claim.get("models",[])+claim.get("conditions",[])))) if x.casefold() not in GENERIC_DIMENSIONS][:24]
    outcome_terms=[x for x in dict.fromkeys(_terms(" ".join(_terms(text)[-18:]))) if x.casefold() not in GENERIC_DIMENSIONS][:20]
    specific_anchors=[x for x in anchors if bool(re.search(r"[0-9/]|[a-z][A-Z]|[A-Z]{2}",x)) or any(k in x.casefold() for k in ("cassette","excision","integration","reprogramming","teratoma","reporter","inhibitor"))]
    rare_anchors=[x for x in anchors if ("-" in x or "/" in x or bool(re.search(r"[a-z][A-Z]|[A-Z]{3,}",x))) and re.sub(r"[^a-z0-9]+"," ",x.casefold()).strip() not in GENERIC_ANCHORS]
    unique_anchors=[x for x in rare_anchors if len(re.sub(r"[^A-Za-z0-9]","",x))>=6 and (bool(re.search(r"[a-z][A-Z]",x)) or bool(re.search(r"[A-Z]{3,}[-/]",x)))]
    key_outcomes=[x for x in outcome_terms if len(x)>=7 or bool(re.search(r"[0-9]|[a-z][A-Z]|[A-Z]{3,}",x))]
    causal=bool(re.search(r"\b(loss|deficien|knockout|knockdown|haploinsufficien|deletion|mutant)|-/-",text,re.I)) or bool(claim.get("claim_type")=="mechanistic" and entities)
    driver=entities[0].strip("-") if causal and entities else ""
    driver_terms=list(dict.fromkeys(([driver]+ENTITY_ALIASES.get(driver,[])) if driver else []))
    downstream=[x for x in entities if x.strip("-")!=driver and x.strip("-").upper() not in {"DNA","RNA"} and not re.search(r"phase$",x,re.I) and len(x.strip("-"))>=3]
    molecular=[x for x in _terms(text) if x.casefold() in {"chromatin","transcription","accessibility","enhancer","regulatory","coupling","decoupling","cell-cycle","cellcycle","mitotic","lineage","differentiation","neurogenesis","gliogenesis"}]
    evidence=" ".join(" ".join(str(x.get(k,"")) for k in ("evidence_type","experiment","result")) for x in claim.get("supporting_evidence",[]) if isinstance(x,dict))
    evidence_context=" ".join([text]+claim.get("models",[])+claim.get("conditions",[])+[evidence])
    def present(patterns):return [label for label,pattern in patterns if re.search(pattern,evidence_context,re.I)]
    cell_type=present([("hematopoietic stem cells",r"\bHSCs?\b|ha?ematopoietic stem cell"),("hematopoietic stem and progenitor cells",r"\bHSPCs?\b|ha?ematopoietic stem and progenitor"),("CD34+ cells",r"\bCD34\+")])
    tissue=present([("mobilized peripheral blood",r"mobilized peripheral blood"),("peripheral blood",r"peripheral blood"),("cord blood",r"cord blood"),("bone marrow",r"bone marrow")])
    species=present([("human",r"\bhuman\b"),("mouse",r"\bmouse\b|\bmice\b|\bNSG\b")])
    assay=present([("xenotransplantation",r"xenotransplant|xenograft"),("limiting-dilution transplantation",r"limiting[- ]dilution|\bELDA\b"),("engraftment",r"engraftment")])
    temporal=present([("4-day ex vivo culture",r"4[- ]day.*culture|after 4 days"),("16-week readout",r"16[- ]week")])
    functional=present([("SCID-repopulating cell frequency",r"\bSRC frequency\b|SCID[- ]repopulating"),("long-term repopulating activity",r"long[- ]term|16[- ]week.*engraft"),("engraftment",r"engraftment")])
    comparator=""
    cm=re.search(r"\bthan\s+(?:the\s+)?(?:conventional\s+)?([A-Za-z0-9+/_-]+)|\b([A-Za-z0-9+/_-]+)\s+(?:versus|vs\.?|>)\s+([A-Za-z0-9+/_-]+)",text,re.I)
    if cm:comparator=next((x for x in cm.groups()[::-1] if x),"")
    subject=re.sub(r"-based$","",entities[0],flags=re.I) if entities else ""
    synonyms=[]
    if cell_type:synonyms += ["hematopoietic stem cell","haematopoietic stem cell","HSC","HSPC","CD34+"]
    if assay or functional:synonyms += ["engraftment","repopulation","repopulating activity","long-term repopulation","transplantation","xenotransplantation","SCID-repopulating cell","SRC"]
    if re.search(r"culture|expan",evidence_context,re.I):synonyms += ["ex vivo culture","expansion","cultured","expanded"]
    contrasts=claim.get("experimental_contrasts",[])
    contrast_anchors=[];alternative_hypotheses=[]
    for contrast in contrasts:
        for difference in contrast.get("additional_co_defining_variables",[]):
            contrast_anchors.extend(difference.get("group_a",[])+difference.get("group_b",[]))
        alternative_hypotheses.extend(x.get("hypothesis","") for x in contrast.get("potential_alternative_attributions",[]))
    focal={subject.casefold(),comparator.casefold()}
    contrast_anchors=[x for x in dict.fromkeys(contrast_anchors) if x and x.casefold() not in focal and x.casefold().rstrip("+") not in {y.rstrip("+") for y in focal}]
    anchors=list(dict.fromkeys(anchors+contrast_anchors))
    specific_anchors=list(dict.fromkeys(specific_anchors+contrast_anchors))
    rare_anchors=list(dict.fromkeys(rare_anchors+contrast_anchors))
    unique_anchors=list(dict.fromkeys(unique_anchors+[x for x in contrast_anchors if len(re.sub(r"[^A-Za-z0-9]","",x))>=4]))
    component_map=[]
    component_patterns=[("exceptional longevity",r"centenarian|exceptional longevity"),("iPSC age-state resetting",r"iPSC|reprogram"),("proteostasis and unfolded protein response",r"proteostas|UPR|ER stress|unfolded protein"),("mitochondrial activity in aging",r"mitochond"),("neuronal resilience and healthy aging",r"neuron|brain aging|Alzheimer")]
    for label,pattern in component_patterns:
        if re.search(pattern,evidence_context,re.I):component_map.append(label)
    return {
        "claim_id": claim.get("claim_id", ""), "claim_text":text, "subject_entities": entities[:8],
        "subject":subject,"comparator":comparator,
        "perturbation_or_exposure": perturbation,
        "direction":direction,
        "outcome":"; ".join(functional) if functional else " ".join(_terms(text)[-8:]), "biological_process":claim.get("claim_scope", ""),
        "cell_type":cell_type,"tissue":tissue,"species":species,"model_system":claim.get("models",[])[:4],
        "assay_readout":assay,"temporal_context":temporal,"functional_endpoint":functional,"important_synonyms":list(dict.fromkeys(synonyms)),
        "claim_type": claim.get("claim_type", "other"),
        "literature_decomposition":{"direct_claim":text,"biological_components":component_map,"model_system_context":claim.get("models",[])[:4],"methodological_context":["iPSC reprogramming"] if re.search(r"iPSC",evidence_context,re.I) else [],"boundary_conditions":["reprogramming may reset age-associated state"] if re.search(r"iPSC",evidence_context,re.I) else []},
        "experimental_contrasts":contrasts,"contrast_anchors":contrast_anchors,"alternative_attribution_hypotheses":alternative_hypotheses,
        "anchor_terms":anchors,"specific_anchor_terms":specific_anchors,"rare_anchor_terms":rare_anchors,"unique_anchor_terms":unique_anchors,"model_anchor_terms":model_terms,"context_terms":context_terms,"outcome_terms":outcome_terms,"key_outcome_terms":key_outcomes,
        "claim_components":{"driver":driver,"driver_terms":driver_terms,"driver_aliases":ENTITY_ALIASES.get(driver,[]),"alias_context_terms":ENTITY_ALIAS_CONTEXT.get(driver,[]),"molecular_effect_terms":list(dict.fromkeys(molecular)),"downstream_entities":downstream,"phenotype_terms":key_outcomes},"requires_driver_anchor":bool(driver_terms),
    }


def search_query(rep):
    pieces = rep["subject_entities"][:3] + _terms(rep["outcome"])[:6] + _terms(" ".join(rep["model_system"]))[:3]
    return " ".join(dict.fromkeys(pieces))[:500]


def search_queries(rep):
    components=rep.get("claim_components",{}); drivers=components.get("driver_terms",[]); anchors=drivers+rep.get("anchor_terms",[])[:3]; entities=rep.get("subject_entities",[])[:2]
    candidates=[anchors[:2]+entities+rep.get("outcome_terms",[])[:5],anchors[:3]+_terms(rep.get("perturbation_or_exposure",""))[:4]+rep.get("outcome_terms",[])[:4],anchors[:2]+entities+rep.get("context_terms",[])[:5]]
    result=[]
    for parts in candidates:
        query=" ".join(dict.fromkeys(parts))[:400]
        if query and query not in result:result.append(query)
    return result[:3]


def review_query(rep):
    topic=rep.get("claim_components",{}).get("driver_terms",[])+rep.get("anchor_terms",[])[:2]+rep.get("context_terms",[])[:4]
    kind="methods review" if rep.get("claim_type") in {"methodological","descriptive"} else "review"
    return " ".join(dict.fromkeys(topic+[kind]))[:400]


def field_context_queries(rep):
    components=rep.get("claim_components",{}); drivers=components.get("driver_terms",[])
    if not drivers:return []
    molecular=components.get("molecular_effect_terms",[])[:3]; context=rep.get("context_terms",[])[:4]
    candidates=[drivers+molecular+context,drivers+["development","differentiation","lineage"],drivers+components.get("alias_context_terms",[])+["developmental","mechanisms","review"]]
    return [" ".join(dict.fromkeys(x))[:400] for x in candidates if x][:3]


def component_context_queries(rep):
    decomposition=rep.get("literature_decomposition",{})
    return [f"{component} review" for component in decomposition.get("biological_components",[])[:5]]


def challenge_intents(rep):
    """Generate claim-type-aware, scientifically plausible counter-hypotheses."""
    text=rep.get("claim_text",""); entities=rep.get("subject_entities",[]); anchors=rep.get("anchor_terms",[])
    primary=re.sub(r"-based$","",(entities+anchors+["the proposed factor"])[0],flags=re.I)
    comparator=None
    match=re.search(r"\bthan\s+(?:the\s+)?(?:conventional\s+)?([A-Za-z0-9+/_-]+)|\b([A-Za-z0-9+/_-]+)\s+(?:versus|vs\.?|>)\s+([A-Za-z0-9+/_-]+)",text,re.I)
    if match:comparator=next((x for x in match.groups()[::-1] if x),None)
    kind=(rep.get("claim_type") or "").casefold()
    marker=kind in {"marker","biomarker"} or (kind in {"methodological","method"} and bool(re.search(r"\b(marker|sorting|enrichment|biomarker|predict)",text,re.I)))
    comparative=bool(comparator or re.search(r"\b(?:better|higher|superior|outperform|more effectively|versus|vs\.)\b",text,re.I))
    intents=[]
    def add(challenge_type,counter,concepts):
        intents.append({"challenge_id":f"CH{len(intents)+1:02d}","challenge_type":challenge_type,"counter_hypothesis":counter,"search_concepts":list(dict.fromkeys(x for x in concepts if x))})
    if marker:
        add("DIRECT_CONTRADICTION",f"{primary} does not consistently identify the claimed functional population.",[primary,"functional activity","marker performance","phenotype function discordance"])
        add("CONTEXT_DEPENDENCE",f"The association of {primary} with function depends on source, culture condition, donor, or assay.",[primary,"source dependence","culture conditions","donor variation","functional assay"])
        add("ALTERNATIVE_EXPLANATION",f"{primary} may reflect cell state or culture response rather than functional potency.",[primary,"cell state","adhesion","culture response","functional potency"])
        add("ALTERNATIVE_MARKER_OR_MECHANISM",f"Another marker combination may recover the functional population as well as or better than {primary}.",[primary,"alternative markers","benchmark","functional enrichment"])
    elif kind in {"mechanistic","gene","causal"}:
        add("DIRECT_CONTRADICTION",f"Perturbing {primary} does not produce the proposed mechanistic phenotype.",[primary,"loss of function","opposite phenotype","mechanism"])
        add("ALTERNATIVE_EXPLANATION",f"The observed phenotype may arise through a parallel or downstream pathway rather than {primary}.",[primary,"redundancy","alternative pathway","downstream"])
        add("CONTEXT_DEPENDENCE",f"The proposed mechanism is restricted to particular models or developmental states.",[primary,"context dependence","model","developmental stage"])
    elif kind in {"clinical","treatment","intervention"}:
        add("FAILED_REPLICATION","Independent trials may show a null or conflicting treatment effect.",[primary,"randomized trial","null outcome","toxicity"])
        add("CONTEXT_DEPENDENCE","Treatment benefit may be restricted to dose, subgroup, or setting.",[primary,"subgroup","dose response","comparator"])
    elif kind in {"methodological","method","tool"}:
        add("METHODOLOGICAL_CHALLENGE","Performance may decline across datasets or depend strongly on analysis parameters.",[primary,"benchmark","failure mode","parameter sensitivity","reproducibility"])
        add("ALTERNATIVE_MARKER_OR_MECHANISM","A competing method may equal or outperform the proposed method.",[primary,"competing method","benchmark"])
    else:
        add("CONTEXT_DEPENDENCE","The reported relationship may not generalize across biological systems or conditions.",[primary,"context dependence","alternative model"])
        add("ALTERNATIVE_EXPLANATION","An alternative process may explain the observed relationship.",[primary,"alternative explanation","confounding"])
    if comparative and comparator:
        add("COMPARATOR_SUPPORT",f"{comparator} performs similarly to or better than {primary} in relevant conditions.",[primary,comparator,"direct comparison","functional outcome"])
    if rep.get("contrast_anchors"):
        co=", ".join(rep["contrast_anchors"][:6])
        alternative=next((x for x in intents if x["challenge_type"]=="ALTERNATIVE_EXPLANATION"),None)
        if alternative:
            alternative["counter_hypothesis"]+=f" Co-defining variables ({co}) may contribute to the observed strategy-level difference."
            alternative["search_concepts"]=list(dict.fromkeys(alternative["search_concepts"]+rep["contrast_anchors"]))
    # LLM-proposed confounds: something NOT named anywhere in the claim that a
    # domain expert would want checked -- e.g. a co-varying marker that could
    # account for the reported difference independent of the paper's own
    # explanation. These are leads to search for, never facts to assert: what
    # actually reaches the report still has to survive classify_sources'
    # evidence-only reasoning against real retrieved text, same as every other
    # source. See _apply_confound_expansion / _confound_candidates.
    # Slice to CONFOUND_MAX_MERGED_CANDIDATES (not a separate literal) so this
    # can never silently fall behind _confound_candidates()'s own cap again --
    # that's exactly what happened when the merged-candidate cap was raised
    # from 3 to 5 but this slice stayed at [:3]: a real, 2-of-3-samples-agreed
    # confound candidate (EPCR) ranked 4th and was silently dropped here
    # before a search for it was ever generated, even though it had already
    # survived the harder problem of being proposed by the LLM in the first
    # place.
    for candidate in rep.get("confound_candidates",[])[:CONFOUND_MAX_MERGED_CANDIDATES]:
        entity=candidate.get("entity","");rationale=candidate.get("rationale","")
        if not entity:continue
        versus=f" or {comparator}" if comparator else ""
        counter=f"{entity} may co-vary with {primary}{versus} in this system and could account for the observed difference independent of {primary} itself.{(' '+rationale) if rationale else ''}"
        add("CONFOUNDING_VARIABLE",counter,[entity,primary,comparator,"co-expression","confound"])
    # A marker claim alone already produces 5 base intents (4 marker-specific
    # + COMPARATOR_SUPPORT); the confound loop above can add up to
    # CONFOUND_MAX_MERGED_CANDIDATES more, so the cap here has to clear that
    # combined total or it would silently drop confound intents again, just
    # one step later than the slice above.
    return intents[:5+CONFOUND_MAX_MERGED_CANDIDATES]


def challenge_queries(rep,intents):
    primary=rep.get("subject") or (rep.get("subject_entities") or [""])[0]
    comparator=rep.get("comparator","")
    systems=rep.get("cell_type",[])
    system_short=next((x for x in ("HSC","HSPC","CD34+") if x in rep.get("important_synonyms",[])),systems[0] if systems else "")
    system_long=systems[0] if systems else next(iter(rep.get("model_system",[])),"")
    endpoints=rep.get("functional_endpoint",[])+rep.get("assay_readout",[])
    endpoint=endpoints[0] if endpoints else "functional outcome"
    culture=next((x for x in rep.get("important_synonyms",[]) if x in {"ex vivo culture","expansion","cultured","expanded"}),"")
    source=next(iter(rep.get("tissue",[])),"")
    queries=[]
    for intent in intents:
        typ=intent["challenge_type"]
        variants=[]
        if typ=="DIRECT_CONTRADICTION":variants=[[primary,system_long,endpoint],[primary,system_short,culture,"transplantation"],[primary,system_short,"phenotype function discordance"]]
        elif typ=="COMPARATOR_SUPPORT":variants=[[comparator,system_long,endpoint],[comparator,system_short,culture,"engraftment"],[primary,comparator,system_short]]
        elif typ=="CONTEXT_DEPENDENCE":variants=[[primary,system_short,source],[primary,system_short]+rep.get("temporal_context",[])[:1],[primary,system_short,culture,"culture conditions"]]
        elif typ=="ALTERNATIVE_MARKER_OR_MECHANISM":variants=[[culture,system_long,"functional marker"],["expanded",system_short,"enrichment marker","engraftment"],[system_short,"marker","transplantation",comparator]]
        elif typ=="CONFOUNDING_VARIABLE":
            confound_entity=next(iter(intent.get("search_concepts",[])),"")
            variants=[[confound_entity,system_long,endpoint],[confound_entity,primary,"co-expression"],[confound_entity,system_short,"marker"]]
        elif typ=="ALTERNATIVE_EXPLANATION":
            variants=[[primary,system_short,"cell state"],[primary,system_short,culture,"homing survival"],[primary,system_short,"phenotype function discordance"]]
            for co_variable in rep.get("contrast_anchors",[])[:6]:
                variants.extend([[co_variable,system_long,endpoint],[co_variable,system_short,culture,"functional enrichment"]])
        else:variants=[[primary,system_short,endpoint]]
        for index,parts in enumerate(variants,1):
            query=" ".join(dict.fromkeys(x for x in parts if x))[:240]
            if not query:continue
            biomedical=query.replace("hematopoietic","(hematopoietic OR haematopoietic)")
            co_variable=next((x for x in rep.get("contrast_anchors",[]) if _term_match(x,re.sub(r"[^a-z0-9]+"," ",query.casefold()),set(re.sub(r"[^a-z0-9]+"," ",query.casefold()).split()))),None) if typ=="ALTERNATIVE_EXPLANATION" else None
            queries.append({**intent,"variant_id":f'{intent["challenge_id"]}-Q{index}',"query":query,"provider_queries":{"PubMed":biomedical,"EuropePMC":biomedical,"OpenAlex":query,"Crossref":query},**({"alternative_attribution_anchor":co_variable} if co_variable else {})})
    return queries


def challenge_strength(sources,search_performed=True):
    credible=[s for s in sources if s.get("challenge_type") and s.get("relationship_class") in {"DIRECT_CONTRASTING","RELATED_CONTRASTING","CONTEXT_DEPENDENT"}]
    if not search_performed:return "INSUFFICIENT_TO_ASSESS"
    direct=[s for s in credible if s.get("relationship_class")=="DIRECT_CONTRASTING" and s.get("evidence_weight")=="FULL" and s.get("relationship_confidence",0)>=.7]
    quality=[s for s in credible if s.get("evidence_weight")=="FULL" and s.get("relationship_confidence",0)>=.6]
    if len(direct)>=2:return "STRONG"
    if direct or len(quality)>=2:return "MODERATE"
    if credible:return "LIMITED"
    return "NONE_IDENTIFIED"


def cited_dois(full_text, target_doi=None, limit=40):
    found=[]
    for value in re.findall(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+",full_text or "",re.I):
        value=value.rstrip(".,;)]}")
        if value.casefold() != str(target_doi or "").casefold() and value.casefold() not in {x.casefold() for x in found}: found.append(value)
    return found[:limit]


class EuropePMCRetriever:
    endpoint = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    def __init__(self, timeout=20): self.timeout = timeout
    def _search(self, query, limit, method):
        url=self.endpoint+"?"+urlencode({"query":query,"format":"json","pageSize":limit,"resultType":"core"})
        with urlopen(url,timeout=self.timeout) as response: payload=json.loads(response.read().decode("utf-8"))
        records = []
        for item in payload.get("resultList", {}).get("result", []):
            records.append({
                "title": item.get("title", ""), "authors": item.get("authorString", ""),
                "journal": item.get("journalTitle", ""), "year": int(item["pubYear"]) if str(item.get("pubYear", "")).isdigit() else None,
                "doi": item.get("doi"), "pmid": item.get("pmid"),
                "source_url": f"https://europepmc.org/article/MED/{item['pmid']}" if item.get("pmid") else item.get("doi"),
                "retrieval_method": method, "source_text": item.get("abstractText", ""),
                "publication_type": item.get("pubType", ""),
            })
        return records
    def search(self, query, limit, target_doi=None):
        prioritized=[]
        if target_doi:
            try:
                targets=self._search(f'DOI:"{target_doi}"',1,"Europe PMC target-paper identifier resolution")
                target_pmid=targets[0].get("pmid") if targets else None
                if target_pmid: prioritized=self._search(f'CITES:{target_pmid} AND ({query})',max(2,limit//2),"Europe PMC citing-paper claim search")
            except Exception: prioritized=[]
        independent=self._search(query,limit,"Europe PMC independent claim-specific search")
        unique={}
        for item in prioritized+independent:
            key=item.get("doi") or item.get("pmid") or item.get("title")
            if key and key not in unique: unique[key]=item
        return list(unique.values())[:limit]
    def cited_sources(self, dois, claim_query, limit):
        candidates=[]
        for doi in dois[:20]:
            candidates.extend(self._search(f'DOI:"{doi}"',1,"Reference cited by target paper"))
        wanted=set(x.casefold() for x in _terms(claim_query))
        candidates.sort(key=lambda x:len(wanted & set(t.casefold() for t in _terms((x.get("title") or "")+" "+(x.get("source_text") or "")))),reverse=True)
        return candidates[:limit]


def _lexical_classify(claim, source):
    """Conservative fallback: never infer support/contrast without explicit directional text."""
    body = source.get("evidence_text") or source.get("source_text", "")
    overlap = len(set(x.casefold() for x in _terms(claim)) & set(x.casefold() for x in _terms(body)))
    review = "review" in str(source.get("publication_type", "")).casefold()
    relationship = "REVIEW_OR_CONSENSUS" if review and overlap >= 2 else "MENTION_ONLY" if overlap >= 2 else "UNCLEAR"
    return relationship, min(.8, .25 + overlap * .08), body[:700]


def classify_sources(claim, sources, model="gpt-5"):
    """Classify only from retrieved source text; model memory is explicitly disallowed."""
    if not sources: return sources
    if not os.getenv("OPENAI_API_KEY"):
        return [dict(x, _classification=_lexical_classify(claim, x)) for x in sources]
    payload=[{"index":i,"title":x.get("title"),"year":x.get("year"),"source_text":(x.get("evidence_text") or x.get("source_text", ""))[:(16000 if x.get("full_text_mined") else 5000)]} for i,x in enumerate(sources)]
    prompt=("Classify each retrieved publication's relationship to the target claim using ONLY its supplied source_text. "
            "Do not use model memory, citation counts, journal prestige, or infer support from citation alone. If the text is insufficient use UNCLEAR or MENTION_ONLY. "
            "CONTEXT_DEPENDENT requires a relevant result whose difference plausibly depends on model/species/tissue/stage/dose/timepoint/assay. "
            "Evidence that a co-defining experimental variable is independently biologically important is not, by itself, a contradiction; treat it as contextual or supporting unless the supplied text actually conflicts with the target result. "
            f"Target claim: {claim}\nSources: {json.dumps(payload)}")
    schema={"type":"object","additionalProperties":False,"properties":{"items":{"type":"array","items":{"type":"object","additionalProperties":False,"properties":{"index":{"type":"integer"},"relationship":{"type":"string","enum":sorted(RELATIONSHIPS)},"relevant_summary":{"type":"string"},"confidence":{"type":"number","minimum":0,"maximum":1}},"required":["index","relationship","relevant_summary","confidence"]}}},"required":["items"]}
    try:
        parsed,_usage,_response_id=LLMClient().generate_structured(
            system_prompt="",
            user_prompt=prompt,
            schema=schema,
            schema_name="literature_relationships",
            model=model,
            reasoning_effort=None,
            task="literature_classification",
        )
        classified={x["index"]:x for x in parsed["items"]}
        result=[]
        for i,source in enumerate(sources):
            item=classified.get(i,{"relationship":"UNCLEAR","relevant_summary":"Source text was insufficient for classification.","confidence":0.2})
            result.append(dict(source,_classification=(item["relationship"],item["confidence"],item["relevant_summary"])))
        return result
    except Exception:
        return [dict(x, _classification=_lexical_classify(claim, x)) for x in sources]


def contextualize_claim(claim, sources, publication_year, provenance_provider="fixture", target_publication_date=None):
    year_match=re.search(r"(?:19|20)\d{2}",str(publication_year or ""))
    target_year=int(year_match.group()) if year_match else None
    enriched = []
    hypotheses=" ".join(x.get("hypothesis","") for contrast in claim.get("experimental_contrasts",[]) for x in contrast.get("potential_alternative_attributions",[]))
    classification_question=claim.get("claim", "")+(f" Experimental-attribution question: {hypotheses}" if hypotheses else "")
    classified_sources=sources if all(x.get("relationship_to_claim") in RELATIONSHIPS for x in sources) else classify_sources(classification_question, sources)
    for source in classified_sources:
        relationship, confidence, excerpt = source.get("_classification", _lexical_classify(claim.get("claim", ""), source))
        if source.get("relationship_to_claim") in RELATIONSHIPS:
            relationship=source["relationship_to_claim"]
        dimensions=source.get("relevance_dimensions",{})
        if source.get("evidence_level"):
            level=source["evidence_level"]
        elif source.get("relationship_to_claim") in RELATIONSHIPS and not source.get("retrieval_route"):
            level="DIRECT_CLAIM_EVIDENCE"
        elif source.get("retrieval_route")=="field_context":level="FIELD_CONTEXT"
        elif dimensions.get("model_anchor_matches") and dimensions.get("unique_anchor_matches") and len(dimensions.get("key_outcome_matches",[]))>=2:level="DIRECT_CLAIM_EVIDENCE"
        else:level="RELATED_SUPPORTING_EVIDENCE"
        if level=="FIELD_CONTEXT":relationship,confidence="MENTION_ONLY",min(confidence,.35)
        elif level=="RELATED_SUPPORTING_EVIDENCE" and relationship in {"MENTION_ONLY","UNCLEAR"} and (dimensions.get("experimental_driver_evidence") or source.get("source_type") in {"PRIMARY_EXPERIMENTAL","CLINICAL_TRIAL"}):relationship,confidence="SUPPORTING",min(.75,max(confidence,.65))
        elif level=="DIRECT_CLAIM_EVIDENCE" and relationship in {"MENTION_ONLY","UNCLEAR"} and dimensions.get("experimental_driver_evidence"):relationship,confidence="SUPPORTING",min(.85,max(confidence,.7))
        elif relationship=="MENTION_ONLY":confidence=min(confidence,.4)
        item = {k:v for k,v in source.items() if k not in {"source_text", "publication_type", "evidence_text"}}
        item.pop("_classification",None)
        if level=="FIELD_CONTEXT":relationship_class="FIELD_CONTEXT"
        elif relationship=="CONTEXT_DEPENDENT":relationship_class="CONTEXT_DEPENDENT"
        elif relationship in {"SUPPORTING","CONTRASTING"} and level=="DIRECT_CLAIM_EVIDENCE":relationship_class="DIRECT_"+relationship
        elif relationship in {"SUPPORTING","CONTRASTING"} and level=="RELATED_SUPPORTING_EVIDENCE":relationship_class="RELATED_"+relationship
        else:relationship_class="UNCLEAR"
        source_date=source.get("publication_date")
        source_year=source.get("year")
        if source_date and target_publication_date:temporal="HISTORICAL" if source_date<=target_publication_date else "SUBSEQUENT"
        elif source_year and target_year and int(source_year)<target_year:temporal="HISTORICAL"
        elif source_year and target_year and int(source_year)>target_year:temporal="SUBSEQUENT"
        elif source_year and target_year and int(source_year)==target_year:temporal="UNKNOWN_SAME_YEAR"
        else:temporal="UNKNOWN"
        item.update({"evidence_level":level,"relationship_class":relationship_class,"relationship_to_claim": relationship, "relationship_confidence": round(confidence, 2), "relevant_excerpt_or_summary": excerpt,"temporal_relationship":temporal})
        intent_type=source.get("challenge_intent_type")
        if intent_type and relationship_class in {"DIRECT_CONTRASTING","RELATED_CONTRASTING","CONTEXT_DEPENDENT"}:
            item["challenge_type"]="CONTEXT_SPECIFIC" if relationship_class=="CONTEXT_DEPENDENT" and intent_type=="CONTEXT_DEPENDENCE" else intent_type
        subtype=item.get("publication_subtype","UNKNOWN")
        abstract_subtypes={"CONFERENCE_ABSTRACT","MEETING_ABSTRACT","JOURNAL_SUPPLEMENT_ABSTRACT"}
        item["evidence_weight"]="ABSTRACT_ONLY" if subtype in abstract_subtypes else "FULL" if subtype=="FULL_ARTICLE" else "LIMITED"
        if subtype in abstract_subtypes:item["relationship_confidence"]=min(item["relationship_confidence"],.5)
        enriched.append(item)
    historical = [x for x in enriched if x.get("temporal_relationship")=="HISTORICAL"]
    subsequent = [x for x in enriched if x.get("temporal_relationship")=="SUBSEQUENT"]
    current = enriched
    direct=[x for x in current if x.get("evidence_level")=="DIRECT_CLAIM_EVIDENCE"]
    rels = {x["relationship_to_claim"] for x in direct}
    if "SUPPORTING" in rels and "CONTRASTING" in rels: alignment = "MIXED"
    elif "CONTRASTING" in rels: alignment = "CONTRADICTORY"
    elif "SUPPORTING" in rels: alignment = "CONSISTENT"
    else: alignment = "NOVEL_OR_UNRESOLVED"
    def block(items, historical=False):
        direct_items=[x for x in items if x.get("evidence_level")=="DIRECT_CLAIM_EVIDENCE"]
        relation_set = {x["relationship_to_claim"] for x in direct_items}
        if not items: status = "INSUFFICIENT_PRIOR_EVIDENCE" if historical else "INSUFFICIENT_EVIDENCE"
        elif "SUPPORTING" in relation_set and "CONTRASTING" in relation_set: status = "MIXED"
        elif "CONTRASTING" in relation_set: status = "CONTRADICTORY"
        elif "SUPPORTING" in relation_set: status = "CONSISTENT"
        else: status = "INSUFFICIENT_PRIOR_EVIDENCE" if historical else "INSUFFICIENT_EVIDENCE"
        counts={"direct_supporting":sum(x.get("evidence_level")=="DIRECT_CLAIM_EVIDENCE" and x["relationship_to_claim"]=="SUPPORTING" for x in items),"direct_contrasting":sum(x.get("evidence_level")=="DIRECT_CLAIM_EVIDENCE" and x["relationship_to_claim"]=="CONTRASTING" for x in items),"related_supporting":sum(x.get("evidence_level")=="RELATED_SUPPORTING_EVIDENCE" and x["relationship_to_claim"]=="SUPPORTING" for x in items),"related_contrasting":sum(x.get("evidence_level")=="RELATED_SUPPORTING_EVIDENCE" and x["relationship_to_claim"]=="CONTRASTING" for x in items),"field_context":sum(x.get("evidence_level")=="FIELD_CONTEXT" for x in items)}
        if not counts["direct_supporting"] and not counts["direct_contrasting"]:
            summary=f"Direct independent replication of this specific claim was not identified. {counts['related_supporting']+counts['related_contrasting']} related source(s) test the driver in a different context, and {counts['field_context']} source(s) provide component-level field context; neither substitutes for direct replication."
        else:summary="Direct evidence determines field alignment; related evidence informs generalizability at lower weight, and field context is interpretive only."
        return {"status":status, "summary":summary, "evidence_counts":counts,"all_sources":items,
                "supporting_sources":[x for x in items if x["relationship_to_claim"]=="SUPPORTING"],
                "contrasting_sources":[x for x in items if x["relationship_to_claim"]=="CONTRASTING"],
                "context_dependent_sources":[x for x in items if x["relationship_to_claim"]=="CONTEXT_DEPENDENT"],
                "field_context_sources":[x for x in items if x.get("evidence_level")=="FIELD_CONTEXT"],
                **({"review_sources":[x for x in items if x["relationship_to_claim"]=="REVIEW_OR_CONSENSUS"],} if not historical else {})}
    return {
        "claim_id":claim.get("claim_id"), "claim_text":claim.get("claim"), "experimental_contrasts":claim.get("experimental_contrasts",[]), "search_representation":search_representation(claim),
        "paper_evidence_strength":claim.get("evidence_strength", "insufficient").upper(),
        "historical_context":block(historical, True), "subsequent_context":block(subsequent), "current_context":block(current), "field_alignment":alignment,
        "external_evidence_strength":"LIMITED_RELATED" if not direct and any(x.get("evidence_level")=="RELATED_SUPPORTING_EVIDENCE" for x in current) else "INSUFFICIENT" if alignment=="NOVEL_OR_UNRESOLVED" else "MODERATE",
        "interpretation":"Related evidence supports generalizability but does not constitute direct replication." if not direct and any(x.get("evidence_level")=="RELATED_SUPPORTING_EVIDENCE" for x in current) else "Available external evidence does not justify overriding the paper's own evidence assessment.",
        "confidence":"LOW" if alignment=="NOVEL_OR_UNRESOLVED" else "MODERATE",
        "search_provenance":[{"query":query,"provider":provenance_provider,"retrieved_at":utcnow(),"results_retained":len(enriched)} for query in search_queries(search_representation(claim))],
    }


def _relevance(source, rep):
    text=((source.get("title") or "")+" "+(source.get("evidence_text") or source.get("source_text") or "")).casefold()
    tokens=set(x.casefold() for x in _terms(text))
    wanted=set(x.casefold() for x in rep.get("subject_entities",[])+_terms(rep.get("outcome",""))+_terms(" ".join(rep.get("model_system",[]))))
    score=len(tokens&wanted)*2+(3 if source.get("evidence_text") or source.get("source_text") else 0)
    if source.get("source_type") in {"PRIMARY_EXPERIMENTAL","CLINICAL_TRIAL","SYSTEMATIC_REVIEW","META_ANALYSIS","GUIDELINE_OR_CONSENSUS"}:score+=2
    if source.get("retrieval_route") in {"paper_reference","citing_paper"}:score+=1
    return score


def _normalized_identifier(value):return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)","",str(value or "").strip(),flags=re.I).casefold()
def _normalized_title(value):return re.sub(r"[^a-z0-9]+"," ",str(value or "").casefold()).strip()
def is_target_publication(source,metadata):
    for field in ("doi","pmid","pmcid","openalex_id"):
        if source.get(field) and metadata.get(field) and _normalized_identifier(source[field])==_normalized_identifier(metadata[field]):return True
    return bool(source.get("title") and metadata.get("title") and _normalized_title(source["title"])==_normalized_title(metadata["title"]))


def _term_match(term,text,tokens):
    normalized=re.sub(r"[^a-z0-9]+"," ",(term or "").casefold()).strip()
    if not normalized:return False
    if normalized in text:return True
    parts=[x for x in normalized.split() if len(x)>2 and x not in {"human","patient","derived","single","post","pre"}]
    return len(parts)>=2 and all(x in tokens for x in parts)


def _process_component_evidence(source,rep,text,contexts,outcomes,key_outcomes):
    """Identify related, never direct, experimental evidence for non-driver process claims."""
    if rep.get("requires_driver_anchor") or source.get("retrieval_route")=="field_context":return None
    claim_text=(rep.get("claim_text") or "").casefold()
    groups={
        "multiciliated_cell":{"mcc","mccs","multiciliate","multiciliated","multiciliogenesis"},
        "cell_cycle":{"cell cycle","cell-cycle","g1","s-like","g2","mitotic"},
        "centriole_biogenesis":{"centriole","centrioles","deuterosome","amplification"},
        "ciliogenesis":{"cilia","ciliary","ciliogenesis"},
        "differentiation":{"differentiate","differentiating","differentiation"},
        "transcriptional_regulation":{"transcription","transcriptional","repress","activate","e2f"},
    }
    def present(words,value):return any(re.search(r"\b"+re.escape(word)+r"\b",value) for word in words)
    claim_groups={name for name,words in groups.items() if present(words,claim_text)}
    source_groups={name for name,words in groups.items() if present(words,text)}
    shared=sorted(claim_groups&source_groups)
    process_overlap="multiciliated_cell" in shared
    mechanisms=sorted(source_groups&{"cell_cycle","centriole_biogenesis","ciliogenesis","transcriptional_regulation"})
    experimental=source.get("source_type") in {"PRIMARY_EXPERIMENTAL","CLINICAL_TRIAL"} or (
        source.get("publication_subtype") in {"FULL_ARTICLE","PREPRINT"} and any(x in text for x in ("we show","we found","we demonstrate","knockout","inhibition","overexpression","required for","controls entry")))
    outcome_overlap=bool(key_outcomes or len(outcomes)>=2 or "cell_cycle" in shared or "ciliogenesis" in shared)
    if experimental and process_overlap and mechanisms and outcome_overlap and (contexts or "multiciliated_cell" in shared):
        return {"process_overlap_matches":shared,"mechanistic_component_matches":mechanisms,"substantive_experimental_evidence":True}
    return None


def scientific_relevance(source,rep):
    evidence=source.get("evidence_text") or source.get("source_text") or ""
    title=source.get("title") or ""; text=re.sub(r"[^a-z0-9]+"," ",(title+" "+evidence).casefold()).strip(); tokens=set(text.split())
    anchors=[x for x in rep.get("anchor_terms",[]) if _term_match(x,text,tokens)]
    specific_anchors=[x for x in rep.get("specific_anchor_terms",[]) if _term_match(x,text,tokens)]
    rare_anchors=[x for x in rep.get("rare_anchor_terms",[]) if _term_match(x,text,tokens)]
    unique_anchors=[x for x in rep.get("unique_anchor_terms",[]) if _term_match(x,text,tokens)]
    model_anchors=[x for x in rep.get("model_anchor_terms",[]) if _term_match(x,text,tokens)]
    contexts=[x for x in rep.get("context_terms",[]) if _term_match(x,text,tokens)]
    outcomes=[x for x in rep.get("outcome_terms",[]) if _term_match(x,text,tokens)]
    key_outcomes=[x for x in rep.get("key_outcome_terms",[]) if _term_match(x,text,tokens)]
    components=rep.get("claim_components",{})
    canonical_driver=components.get("driver",""); driver_matches=[canonical_driver] if canonical_driver and _term_match(canonical_driver,text,tokens) else []
    for alias in components.get("driver_aliases",[]):
        if _term_match(alias,text,tokens) and (not components.get("alias_context_terms") or any(_term_match(x,text,tokens) for x in components.get("alias_context_terms",[]))):driver_matches.append(alias)
    downstream_matches=[x for x in components.get("downstream_entities",[]) if _term_match(x,text,tokens)]
    molecular_matches=[x for x in components.get("molecular_effect_terms",[]) if _term_match(x,text,tokens)]
    perturbation_matches=[x for x in ("loss","deficiency","deficient","mutation","mutant","knockout","knockdown","haploinsufficiency","deletion","inactivation","inhibited","perturbation") if x in tokens]
    developmental_matches=[x for x in ("neural","neuronal","neurogenesis","progenitor","progenitors","development","developmental","differentiation","lineage","gliogenesis") if x in tokens]
    wrong_context_matches=[x for x in ("cancer","carcinoma","tumor","tumour","tumorigenesis","leukemia","lymphoma","medulloblastoma") if x in tokens and x not in set(y.casefold() for y in _terms(rep.get("outcome","")))]
    dimensions=sum(bool(x) for x in (anchors,contexts,outcomes))
    route=source.get("retrieval_route","claim_search")
    anchor_words={word for anchor in specific_anchors for word in re.sub(r"[^a-z0-9]+"," ",anchor.casefold()).split()}
    independent_contexts=[x for x in contexts if re.sub(r"[^a-z0-9]+"," ",x.casefold()).strip() not in anchor_words]
    details={"driver_matches":driver_matches,"driver_perturbation_matches":perturbation_matches,"developmental_context_matches":developmental_matches,"wrong_biological_context_matches":wrong_context_matches,"molecular_effect_matches":molecular_matches,"downstream_entity_matches":downstream_matches,"anchor_matches":anchors,"specific_anchor_matches":specific_anchors,"rare_anchor_matches":rare_anchors,"unique_anchor_matches":unique_anchors,"model_anchor_matches":model_anchors,"context_matches":contexts[:8],"independent_context_matches":independent_contexts[:8],"outcome_matches":outcomes[:8],"key_outcome_matches":key_outcomes[:8],"matched_dimensions":dimensions}
    if not evidence.strip():return False,0,"INSUFFICIENT_EVIDENCE_TEXT",details
    if wrong_context_matches:return False,0,"WRONG_BIOLOGICAL_CONTEXT",details
    if source.get("challenge_intent_type")=="CONFOUNDING_VARIABLE" and source.get("confound_entity"):
        entity_terms=[t for t in re.split(r"[,/()]+| or ",source["confound_entity"]) if t.strip()]
        entity_match=any(_term_match(t,text,tokens) for t in entity_terms)
        system_matches=[x for x in dict.fromkeys(rep.get("context_terms",[])+rep.get("outcome_terms",[])+list(rep.get("cell_type",[]))) if _term_match(x,text,tokens)]
        details["confound_entity_match"]=entity_match;details["confound_system_matches"]=system_matches[:8]
        if entity_match and system_matches:
            details["suggested_evidence_level"]="RELATED_SUPPORTING_EVIDENCE"
            return True,6+len(system_matches)*2,None,details
        if not entity_match:return False,0,"CONFOUND_ENTITY_NOT_DISCUSSED",details
        return False,len(system_matches),"WRONG_BIOLOGICAL_CONTEXT",details
    if rep.get("requires_driver_anchor") and not driver_matches:
        if downstream_matches and (molecular_matches or len(key_outcomes)>=2):
            details["suggested_evidence_level"]="FIELD_CONTEXT"
            return True,len(downstream_matches)*3+len(molecular_matches)*2+len(key_outcomes),None,details
        return False,len(downstream_matches),"NO_DRIVER_MATCH",details
    if rep.get("requires_driver_anchor") and driver_matches and (not perturbation_matches or not developmental_matches):
        if molecular_matches or len(key_outcomes)>=2:
            details["suggested_evidence_level"]="FIELD_CONTEXT"
            return True,len(driver_matches)*3+len(molecular_matches)+len(developmental_matches),None,details
        return False,len(driver_matches),"WRONG_BIOLOGICAL_CONTEXT",details
    component_evidence=_process_component_evidence(source,rep,text,contexts,outcomes,key_outcomes)
    if component_evidence:
        details.update(component_evidence);details["suggested_evidence_level"]="RELATED_SUPPORTING_EVIDENCE";details["experimental_driver_evidence"]=True
        return True,8+len(component_evidence["process_overlap_matches"])*2+len(component_evidence["mechanistic_component_matches"]),None,details
    if route=="field_context":
        if len(specific_anchors)<2:return False,len(specific_anchors)*2,"GENERIC_TERM_MATCH_ONLY",details
    elif not driver_matches and rep.get("unique_anchor_terms") and not unique_anchors:
        reason="CITATION_NOT_CLAIM_RELEVANT" if route in {"paper_reference","citing_paper"} else "NO_ANCHOR_OVERLAP"
        return False,len(rare_anchors)*2,reason,details
    elif not rare_anchors:
        reason="CITATION_NOT_CLAIM_RELEVANT" if route in {"paper_reference","citing_paper"} else "GENERIC_TERM_MATCH_ONLY"
        return False,len(contexts)+len(outcomes),reason,details
    if not model_anchors and len(independent_contexts)<2:
        if driver_matches and len(molecular_matches)+len(key_outcomes)>=2:details["suggested_evidence_level"]="RELATED_SUPPORTING_EVIDENCE"
        else:return False,len(specific_anchors)*3,"WRONG_MODEL",details
    if len(key_outcomes)<2:
        reason="CITATION_NOT_CLAIM_RELEVANT" if route in {"paper_reference","citing_paper"} else "WRONG_OUTCOME"
        return False,len(specific_anchors)*3+len(contexts),reason,details
    score=len(specific_anchors)*6+len(anchors)*2+len(contexts)*2+len(outcomes)*2
    if driver_matches:
        details["suggested_evidence_level"]="DIRECT_CLAIM_EVIDENCE" if model_anchors and len(key_outcomes)>=2 else "RELATED_SUPPORTING_EVIDENCE"
        details["experimental_driver_evidence"]=bool(perturbation_matches and developmental_matches)
    return True,score,None,details


def _claim_search_expansion(rep, model=None):
    """Ask the LLM to widen a claim's literature search beyond exact wording.

    search_representation() is a pure regex heuristic: it extracts entities,
    anchors, and outcome terms straight from the claim's own phrasing. Real
    papers rarely use that exact phrasing, so claims are routinely retrieved
    as "no relevant work found" even when directly relevant literature
    exists under different terminology (a gene's other symbol, an
    abbreviation, a synonym for the outcome). This asks the LLM to suggest
    additional driver aliases, outcome synonyms, and search queries.

    Strictly additive and best-effort: on any failure (no API key, a
    network/model error, a malformed response) it returns an empty
    expansion and retrieval falls back to exactly the pre-existing
    heuristic behavior. It never overrides or removes anything
    search_representation() already extracted.
    """
    empty = {"driver_aliases": [], "synonyms": [], "queries": []}
    if not os.getenv("OPENAI_API_KEY"):
        return empty
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "driver_aliases": {"type": "array", "items": {"type": "string"}, "maxItems": 6},
            "synonyms": {"type": "array", "items": {"type": "string"}, "maxItems": 8},
            "queries": {"type": "array", "items": {"type": "string"}, "maxItems": 4},
        },
        "required": ["driver_aliases", "synonyms", "queries"],
    }
    components = rep.get("claim_components", {})
    driver = components.get("driver", "")
    prompt = (
        "A scientific claim below will be searched against biomedical literature "
        "databases (PubMed, Europe PMC, OpenAlex, Crossref) using a regex-derived query. "
        "That heuristic can miss literature that uses different terminology for the same "
        "biology. Read the claim and help widen the search WITHOUT changing what it asserts.\n\n"
        f"Claim: {rep.get('claim_text','')}\n"
        f"Heuristically extracted driver/subject entity: {driver or '(none identified)'}\n"
        f"Model system(s): {', '.join(rep.get('model_system', [])) or '(none identified)'}\n"
        f"Outcome/readout: {rep.get('outcome','')}\n\n"
        "Return JSON with:\n"
        "driver_aliases: alternate names, official gene/protein symbols, or abbreviations "
        "that refer to the EXACT SAME driver/subject entity above -- never a different gene, "
        "pathway, cell type, or mechanism. Empty list if no meaningful alias exists or none "
        "was identified.\n"
        "synonyms: alternate phrasings biomedical authors use for this claim's outcome, "
        "process, or assay (an abbreviation, a formal vs. informal term, a British vs. "
        "American spelling).\n"
        "queries: up to 4 concise search-engine query strings (3-8 words each) most likely to "
        "surface literature directly testing this specific claim."
    )
    try:
        parsed, _usage, _response_id = LLMClient().generate_structured(
            system_prompt="",
            user_prompt=prompt,
            schema=schema,
            schema_name="claim_search_expansion",
            model=model,
            reasoning_effort=None,
            task="literature_query_expansion",
        )
    except Exception:
        return empty
    return {
        "driver_aliases": [str(x).strip() for x in parsed.get("driver_aliases", []) if str(x).strip()][:6],
        "synonyms": [str(x).strip() for x in parsed.get("synonyms", []) if str(x).strip()][:8],
        "queries": [str(x).strip() for x in parsed.get("queries", []) if str(x).strip()][:4],
    }


CONFOUND_SAMPLE_COUNT = 3
CONFOUND_MAX_CANDIDATES_PER_SAMPLE = 4
CONFOUND_MAX_MERGED_CANDIDATES = 5


def _confound_entity_variants(entity):
    """Split an entity string into its alternate-name tokens for fuzzy matching.

    Mirrors the splitting scientific_relevance() already applies to a
    retrieved source's confound_entity tag (comma/slash/parens/" or "), so
    "EPCR" and "PROCR (EPCR, CD201)" are recognized as the same candidate
    even though two independent LLM samples phrased it differently.
    """
    return {p.strip().casefold() for p in re.split(r"[,/()]+| or ", entity) if p.strip()}


def _confound_candidates_single_sample(rep, subject, comparator, system, model):
    """One LLM sample of candidate confounds. Returns [] on any failure."""
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "candidates": {
                "type": "array",
                "maxItems": CONFOUND_MAX_CANDIDATES_PER_SAMPLE,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "entity": {"type": "string"},
                        "rationale": {"type": "string"},
                    },
                    "required": ["entity", "rationale"],
                },
            },
        },
        "required": ["candidates"],
    }
    prompt = (
        "A paper makes a claim comparing a subject against a comparator in a specific biological "
        "system. Before searching the literature, help identify what an expert reviewer would "
        "check that this specific comparison might be missing.\n\n"
        f"Claim: {rep.get('claim_text','')}\n"
        f"Subject being tested: {subject}\n"
        f"Compared against: {comparator or '(no explicit comparator identified)'}\n"
        f"Biological system: {system}\n\n"
        f"List up to {CONFOUND_MAX_CANDIDATES_PER_SAMPLE} OTHER markers, receptors, pathways, or "
        "mechanisms -- NOT already named above -- that published literature has independently "
        "associated with this exact biological system and outcome, and that could plausibly "
        "co-vary with the subject or comparator. The goal is a candidate confound: something that "
        "could account for the observed difference independent of the paper's own explanation, "
        "well-established enough that a domain expert would want it checked against real "
        "literature. Do not assert it applies here -- this is a search lead, not a conclusion. If "
        "nothing specific and well-established comes to mind, return an empty list rather than "
        "guessing generically.\n\n"
        "For each candidate return:\n"
        "entity: its name or symbol, usable as a literature search term.\n"
        "rationale: one sentence on why it is a plausible confound for THIS comparison specifically."
    )
    try:
        parsed, _usage, _response_id = LLMClient().generate_structured(
            system_prompt="",
            user_prompt=prompt,
            schema=schema,
            schema_name="confound_candidates",
            model=model,
            reasoning_effort=None,
            task="literature_confound_expansion",
        )
    except Exception:
        return []
    focal = {subject.casefold().rstrip("+"), comparator.casefold().rstrip("+")}
    candidates = []
    for item in parsed.get("candidates", []):
        entity = str(item.get("entity", "")).strip()
        rationale = str(item.get("rationale", "")).strip()
        if entity and entity.casefold().rstrip("+") not in focal:
            candidates.append({"entity": entity, "rationale": rationale})
    return candidates[:CONFOUND_MAX_CANDIDATES_PER_SAMPLE]


def _confound_candidates(rep, model=None, samples=None):
    """Ask an LLM (repeatedly) what else -- not named anywhere in this claim --
    is known in this exact biological system to correlate with the claim's
    subject or comparator, and so could plausibly confound the comparison.

    This is the direct answer to "the model would need to know EPCR is worth
    checking against an ITGA3 vs CD49f comparison before it ever searches for
    it": search_representation() only ever extracts entities that already
    appear in the claim's own text, so a real confound the paper never names
    (a different marker known from other work on the same cell type) would
    otherwise never generate a query at all. The result is never treated as a
    fact -- see challenge_intents' CONFOUNDING_VARIABLE branch -- only as a
    lead worth actually searching for; a real answer still has to survive
    classify_sources' evidence-only reasoning like anything else.

    A single LLM sample is unreliable here: which well-established confound a
    model names first is somewhat random from one run to the next (e.g. it
    might propose EPCR on one run and CXCR4 on the next, both defensible).
    To make a genuinely well-known confound show up more reliably, this asks
    the same question CONFOUND_SAMPLE_COUNT times independently and merges
    the results, clustering candidates that name the same entity under
    different aliases (via _confound_entity_variants) and ranking clusters by
    how many of the independent samples proposed them -- an entity multiple
    samples converge on independently is a stronger signal that it is a
    well-established, worth-checking confound than one only a single sample
    guessed. Ties and singletons are kept (a real confound can still be
    correct even if only one sample names it) but ranked behind anything with
    multi-sample agreement, and the merged list is capped at
    CONFOUND_MAX_MERGED_CANDIDATES.

    Strictly additive and best-effort: with no API key, no subject/system to
    ground the question, or every sample failing (network/model error,
    malformed response), this returns an empty list.
    """
    if not os.getenv("OPENAI_API_KEY"):
        return []
    subject = rep.get("subject") or next(iter(rep.get("subject_entities", [])), "")
    system = next(iter(rep.get("cell_type", [])), "") or next(iter(rep.get("model_system", [])), "")
    if not subject or not system:
        return []
    comparator = rep.get("comparator", "")

    clusters = []
    for _ in range(max(1, samples if samples is not None else CONFOUND_SAMPLE_COUNT)):
        for candidate in _confound_candidates_single_sample(rep, subject, comparator, system, model):
            tokens = _confound_entity_variants(candidate["entity"])
            if not tokens:
                continue
            cluster = next((c for c in clusters if c["tokens"] & tokens), None)
            if cluster is None:
                clusters.append({
                    "tokens": tokens,
                    "entity": candidate["entity"],
                    "rationales": [candidate["rationale"]] if candidate["rationale"] else [],
                    "proposed_by_samples": 1,
                })
                continue
            cluster["tokens"] |= tokens
            cluster["proposed_by_samples"] += 1
            if len(candidate["entity"]) > len(cluster["entity"]):
                cluster["entity"] = candidate["entity"]
            if candidate["rationale"] and candidate["rationale"] not in cluster["rationales"]:
                cluster["rationales"].append(candidate["rationale"])

    clusters.sort(key=lambda c: -c["proposed_by_samples"])
    return [
        {
            "entity": cluster["entity"],
            "rationale": " ".join(cluster["rationales"][:2]),
            "proposed_by_samples": cluster["proposed_by_samples"],
        }
        for cluster in clusters[:CONFOUND_MAX_MERGED_CANDIDATES]
    ]


def _apply_confound_expansion(rep, model=None):
    """Merge LLM-proposed confound candidates into rep, in place, and return it.

    Called from build_claim_context() only when a real retriever is in play
    (see _apply_claim_search_expansion for why), so the pure heuristic
    functions and their unit tests stay deterministic and network-free.
    """
    rep["confound_candidates"] = _confound_candidates(rep, model=model)
    return rep


def _apply_claim_search_expansion(rep, model=None):
    """Merge an LLM-suggested search expansion into rep, in place, and return it.

    Only ever adds terms on top of what search_representation() produced;
    called from build_claim_context() so the pure heuristic functions
    (search_representation, scientific_relevance, and their unit tests)
    remain untouched and deterministic.
    """
    expansion = _claim_search_expansion(rep, model=model)
    components = rep.setdefault("claim_components", {})
    if expansion["driver_aliases"]:
        components["driver_aliases"] = list(dict.fromkeys(components.get("driver_aliases", []) + expansion["driver_aliases"]))
        components["driver_terms"] = list(dict.fromkeys(components.get("driver_terms", []) + expansion["driver_aliases"]))
    if expansion["synonyms"]:
        rep["important_synonyms"] = list(dict.fromkeys(rep.get("important_synonyms", []) + expansion["synonyms"]))
        rep["outcome_terms"] = list(dict.fromkeys(rep.get("outcome_terms", []) + expansion["synonyms"]))[:32]
        rep["context_terms"] = list(dict.fromkeys(rep.get("context_terms", []) + expansion["synonyms"]))[:32]
        rep["key_outcome_terms"] = list(dict.fromkeys(rep.get("key_outcome_terms", []) + [x for x in expansion["synonyms"] if len(x) >= 7]))[:28]
    rep["llm_suggested_queries"] = expansion["queries"]
    return rep


def _enrich_with_full_text(sources, rep, fetcher, top_n=FULLTEXT_TOP_N):
    """Fetch full text for the most relevant open-access candidates, in place.

    Strictly additive: replaces evidence_text with a fuller excerpt (abstract +
    full text, bounded) only for sources where the fetch succeeds, so
    classify_sources -- and the "what this source found" summary it produces --
    sees more than an abstract for exactly the sources most likely to matter.
    Only attempted for a source Europe PMC does not explicitly flag as
    subscription-required (``is_open_access`` False): a closed-access record's
    PDF will not be publicly downloadable, so there is no point spending a
    request on it. A source without a PMCID, or where the fetch fails or the
    article yields no usable body text, is left completely untouched -- it
    keeps going through the pipeline exactly as it did before this existed.
    """
    if not fetcher:
        return sources
    ranked = sorted(range(len(sources)), key=lambda i: sources[i].get("scientific_relevance_score", 0), reverse=True)
    attempted = 0
    for index in ranked:
        if attempted >= top_n:
            break
        source = sources[index]
        pmcid = source.get("pmcid")
        if not pmcid or source.get("is_open_access") is False:
            continue
        attempted += 1
        source["full_text_fetch_attempted"] = True
        try:
            parsed = fetcher.fetch_full_text(pmcid)
        except Exception:
            parsed = None
        if not parsed or not parsed.get("body_text"):
            continue
        abstract = source.get("evidence_text") or source.get("source_text") or ""
        source["evidence_text"] = (abstract + " " + parsed["body_text"])[:9000]
        source["full_text_mined"] = True
    return sources


def build_claim_context(claims_package, evidence, policy="targeted", retriever=None, full_text="", cache_dir=None):
    paper_id=claims_package.get("paper_id", "")
    metadata=evidence.get("paper_metadata", {})
    selected=select_major_claims(claims_package.get("claims", []), policy)
    year_match=re.search(r"(?:19|20)\d{2}",str(metadata.get("year") or "")); publication_year=int(year_match.group()) if year_match else None
    output={"schema_version":SCHEMA_VERSION,"paper_id":paper_id,"literature_context_policy":policy,"retrieval_date":utcnow(),"historical_window_years":0,"historical_cutoff_year":publication_year,"status":"off" if policy=="off" else "complete","claims":[],"warnings":[]}
    if policy == "off": return output
    retriever=retriever or configured_retriever(cache_dir or Path("literature_context/provider_cache"))
    per_claim=8 if policy=="targeted" else 16
    fetcher=FullTextFetcher(cache=retriever.cache) if FULLTEXT_ENABLED and isinstance(retriever,CompositeLiteratureRetriever) else None
    paper_citations=cited_dois(full_text,metadata.get("doi"))
    graph=retriever.citation_graph(metadata.get("doi"),per_claim*2) if isinstance(retriever,CompositeLiteratureRetriever) else {"target":None,"references":[],"citations":[]}
    target_publication_date=metadata.get("publication_date") or (graph.get("target") or {}).get("publication_date")
    output["target_publication_date"]=target_publication_date
    for claim in selected:
        rep=search_representation(claim)
        if isinstance(retriever,CompositeLiteratureRetriever):_apply_confound_expansion(rep)
        intents=challenge_intents(rep); challenge_searches=challenge_queries(rep,intents)
        diagnostics={"claim_id":claim.get("claim_id"),"queries":[],"retrieved_candidates":0,"deduplicated_candidates":0,"rejected_candidates":[],"challenge_near_misses":[],"retained_sources":0,"retained_field_context":0,"challenge_queries":challenge_searches,"challenge_raw_hits":0,"challenge_provider_hits_raw":0,"challenge_hits_after_query_dedup":0,"challenge_unique_candidates_global":0,"challenge_unique_candidates":0,"challenge_candidates_classified":0,"challenge_retained_sources":0,"challenge_sources_by_type":{},"confound_candidates_generated":len(rep.get("confound_candidates",[])),"confound_candidates":rep.get("confound_candidates",[])}
        try:
            if isinstance(retriever,CompositeLiteratureRetriever):
                candidates=list(graph["references"])+list(graph["citations"])
                _apply_claim_search_expansion(rep)
                queries=list(dict.fromkeys(search_queries(rep)+rep.get("llm_suggested_queries",[])))[:6]
                broad_queries=field_context_queries(rep);component_queries=component_context_queries(rep)
                diagnostics["queries"]=queries+[review_query(rep)]+broad_queries+component_queries
                for query in queries[:4]:candidates.extend(retriever.search(query,per_claim,route="claim_search"))
                candidates.extend(retriever.search(review_query(rep),max(3,per_claim//2),source_types=["SYSTEMATIC_REVIEW","META_ANALYSIS","GUIDELINE_OR_CONSENSUS","NARRATIVE_REVIEW"],route="field_context"))
                for query in broad_queries[:2]:candidates.extend(retriever.search(query,max(3,per_claim//2),route="field_context"))
                for query in component_queries[:4]:candidates.extend(retriever.search(query,max(3,per_claim//2),route="component_context"))
                if rep.get("claim_type")=="clinical":candidates.extend(retriever.search(queries[1] if len(queries)>1 else queries[0] if queries else search_query(rep),max(3,per_claim//2),route="clinical_registry"))
                challenge_candidates=[]
                for challenge in challenge_searches:
                    found,raw_hits,provider_counts=retriever.search_provider_queries(challenge.get("provider_queries",{"default":challenge["query"]}),max(3,per_claim//2),route="critical_challenge")
                    diagnostics["challenge_provider_hits_raw"]+=raw_hits
                    challenge["provider_hit_counts"]=provider_counts
                    for source in found:
                        source["literature_task"]="critical_challenge";source["challenge_intent_id"]=challenge["challenge_id"];source["challenge_intent_type"]=challenge["challenge_type"];source["challenge_intent_ids"]=[challenge["challenge_id"]];source["challenge_intent_types"]=[challenge["challenge_type"]];source["counter_hypothesis"]=challenge["counter_hypothesis"]
                        if challenge["challenge_type"]=="CONFOUNDING_VARIABLE":source["confound_entity"]=next(iter(challenge.get("search_concepts",[])),"")
                        if challenge.get("alternative_attribution_anchor"):source["alternative_attribution_anchor"]=challenge["alternative_attribution_anchor"]
                        for entry in source.get("retrieval_provenance",[]):entry.update({"challenge_intent_id":challenge["challenge_id"],"challenge_type":challenge["challenge_type"],"query_variant":challenge["variant_id"]})
                    challenge_candidates.extend(found)
                diagnostics["challenge_hits_after_query_dedup"]=len(challenge_candidates)
                diagnostics["challenge_raw_hits"]=len(challenge_candidates)
                diagnostics["challenge_unique_candidates_global"]=len(deduplicate_sources(challenge_candidates))
                diagnostics["challenge_unique_candidates"]=diagnostics["challenge_unique_candidates_global"]
                candidates.extend(challenge_candidates)
                diagnostics["retrieved_candidates"]=len(candidates)
                candidates=deduplicate_sources(candidates); diagnostics["deduplicated_candidates"]=len(candidates)
                accepted=[]
                for source in candidates:
                    if is_target_publication(source,metadata):
                        diagnostics["rejected_candidates"].append({"title":source.get("title"),"year":source.get("year"),"doi":source.get("doi"),"pmid":source.get("pmid"),"pmcid":source.get("pmcid"),"retrieval_route":source.get("retrieval_route"),"reason":"TARGET_PUBLICATION","relevance_dimensions":{}})
                        continue
                    keep,score,reason,details=scientific_relevance(source,rep)
                    if not keep and source.get("retrieval_route")=="component_context":
                        body=((source.get("title") or "")+" "+(source.get("source_text") or "")).casefold()
                        matched=[x for x in rep.get("literature_decomposition",{}).get("biological_components",[]) if len(set(_terms(x.casefold()))&set(_terms(body)))>=2]
                        if matched and len(_terms(body))>=12:
                            keep=True;score=max(score,16);reason=None;details={**details,"suggested_evidence_level":"FIELD_CONTEXT","component_matches":matched}
                    source["scientific_relevance_score"]=score; source["relevance_dimensions"]=details
                    if keep:
                        source["evidence_level"]=details.get("suggested_evidence_level") or ("FIELD_CONTEXT" if source.get("retrieval_route")=="field_context" else "RELATED_SUPPORTING_EVIDENCE")
                        if source.get("retrieval_route")=="component_context":
                            body=((source.get("title") or "")+" "+(source.get("source_text") or "")).casefold()
                            source["context_class"]="MODEL_SYSTEM_CONTEXT" if re.search(r"ipsc|reprogram",body) else "RELATED_MECHANISTIC_CONTEXT" if re.search(r"proteostas|unfolded protein|upr|mitochond",body) else "FIELD_CONTEXT"
                        if source["evidence_level"]=="FIELD_CONTEXT" and source.get("retrieval_route")!="field_context":source["retrieval_route_original"]=source.get("retrieval_route");source["retrieval_route"]="field_context"
                        accepted.append(source)
                    else:
                        rejected={"title":source.get("title"),"year":source.get("year"),"doi":source.get("doi"),"pmid":source.get("pmid"),"pmcid":source.get("pmcid"),"retrieval_route":source.get("retrieval_route"),"reason":reason,"relevance_score":score,"relevance_confidence":details.get("confidence"),"relevance_dimensions":details,"retrieval_provenance":source.get("retrieval_provenance",[]),"challenge_classification_attempted":False}
                        diagnostics["rejected_candidates"].append(rejected)
                        if any(x.get("route")=="critical_challenge" for x in source.get("retrieval_provenance",[])):diagnostics["challenge_near_misses"].append(rejected)
                diagnostics["challenge_near_misses"]=sorted(diagnostics["challenge_near_misses"],key=lambda x:x.get("relevance_score",0),reverse=True)[:20]
                accepted.sort(key=lambda x:x["scientific_relevance_score"],reverse=True); sources=accepted[:per_claim]
                sources=_enrich_with_full_text(sources,rep,fetcher)
                diagnostics["retained_sources"]=len(sources); diagnostics["retained_field_context"]=sum(x.get("retrieval_route")=="field_context" for x in sources)
            else:
                sources=retriever.search(search_query(rep),per_claim)
        except Exception as exc:
            output["status"]="incomplete"; output["warnings"].append(f"{claim.get('claim_id')}: external retrieval unavailable ({type(exc).__name__})"); sources=[]
        provider_name="composite" if isinstance(retriever,CompositeLiteratureRetriever) else "fixture" if retriever.__class__.__name__.casefold().startswith("fixture") else getattr(retriever,"name",retriever.__class__.__name__)
        item=contextualize_claim(claim,sources,metadata.get("year"),provider_name,target_publication_date)
        diagnostics["full_text_fetch_attempts"]=sum(1 for s in sources if s.get("full_text_fetch_attempted"))
        diagnostics["full_text_mined_sources"]=sum(1 for s in sources if s.get("full_text_mined"))
        item["challenge_intents"]=intents
        item["counter_hypotheses"]=[x["counter_hypothesis"] for x in intents]
        challenge_sources=[s for s in item.get("current_context",{}).get("all_sources",[]) if s.get("challenge_type")]
        diagnostics["challenge_candidates_classified"]=sum(any(p.get("route")=="critical_challenge" for p in s.get("retrieval_provenance",[])) for s in sources)
        item["challenge_evidence"]=challenge_sources
        if diagnostics.get("challenge_raw_hits",0)>0:available=True
        elif isinstance(retriever,CompositeLiteratureRetriever):
            failed={x.split(":",1)[0] for x in retriever.warnings};available=any(provider.name not in failed for provider in retriever.providers if provider.name!="ClinicalTrials.gov")
        else:available=True
        item["challenge_search_status"]="performed" if challenge_searches and available else "unavailable" if challenge_searches else "not_performed"
        item["challenge_strength"]=challenge_strength(challenge_sources,bool(challenge_searches and available))
        diagnostics["challenge_retained_sources"]=len(challenge_sources)
        for source in challenge_sources:diagnostics["challenge_sources_by_type"][source["challenge_type"]]=diagnostics["challenge_sources_by_type"].get(source["challenge_type"],0)+1
        item["retrieval_diagnostics"]=diagnostics
        if not sources: item["interpretation"]="External literature contextualization was incomplete for this claim." if output["status"]=="incomplete" else "Insufficient external evidence; the claim remains novel or unresolved rather than contradicted."
        output["claims"].append(item)
    if any(is_target_publication(source,metadata) for item in output["claims"] for source in item.get("current_context",{}).get("all_sources",[])):raise AssertionError("Target publication entered external evidence")
    return output


def retrieval_manifest(result,retriever):
    sources=[x for claim in result.get("claims",[]) for x in claim.get("current_context",{}).get("all_sources",[])]
    warning_providers=sorted({x.split(":",1)[0] for x in getattr(retriever,"warnings",[])})
    queried=sorted({x.get("provider") for x in getattr(retriever,"queries",[]) if x.get("provider")})
    providers=sorted(set(queried)-set(warning_providers))
    claim_diagnostics=[x.get("retrieval_diagnostics",{}) for x in result.get("claims",[])]
    def identity(x):return ("doi:"+x["doi"].casefold()) if x.get("doi") else ("pmid:"+str(x["pmid"])) if x.get("pmid") else ("pmcid:"+str(x["pmcid"])) if x.get("pmcid") else "title:"+re.sub(r"[^a-z0-9]+"," ",(x.get("title") or "").casefold()).strip()+":"+str(x.get("year") or "")
    global_candidates={identity(x) for x in sources}
    for diagnostic in claim_diagnostics:global_candidates.update(identity(x) for x in diagnostic.get("rejected_candidates",[]))
    challenge_by_type={}
    for claim in result.get("claims",[]):
        for source in claim.get("challenge_evidence",[]):challenge_by_type[source["challenge_type"]]=challenge_by_type.get(source["challenge_type"],0)+1
    return {"providers_used":providers,"providers_failed":warning_providers,"queries_run":getattr(retriever,"queries",[]),"cache_hits":getattr(getattr(retriever,"cache",None),"hits",0),"cache_misses":getattr(getattr(retriever,"cache",None),"misses",0),"raw_provider_hits":getattr(retriever,"raw_count",len(sources)),"unique_candidates_per_claim":{x.get("claim_id"):x.get("deduplicated_candidates",0) for x in claim_diagnostics},"unique_candidates_global":len(global_candidates),"rejected_candidate_instances":sum(len(x.get("rejected_candidates",[])) for x in claim_diagnostics),"retained_claim_source_instances":len(sources),"retained_unique_sources":len({identity(x) for x in sources}),"retained_direct_unique":len({identity(x) for x in sources if x.get("evidence_level")=="DIRECT_CLAIM_EVIDENCE"}),"retained_related_unique":len({identity(x) for x in sources if x.get("evidence_level")=="RELATED_SUPPORTING_EVIDENCE"}),"retained_field_context_unique":len({identity(x) for x in sources if x.get("evidence_level")=="FIELD_CONTEXT"}),"challenge_queries":sum(len(x.get("challenge_queries",[])) for x in claim_diagnostics),"challenge_raw_hits":sum(x.get("challenge_raw_hits",0) for x in claim_diagnostics),"challenge_provider_hits_raw":sum(x.get("challenge_provider_hits_raw",0) for x in claim_diagnostics),"challenge_hits_after_query_dedup":sum(x.get("challenge_hits_after_query_dedup",0) for x in claim_diagnostics),"challenge_unique_candidates_global":sum(x.get("challenge_unique_candidates_global",0) for x in claim_diagnostics),"challenge_unique_candidates":sum(x.get("challenge_unique_candidates",0) for x in claim_diagnostics),"challenge_candidates_classified":sum(x.get("challenge_candidates_classified",0) for x in claim_diagnostics),"challenge_retained_sources":sum(x.get("challenge_retained_sources",0) for x in claim_diagnostics),"challenge_sources_by_type":challenge_by_type,"full_text_fetch_attempts":sum(x.get("full_text_fetch_attempts",0) for x in claim_diagnostics),"full_text_mined_sources":sum(x.get("full_text_mined_sources",0) for x in claim_diagnostics),"confound_candidates_generated":sum(x.get("confound_candidates_generated",0) for x in claim_diagnostics),"claims":claim_diagnostics,"retrieval_date":result.get("retrieval_date"),"historical_cutoff_year":result.get("historical_cutoff_year"),"warnings":getattr(retriever,"warnings",[])+result.get("warnings",[])}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claims",required=True); parser.add_argument("--evidence",required=True); parser.add_argument("--output",required=True)
    parser.add_argument("--full-text")
    parser.add_argument("--cache-dir"); parser.add_argument("--manifest-output")
    parser.add_argument("--policy",choices=["off","targeted","full","deep"],default="targeted")
    args=parser.parse_args(); load=lambda p:json.loads(Path(p).read_text())
    raw=load(args.evidence); retriever=None if args.policy=="off" else configured_retriever(args.cache_dir or Path(args.output).parent/"literature_context/provider_cache")
    policy="full" if args.policy=="deep" else args.policy
    result=build_claim_context(load(args.claims),raw.get("evidence",raw),policy,retriever=retriever,full_text=Path(args.full_text).read_text(errors="replace") if args.full_text and Path(args.full_text).is_file() else "",cache_dir=args.cache_dir)
    path=Path(args.output); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(result,indent=2)+"\n")
    if args.manifest_output:
        manifest=Path(args.manifest_output); manifest.parent.mkdir(parents=True,exist_ok=True); manifest.write_text(json.dumps(retrieval_manifest(result,retriever),indent=2)+"\n")

if __name__ == "__main__": main()
