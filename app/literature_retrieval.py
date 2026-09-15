"""Composable, cached biomedical literature retrieval with normalized provenance."""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError


def now(): return datetime.now(timezone.utc).isoformat()
def norm_title(value): return re.sub(r"[^a-z0-9]+"," ",(value or "").casefold()).strip()
def _year(value):
    match=re.search(r"(?:19|20)\d{2}",str(value or "")); return int(match.group()) if match else None
def _date(value):
    match=re.search(r"((?:19|20)\d{2})[- /]([01]?\d)[- /]([0-3]?\d)",str(value or ""))
    return f"{int(match.group(1)):04d}-{int(match.group(2)):02d}-{int(match.group(3)):02d}" if match else None
def _authors(value):
    if isinstance(value,list): return [str(x) for x in value if x]
    return [x.strip() for x in str(value or "").split(",") if x.strip()]
def source_type(text="", publication_types=None, host=""):
    metadata=" ".join([host]+list(publication_types or [])).casefold(); evidence=(text or "").casefold()
    title_like=evidence[:300]
    if "preprint" in metadata or "biorxiv" in metadata or "medrxiv" in metadata:return "PREPRINT"
    if "meta-analysis" in metadata or "meta analysis" in metadata or "meta-analysis" in title_like:return "META_ANALYSIS"
    if "systematic review" in metadata or "systematic review" in title_like:return "SYSTEMATIC_REVIEW"
    if "guideline" in metadata or "consensus" in metadata:return "GUIDELINE_OR_CONSENSUS"
    if "review" in metadata:return "NARRATIVE_REVIEW"
    if "clinical trial" in metadata or "randomized controlled trial" in metadata:return "CLINICAL_TRIAL"
    if any(x in evidence for x in ("methods","results","we investigated","we examined","we tested")):return "PRIMARY_EXPERIMENTAL"
    return "OTHER"

def normalized_source_type(text,publication_types,host,subtype):
    kind=source_type(text,publication_types,host)
    if subtype in {"MEETING_ABSTRACT","CONFERENCE_ABSTRACT","JOURNAL_SUPPLEMENT_ABSTRACT"}:return "OTHER"
    experimental=any(x in (text or "").casefold() for x in ("methods","results","we show","we found","we demonstrate","we investigated","we examined","we tested"))
    return "PRIMARY_EXPERIMENTAL" if kind=="OTHER" and subtype=="FULL_ARTICLE" and experimental else kind


def publication_subtype(title="", publication_types=None, host="", work_type="", source=""):
    """Normalize publication format without equating abstract-only records with full papers."""
    metadata=" ".join([title,host,work_type,source]+[str(x) for x in (publication_types or [])]).casefold()
    if any(x in metadata for x in ("preprint","biorxiv","medrxiv")):return "PREPRINT"
    if any(x in metadata for x in ("doctoral thesis","master's thesis","masters thesis","dissertation","thesis")):return "THESIS"
    if any(x in metadata for x in ("journal supplement","supplement abstract","supplemental abstract")):return "JOURNAL_SUPPLEMENT_ABSTRACT"
    if "meeting abstract" in metadata:return "MEETING_ABSTRACT"
    if any(x in metadata for x in ("conference abstract","congress abstract","published abstract")):return "CONFERENCE_ABSTRACT"
    if "systematic review" in metadata:return "SYSTEMATIC_REVIEW"
    if "meta-analysis" in metadata or "meta analysis" in metadata:return "META_ANALYSIS"
    if "guideline" in metadata or "consensus" in metadata:return "GUIDELINE_OR_CONSENSUS"
    if "review" in metadata:return "REVIEW"
    if work_type in {"article","journal-article"} or any(x in metadata for x in ("journal article","clinical trial","randomized controlled trial")):return "FULL_ARTICLE"
    return "UNKNOWN"


class ResponseCache:
    def __init__(self, root): self.root=Path(root); self.hits=0; self.misses=0
    def key(self,provider,operation,params): return hashlib.sha256(json.dumps([provider,operation,params],sort_keys=True,default=str).encode()).hexdigest()
    def get(self,provider,operation,params):
        path=self.root/provider.casefold()/f"{self.key(provider,operation,params)}.json"
        if path.is_file(): self.hits+=1; return json.loads(path.read_text())
        self.misses+=1; return None
    def put(self,provider,operation,params,payload):
        path=self.root/provider.casefold()/f"{self.key(provider,operation,params)}.json"; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(payload,indent=2)+"\n")


class LiteratureRetriever:
    name="base"
    def search(self,query,limit,year_min=None,year_max=None,source_types=None): raise NotImplementedError


class HTTPRetriever(LiteratureRetriever):
    min_interval=.2; max_retries=3; backoff_base=.75
    # 429 (rate limited) already retried with backoff below. 503/504 and a bare
    # read timeout are just as often transient -- a momentarily overloaded
    # provider, more likely now that providers are queried concurrently
    # instead of being incidentally paced out by each other's rate limits --
    # but previously got zero retries: the first 503/504/timeout on any query
    # gave up immediately and silently dropped that provider's results for
    # that one query. Retrying them the same way 429 already is recovers most
    # of that gap without slowing down a run that isn't hitting errors.
    retryable_status={429,503,504}
    def __init__(self,cache=None,timeout=25): self.cache=cache; self.timeout=timeout; self.last_request=0.0
    def request_json(self,url,params,operation="search"):
        cached=self.cache.get(self.name,operation,params) if self.cache else None
        if cached is not None:return cached
        request=Request(url+"?"+urlencode(params),headers={"User-Agent":"ScientificPaperAI/0.1 (mailto:"+os.getenv("NCBI_EMAIL","unspecified@example.invalid")+")"})
        for attempt in range(self.max_retries+1):
            wait=self.min_interval-(time.monotonic()-self.last_request)
            if wait>0:time.sleep(wait)
            try:
                with urlopen(request,timeout=self.timeout) as response:payload=json.loads(response.read().decode())
                self.last_request=time.monotonic();break
            except HTTPError as exc:
                self.last_request=time.monotonic()
                if exc.code not in self.retryable_status or attempt>=self.max_retries:raise
                retry_after=exc.headers.get("Retry-After") if exc.headers else None
                try:delay=float(retry_after)
                except (TypeError,ValueError):delay=self.backoff_base*(2**attempt)
                time.sleep(min(30.0,max(self.min_interval,delay)))
            except TimeoutError:
                self.last_request=time.monotonic()
                if attempt>=self.max_retries:raise
                time.sleep(min(30.0,self.backoff_base*(2**attempt)))
        if self.cache:self.cache.put(self.name,operation,params,payload)
        return payload


class PubMedRetriever(HTTPRetriever):
    name="PubMed"; base="https://eutils.ncbi.nlm.nih.gov/entrez/eutils"; min_interval=.34
    @staticmethod
    def normalize(summary,abstract=""):
        ids={x.get("idtype"):x.get("value") for x in summary.get("articleids",[]) if isinstance(x,dict)}
        types=summary.get("pubtype",[])
        subtype=publication_subtype(summary.get("title",""),types,summary.get("fulljournalname") or summary.get("source",""))
        return {"title":summary.get("title",""),"authors":[x.get("name") for x in summary.get("authors",[]) if x.get("name")],"journal":summary.get("fulljournalname") or summary.get("source",""),"year":_year(summary.get("pubdate")),"publication_date":_date(summary.get("pubdate")),"doi":ids.get("doi"),"pmid":str(summary.get("uid") or ids.get("pubmed") or "") or None,"pmcid":ids.get("pmc"),"source_url":"https://pubmed.ncbi.nlm.nih.gov/"+str(summary.get("uid",""))+"/","source_type":normalized_source_type(abstract,types,summary.get("fulljournalname") or summary.get("source",""),subtype),"publication_subtype":subtype,"peer_review_status":"peer_reviewed","retrieved_via":["PubMed"],"evidence_text":abstract,"publication_types":types}
    def search(self,query,limit,year_min=None,year_max=None,source_types=None):
        term=query
        if year_min or year_max:term+=f" AND {year_min or 1800}:{year_max or 3000}[dp]"
        common={"db":"pubmed","retmode":"json"}
        if os.getenv("NCBI_API_KEY"):common["api_key"]=os.environ["NCBI_API_KEY"]
        search=self.request_json(self.base+"/esearch.fcgi",dict(common,term=term,retmax=limit),"esearch")
        ids=search.get("esearchresult",{}).get("idlist",[])
        if not ids:return []
        summaries=self.request_json(self.base+"/esummary.fcgi",dict(common,id=",".join(ids)),"esummary").get("result",{})
        # Abstract retrieval is deliberately separate because titles alone cannot establish relationships.
        params={"db":"pubmed","id":",".join(ids),"retmode":"xml"}
        if os.getenv("NCBI_API_KEY"):params["api_key"]=os.environ["NCBI_API_KEY"]
        cached=self.cache.get(self.name,"efetch",params) if self.cache else None
        if cached is None:
            request=Request(self.base+"/efetch.fcgi?"+urlencode(params),headers={"User-Agent":"ScientificPaperAI/0.1"})
            with urlopen(request,timeout=self.timeout) as response: xml=response.read().decode(errors="replace")
            if self.cache:self.cache.put(self.name,"efetch",params,{"xml":xml})
        else:xml=cached["xml"]
        abstracts={}
        try:
            for article in ET.fromstring(xml).findall(".//PubmedArticle"):
                pmid=article.findtext(".//PMID"); abstracts[pmid]=" ".join("".join(x.itertext()) for x in article.findall(".//AbstractText"))
        except ET.ParseError:pass
        return [self.normalize(summaries[i],abstracts.get(i,"")) for i in ids if isinstance(summaries.get(i),dict)]


class EuropePMCRetriever(HTTPRetriever):
    name="EuropePMC"; endpoint="https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    @staticmethod
    def normalize(item):
        abstract=item.get("abstractText",""); types=item.get("pubTypeList",{}).get("pubType",[]) if isinstance(item.get("pubTypeList"),dict) else item.get("pubType",[])
        subtype=publication_subtype(item.get("title",""),types,item.get("journalTitle",""),source=item.get("source",""))
        publication_date=_date(item.get("firstPublicationDate") or item.get("electronicPublicationDate") or item.get("journalInfo",{}).get("printPublicationDate"))
        return {"title":item.get("title",""),"authors":_authors(item.get("authorString")),"journal":item.get("journalTitle",""),"year":_year(item.get("pubYear")),"publication_date":publication_date,"doi":item.get("doi"),"pmid":item.get("pmid"),"pmcid":item.get("pmcid"),"source_url":"https://europepmc.org/article/"+str(item.get("source","MED"))+"/"+str(item.get("id","")),"source_type":normalized_source_type(abstract,types,item.get("journalTitle",""),subtype),"publication_subtype":subtype,"peer_review_status":"preprint" if subtype=="PREPRINT" else "peer_reviewed","retrieved_via":["EuropePMC"],"evidence_text":abstract,"publication_types":types,"is_open_access":item.get("isOpenAccess")=="Y"}
    def search(self,query,limit,year_min=None,year_max=None,source_types=None):
        q=query
        if year_min or year_max:q+=f" AND FIRST_PDATE:[{year_min or 1800}-01-01 TO {year_max or 3000}-12-31]"
        raw=self.request_json(self.endpoint,{"query":q,"format":"json","pageSize":limit,"resultType":"core"})
        return [self.normalize(x) for x in raw.get("resultList",{}).get("result",[])]


class OpenAlexRetriever(HTTPRetriever):
    name="OpenAlex"; endpoint="https://api.openalex.org/works"; min_interval=.35
    @staticmethod
    def abstract(index):
        if not index:return ""
        positions=[]
        for word,values in index.items():positions.extend((pos,word) for pos in values)
        return " ".join(word for _,word in sorted(positions))
    @staticmethod
    def normalize(item):
        ids=item.get("ids",{}); location=item.get("primary_location") or {}; source=(location.get("source") or {})
        abstract=OpenAlexRetriever.abstract(item.get("abstract_inverted_index")); doi=(ids.get("doi") or "").replace("https://doi.org/","") or None
        work_type=item.get("type",""); journal=source.get("display_name","")
        raw_type=str(location.get("raw_type") or "").casefold(); venue_type=str(source.get("type") or "").casefold()
        published_journal=bool(journal and (venue_type=="journal" or raw_type=="journal-article" or location.get("version")=="publishedVersion"))
        normalized_work_type="article" if published_journal and work_type=="preprint" else work_type
        peer_status="preprint" if normalized_work_type=="preprint" else "peer_reviewed" if normalized_work_type in {"article","review"} and journal else "unknown"
        subtype=publication_subtype(item.get("display_name",""),[normalized_work_type],journal,normalized_work_type)
        return {"title":item.get("display_name",""),"authors":[x.get("author",{}).get("display_name") for x in item.get("authorships",[]) if x.get("author",{}).get("display_name")],"journal":journal,"year":item.get("publication_year"),"publication_date":_date(item.get("publication_date")),"doi":doi,"pmid":(ids.get("pmid") or "").rsplit("/",1)[-1] or None,"pmcid":(ids.get("pmcid") or "").rsplit("/",1)[-1] or None,"source_url":item.get("id"),"source_type":normalized_source_type(abstract,[normalized_work_type],journal,subtype),"publication_subtype":subtype,"peer_review_status":peer_status,"retrieved_via":["OpenAlex"],"evidence_text":abstract,"openalex_id":item.get("id"),"referenced_works":item.get("referenced_works",[]),"cited_by_api_url":item.get("cited_by_api_url")}
    def search(self,query,limit,year_min=None,year_max=None,source_types=None):
        filters=[]
        if year_min:filters.append(f"from_publication_date:{year_min}-01-01")
        if year_max:filters.append(f"to_publication_date:{year_max}-12-31")
        raw=self.request_json(self.endpoint,{"search":query,"per-page":limit,"filter":",".join(filters),"mailto":os.getenv("OPENALEX_EMAIL",os.getenv("NCBI_EMAIL",""))})
        return [self.normalize(x) for x in raw.get("results",[])]
    def resolve(self,doi):
        raw=self.request_json(self.endpoint,{"filter":"doi:"+doi,"per-page":1,"mailto":os.getenv("OPENALEX_EMAIL","")},"resolve")
        return raw.get("results",[None])[0]
    def citation_graph(self,doi,limit):
        target=self.resolve(doi)
        if not target:return {"target":None,"references":[],"citations":[]}
        reference_ids=target.get("referenced_works",[])[:limit]
        refs=[]
        if reference_ids:
            raw=self.request_json(self.endpoint,{"filter":"openalex_id:"+"|".join(x.rsplit("/",1)[-1] for x in reference_ids),"per-page":limit,"mailto":os.getenv("OPENALEX_EMAIL","")},"references")
            refs=[self.normalize(x) for x in raw.get("results",[])]
        target_id=target.get("id","").rsplit("/",1)[-1]
        raw=self.request_json(self.endpoint,{"filter":"cites:"+target_id,"per-page":limit,"mailto":os.getenv("OPENALEX_EMAIL","")},"citations")
        return {"target":self.normalize(target),"references":refs,"citations":[self.normalize(x) for x in raw.get("results",[])]}


class CrossrefRetriever(HTTPRetriever):
    name="Crossref"; endpoint="https://api.crossref.org/works"; min_interval=1.0; backoff_base=1.5
    @staticmethod
    def normalize(item):
        title=(item.get("title") or [""])[0]; abstract=re.sub(r"<[^>]+>"," ",item.get("abstract","") or "")
        date=(item.get("published-print") or item.get("published-online") or item.get("issued") or {}).get("date-parts",[[None]])
        authors=[" ".join(filter(None,[x.get("given"),x.get("family")])) for x in item.get("author",[])]
        journal=(item.get("container-title") or [""])[0]; work_type=item.get("type","")
        peer_status="preprint" if work_type=="posted-content" and "preprint" in str(item.get("subtype","")).casefold() else "peer_reviewed" if work_type=="journal-article" and journal else "unknown"
        subtypes=item.get("subtype",[]) if isinstance(item.get("subtype"),list) else [item.get("subtype","")]
        subtype=publication_subtype(title,subtypes,journal,work_type);parts=date[0] if date and date[0] else []
        publication_date=f"{parts[0]:04d}-{parts[1]:02d}-{parts[2]:02d}" if len(parts)>=3 and all(parts[:3]) else None
        return {"title":title,"authors":authors,"journal":journal,"year":parts[0] if parts else None,"publication_date":publication_date,"doi":item.get("DOI"),"pmid":None,"pmcid":None,"source_url":item.get("URL"),"source_type":normalized_source_type(abstract,subtypes,journal,subtype),"publication_subtype":subtype,"peer_review_status":peer_status,"retrieved_via":["Crossref"],"evidence_text":abstract,"work_type":work_type}
    def search(self,query,limit,year_min=None,year_max=None,source_types=None):
        params={"query.bibliographic":query,"rows":limit,"mailto":os.getenv("CROSSREF_EMAIL",os.getenv("NCBI_EMAIL",""))}
        filters=[]
        if year_min:filters.append(f"from-pub-date:{year_min}-01-01")
        if year_max:filters.append(f"until-pub-date:{year_max}-12-31")
        if filters:params["filter"]=",".join(filters)
        raw=self.request_json(self.endpoint,params)
        return [self.normalize(x) for x in raw.get("message",{}).get("items",[])]


class ClinicalTrialsGovRetriever(HTTPRetriever):
    name="ClinicalTrials.gov"; endpoint="https://clinicaltrials.gov/api/v2/studies"
    @staticmethod
    def normalize(study):
        protocol=study.get("protocolSection",{}); ident=protocol.get("identificationModule",{}); design=protocol.get("designModule",{}); status=protocol.get("statusModule",{}); outcomes=protocol.get("outcomesModule",{})
        nct=ident.get("nctId"); summary=protocol.get("descriptionModule",{}).get("briefSummary","")+" "+" ".join(x.get("measure","") for x in outcomes.get("primaryOutcomes",[]))
        date=status.get("studyFirstPostDateStruct",{}).get("date")
        return {"title":ident.get("briefTitle") or ident.get("officialTitle",""),"authors":[protocol.get("sponsorCollaboratorsModule",{}).get("leadSponsor",{}).get("name","")],"journal":"ClinicalTrials.gov","year":_year(date),"publication_date":_date(date),"doi":None,"pmid":None,"pmcid":None,"source_url":"https://clinicaltrials.gov/study/"+str(nct),"source_type":"CLINICAL_TRIAL","publication_subtype":"UNKNOWN","peer_review_status":"registry","retrieved_via":["ClinicalTrials.gov"],"evidence_text":summary.strip(),"registry_id":nct,"trial_status":status.get("overallStatus"),"outcome_definitions":outcomes.get("primaryOutcomes",[]),"study_type":design.get("studyType")}
    def search(self,query,limit,year_min=None,year_max=None,source_types=None):
        concise=" ".join(re.findall(r"[A-Za-z0-9-]+",query)[:10])
        raw=self.request_json(self.endpoint,{"query.term":concise,"pageSize":max(10,limit)})
        return [self.normalize(x) for x in raw.get("studies",[])[:limit]]


def deduplicate_sources(sources):
    merged={}
    for source in sources:
        key=("doi",source["doi"].casefold()) if source.get("doi") else ("pmid",str(source["pmid"])) if source.get("pmid") else ("pmcid",str(source["pmcid"])) if source.get("pmcid") else ("title_year",norm_title(source.get("title")),source.get("year"))
        if not key[-1]:continue
        if key not in merged:
            merged[key]=dict(source)
            merged[key]["retrieval_provenance"]=list(source.get("retrieval_provenance",[]))
        else:
            old=merged[key]; old["retrieved_via"]=sorted(set(old.get("retrieved_via",[])+source.get("retrieved_via",[])))
            provenance=old.setdefault("retrieval_provenance",[])
            for entry in source.get("retrieval_provenance",[]):
                if entry not in provenance:provenance.append(entry)
            for field in ("challenge_intent_ids","challenge_intent_types"):
                old[field]=list(dict.fromkeys(old.get(field,[])+source.get(field,[])))
            for field in ("doi","pmid","pmcid","source_url","journal","year","publication_date","evidence_text","source_type","publication_subtype",
                          "confound_entity","challenge_intent_type","challenge_intent_id","literature_task","counter_hypothesis","alternative_attribution_anchor"):
                # The scalar (non-list) challenge/confound tags above are set only on
                # sources found via the critical_challenge route (see build_claim_context).
                # A source can also be retrieved independently via another route first
                # (e.g. it's one of the target paper's own historical references) -- in
                # that case the first-seen dict becomes `old` and, without this, the
                # incoming critical_challenge duplicate's tags would be silently dropped
                # here, even though challenge_intent_ids/challenge_intent_types (the list
                # form, merged just above) are. That is exactly what let a genuine
                # confound source fall through to the wrong scientific_relevance() branch:
                # it was both a paper_reference hit and a CONFOUNDING_VARIABLE hit, and the
                # paper_reference copy (seen first) had no confound_entity of its own.
                if not old.get(field) and source.get(field):old[field]=source[field]
            if len(source.get("evidence_text","") or "")>len(old.get("evidence_text","") or ""):old["evidence_text"]=source["evidence_text"]
    return list(merged.values())


class CompositeLiteratureRetriever(LiteratureRetriever):
    name="composite"
    circuit_breaker_threshold=3
    def __init__(self,providers,cache=None):
        self.providers=providers; self.cache=cache; self.warnings=[]; self.queries=[]; self.raw_count=0; self._lock=threading.Lock()
        self._consecutive_failures={provider.name:0 for provider in providers}; self._circuit_open=set()
    def _circuit_is_open(self,provider):
        with self._lock:return provider.name in self._circuit_open
    def _note_outcome(self,provider,ok,exc=None):
        with self._lock:
            if ok:
                self._consecutive_failures[provider.name]=0
            else:
                self.warnings.append(f"{provider.name}: {type(exc).__name__}: {exc}")
                self._consecutive_failures[provider.name]+=1
                if self._consecutive_failures[provider.name]>=self.circuit_breaker_threshold and provider.name not in self._circuit_open:
                    self._circuit_open.add(provider.name)
                    self.warnings.append(f"{provider.name}: circuit breaker opened after {self.circuit_breaker_threshold} consecutive failures; skipping for the remainder of this run")
    def search(self,query,limit,year_min=None,year_max=None,source_types=None,route="claim_search"):
        eligible=[provider for provider in self.providers if isinstance(provider,ClinicalTrialsGovRetriever)==(route=="clinical_registry")]
        def run(provider):
            if self._circuit_is_open(provider):return []
            with self._lock:self.queries.append({"provider":provider.name,"query":query,"year_min":year_min,"year_max":year_max,"source_types":source_types or [],"retrieval_route":route})
            try:
                found=provider.search(query,limit,year_min,year_max,source_types)
                for item in found:
                    entry={"route":route,"query":query,"provider":provider.name}
                    item.update({"retrieval_route":route,"retrieval_query":query,"retrieval_date":now(),"retrieval_provenance":[entry]})
                with self._lock:self.raw_count+=len(found)
                self._note_outcome(provider,True)
                return found
            except Exception as exc:
                self._note_outcome(provider,False,exc)
                return []
        results=[]
        if eligible:
            with ThreadPoolExecutor(max_workers=len(eligible)) as pool:
                for found in pool.map(run,eligible):results.extend(found)
        return deduplicate_sources(results)
    def search_provider_queries(self,queries,limit,route="critical_challenge"):
        """Run a provider-specific form of one conceptual query."""
        eligible=[]
        for provider in self.providers:
            if isinstance(provider,ClinicalTrialsGovRetriever):continue
            query=queries.get(provider.name) or queries.get("default")
            if query:eligible.append((provider,query))
        def run(pair):
            provider,query=pair
            if self._circuit_is_open(provider):return provider.name,[],None
            with self._lock:self.queries.append({"provider":provider.name,"query":query,"source_types":[],"retrieval_route":route})
            try:
                found=provider.search(query,limit)
                for item in found:
                    entry={"route":route,"query":query,"provider":provider.name}
                    item.update({"retrieval_route":route,"retrieval_query":query,"retrieval_date":now(),"retrieval_provenance":[entry]})
                self._note_outcome(provider,True)
                return provider.name,found,None
            except Exception as exc:
                self._note_outcome(provider,False,exc)
                return provider.name,[],exc
        results=[]; raw=0; counts={}
        if eligible:
            with ThreadPoolExecutor(max_workers=len(eligible)) as pool:
                for name,found,exc in pool.map(run,eligible):
                    if exc is not None:
                        counts[name]=0
                    else:
                        counts[name]=len(found); raw+=len(found)
                        with self._lock:self.raw_count+=len(found)
                        results.extend(found)
        return deduplicate_sources(results),raw,counts
    def citation_graph(self,target_doi,limit):
        provider=next((x for x in self.providers if isinstance(x,OpenAlexRetriever)),None)
        if not provider or not target_doi:return {"target":None,"references":[],"citations":[]}
        try:
            graph=provider.citation_graph(target_doi,limit)
            for route,key in (("paper_reference","references"),("citing_paper","citations")):
                for item in graph[key]:item.update({"retrieval_route":route,"retrieval_query":target_doi,"retrieval_date":now()})
            self.raw_count+=len(graph["references"])+len(graph["citations"]); return graph
        except Exception as exc:self.warnings.append(f"OpenAlex citation graph: {type(exc).__name__}: {exc}"); return {"target":None,"references":[],"citations":[]}


def configured_retriever(cache_dir):
    cache=ResponseCache(cache_dir)
    names=[x.strip().casefold() for x in os.getenv("LITERATURE_PROVIDERS","pubmed,europepmc,openalex,crossref,clinicaltrials").split(",") if x.strip()]
    classes={"pubmed":PubMedRetriever,"europepmc":EuropePMCRetriever,"openalex":OpenAlexRetriever,"crossref":CrossrefRetriever,"clinicaltrials":ClinicalTrialsGovRetriever}
    providers=[classes[name](cache) for name in names if name in classes]
    return CompositeLiteratureRetriever(providers,cache)
