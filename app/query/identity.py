"""Canonical publication identity and paper-reference aliases."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path


def normalize_identifier(value):
    value=str(value or "").strip()
    return value or None


def author_surname(author):
    parts=re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ'’-]+",str(author or ""))
    return parts[-1] if parts else None


def canonical_id(metadata):
    doi=normalize_identifier(metadata.get("doi"))
    if doi:return "doi:"+doi.casefold().removeprefix("https://doi.org/").removeprefix("doi:")
    pmid=normalize_identifier(metadata.get("pmid"))
    if pmid:return "pmid:"+pmid
    pmcid=normalize_identifier(metadata.get("pmcid"))
    if pmcid:return "pmcid:"+pmcid.upper()
    seed="|".join(str(metadata.get(x) or "").casefold().strip() for x in ("title","year","first_author"))
    return "internal:"+hashlib.sha256(seed.encode("utf-8")).hexdigest()[:20]


def display_name(metadata):
    first=metadata.get("first_author") or "Unknown author"
    journal=metadata.get("journal") or "Journal unknown"
    year=metadata.get("year") or "year unknown"
    return f"{first} et al., {journal} ({year})"


def publication_aliases(metadata,paper_id,source_filename=None):
    first=metadata.get("first_author")
    year=str(metadata.get("year") or "").strip()
    title=str(metadata.get("title") or "").strip()
    journal=str(metadata.get("journal") or "").strip()
    aliases=[paper_id,Path(source_filename).stem if source_filename else None,title]
    if first:
        aliases.extend([first,f"{first} et al.",f"{first} {year}" if year else None])
    if journal and year:aliases.append(f"{journal} {year}")
    if title:
        words=title.split()
        if len(words)>8:aliases.append(" ".join(words[:8]))
    aliases.extend([metadata.get("doi"),metadata.get("pmid"),metadata.get("pmcid")])
    result=[]; seen=set()
    for alias in aliases:
        alias=str(alias or "").strip()
        if alias and alias.casefold() not in seen:seen.add(alias.casefold()); result.append(alias)
    return result

