"""Run the planned C001 author-reproduction and independent expression check."""
import argparse
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rds", required=True)
    p.add_argument("--h5ad", required=True)
    p.add_argument("--plan", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--seed", type=int, default=20260820)
    a = p.parse_args()
    script = Path(__file__).with_name("c001_validation.R")
    command = ["Rscript", str(script), str(Path(a.rds).resolve()), str(Path(a.h5ad).resolve()),
               str(Path(a.plan).resolve()), str(Path(a.output_dir).resolve()), str(a.seed)]
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        raise SystemExit("C001 validation failed:\n" + result.stderr)
    print(result.stdout.strip())


if __name__ == "__main__":
    main()
