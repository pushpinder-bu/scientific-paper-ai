#!/usr/bin/env python3
"""Launch the local QUERY v0.1 Streamlit interface."""
import subprocess,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

if __name__=="__main__":
    app=ROOT/"app"/"query_ui.py"
    raise SystemExit(subprocess.call([sys.executable,"-m","streamlit","run",str(app),*sys.argv[1:]],cwd=ROOT))
