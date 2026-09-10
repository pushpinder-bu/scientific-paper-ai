"""Execute shared E2F7 analyses once and generate C003/C004 results."""
import argparse, subprocess
from pathlib import Path
def main():
 p=argparse.ArgumentParser()
 for n in ("mcc_rds","cutrun_tar","gtf","claims","output_root"): p.add_argument("--"+n.replace("_","-"),required=True)
 p.add_argument("--seed",type=int,default=20260820);a=p.parse_args()
 script=Path(__file__).with_name("e2f7_validation.R")
 cmd=["Rscript",str(script),str(Path(a.mcc_rds).resolve()),str(Path(a.cutrun_tar).resolve()),str(Path(a.gtf).resolve()),str(Path(a.claims).resolve()),str(Path(a.output_root).resolve()),str(a.seed)]
 r=subprocess.run(cmd,text=True,capture_output=True)
 if r.returncode: raise SystemExit("E2F7 validation failed:\n"+r.stderr)
 print(r.stdout.strip())
if __name__=="__main__":main()
