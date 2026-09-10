#!/usr/bin/env python3
"""Generate QUERY entities.json files from existing BUILD outputs."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from app.entity_index import generate_entity_index

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("paper_dirs",nargs="*",type=Path,help="Paper output directories; omit with --all")
    p.add_argument("--all",action="store_true",help="Index every paper containing scientific_claims.json under --outputs-root")
    p.add_argument("--outputs-root",type=Path,default=Path("outputs"))
    p.add_argument("--model",default=None,help="Override ENTITY_INDEX_MODEL for this run")
    a=p.parse_args()
    dirs=list(a.paper_dirs)
    if a.all: dirs=sorted(x.parent for x in a.outputs_root.glob("*/scientific_claims.json"))
    if not dirs: p.error("provide paper_dirs or --all")
    count=0
    for paper_dir in dirs:
        if not (paper_dir/"scientific_claims.json").is_file():
            print(f"Skipping {paper_dir}: scientific_claims.json not found"); continue
        output=paper_dir/"entities.json"
        try:
            index=generate_entity_index(paper_dir,output,model=a.model)
        except Exception as error:
            print(f"Failed {paper_dir.name}: {error}"); continue
        print(f"Indexed {index['paper_id']}: {len(index['entities'])} entities -> {output}"); count+=1
    print(f"Generated {count} entity index file(s).")
if __name__=="__main__": main()
