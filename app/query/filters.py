"""Dynamic filters over normalized QUERY records."""
from __future__ import annotations

FILTER_FIELDS=("species","biological_models_or_systems","cell_types","tissues","assays","experimental_factors","comparisons","perturbations","paper_type")

def filter_options(indexes, selected_paper_ids=None):
    selected=set(selected_paper_ids or [x.get("paper_id") for x in indexes])
    options={field:set() for field in FILTER_FIELDS}
    for paper in indexes:
        if paper.get("paper_id") not in selected: continue
        for field in FILTER_FIELDS:
            value=paper.get(field)
            values=value if isinstance(value,list) else [value]
            options[field].update(str(x) for x in values if x not in (None,""))
    return {field:sorted(values,key=str.casefold) for field,values in options.items()}

def matches_filters(record, filters):
    for field,wanted in (filters or {}).items():
        wanted=set(wanted if isinstance(wanted,(list,tuple,set)) else [wanted])
        if not wanted: continue
        actual=record.get(field,[]); actual=set(actual if isinstance(actual,list) else [actual])
        if not actual & wanted: return False
    return True

def apply_filters(records, filters): return [x for x in records if matches_filters(x,filters)]
