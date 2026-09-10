#!/usr/bin/env python3
"""Generate QUERY paper_index.json files from existing BUILD outputs."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from app.query.library import generate_paper_index

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("paper_dirs",nargs="*",type=Path,help="Paper output directories; omit with --all")
    p.add_argument("--all",action="store_true",help="Index every paper containing paper_evidence.json under --outputs-root")
    p.add_argument("--outputs-root",type=Path,default=Path("outputs"))
    a=p.parse_args()
    dirs=list(a.paper_dirs)
    if a.all: dirs=sorted(x.parent for x in a.outputs_root.glob("*/paper_evidence.json"))
    if not dirs: p.error("provide paper_dirs or --all")
    count=0
    for paper_dir in dirs:
        if not (paper_dir/"paper_evidence.json").is_file():
            print(f"Skipping {paper_dir}: paper_evidence.json not found"); continue
        output=paper_dir/"paper_index.json"; index=generate_paper_index(paper_dir,output)
        print(f"Indexed {index['paper_id']}: {output}"); count+=1
    print(f"Generated {count} paper index file(s).")
if __name__=="__main__": main()
