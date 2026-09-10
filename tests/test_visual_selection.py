import json
from pathlib import Path

from PIL import Image

from app.report_generator import select_finding_visuals


def crop(path,color="white"):
    Image.new("RGB",(1000,600),color).save(path)
    return str(path)


def finding(fid,figure,kind="transcriptomics"):
    return {"finding_id":fid,"finding":f"Major {kind} claim","paper_claim":f"Major {kind} claim","paper_figures":[figure],"paper_evidence_types":[kind],"paper_evidence":[],"independent_validation_result":"NOT TESTED"}


def test_curated_selects_paper_evidence_and_workflow_does_not_consume_budget(tmp_path):
    f2=crop(tmp_path/"f2.png","red");f3=crop(tmp_path/"f3.png","blue");workflow=crop(tmp_path/"workflow.png","gray")
    package={"findings":[finding("C1","Figure 2"),finding("C2","Figure 3","functional imaging")]}
    lookup={"figure2":f2,"figure3":f3}
    quick=select_finding_visuals(package,tmp_path,lookup,tmp_path,workflow,1,"quick",False)
    deep=select_finding_visuals(package,tmp_path,lookup,tmp_path,workflow,2,"deep",False)
    assert len([x for x in quick if x["layer"]=="paper"])==1
    assert len([x for x in deep if x["layer"]=="paper"])==2
    assert len([x for x in deep if x["layer"]=="conceptual"])==1


def test_full_budget_can_include_more_than_curated_and_parent_is_deduplicated(tmp_path):
    paths={f"figure{i}":crop(tmp_path/f"f{i}.png",("red","green","blue")[i-2]) for i in range(2,5)}
    paths["figure2a"]=paths["figure2"];paths["figure2b"]=paths["figure2"]
    package={"findings":[finding("C1","Figure 2A"),finding("C2","Figure 2B"),finding("C3","Figure 3"),finding("C4","Figure 4")]}
    curated=select_finding_visuals(package,tmp_path,paths,tmp_path,None,1,"quick",False)
    full=select_finding_visuals(package,tmp_path,paths,tmp_path,None,4,"deep",False)
    assert len(full)>len(curated)
    assert sum(x["region"].startswith("Figure 2") for x in full)==1


def test_none_budget_and_broken_crop_diagnostic(tmp_path):
    package={"findings":[finding("C1","Figure 2")]}
    assert select_finding_visuals(package,tmp_path,{"figure2":str(tmp_path/"missing.png")},tmp_path,None,0,"quick",False)==[]
    manifest=[{"aliases":["figure2"],"page":12,"image_path":str(tmp_path/"missing.png")}]
    (tmp_path/"evidence_regions.json").write_text(json.dumps(manifest))
    select_finding_visuals(package,tmp_path,{"figure2":str(tmp_path/"missing.png")},tmp_path,None,1,"quick",False)
    from app.report_generator import LAST_VISUAL_SELECTION_QC
    failure=next(x for x in LAST_VISUAL_SELECTION_QC["quick"]["rejected"] if x.get("rejection_reason")=="crop_path_missing")
    assert failure["figure_id"]=="Figure 2" and failure["source_page"]==12 and failure["crop_path"].endswith("missing.png")


def test_quick_budget_stays_small_with_many_valid_figures(tmp_path):
    lookup={};findings=[]
    for i in range(1,7):lookup[f"figure{i}"]=crop(tmp_path/f"{i}.png",f"#{i}{i}{i}");findings.append(finding(f"C{i}",f"Figure {i}"))
    selected=select_finding_visuals({"findings":findings},tmp_path,lookup,tmp_path,None,2,"quick",False)
    assert len(selected)<=2


def test_deep_prefers_distinct_modalities_before_repeating_one(tmp_path):
    lookup={f"figure{i}":crop(tmp_path/f"m{i}.png",("red","green","blue","yellow")[i-2]) for i in range(2,6)}
    package={"findings":[finding("C1","Figure 2","transcriptomics"),finding("C2","Figure 3","transcriptomics"),finding("C3","Figure 4","functional imaging"),finding("C4","Figure 5","bioenergetics")]}
    selected=select_finding_visuals(package,tmp_path,lookup,tmp_path,None,3,"deep",False)
    assert {x["finding_id"] for x in selected}=={"C1","C3","C4"}
