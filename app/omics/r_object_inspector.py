"""Python CLI wrapper for safe, metadata-only R object inspection."""

import argparse
import subprocess
from pathlib import Path


def inspect_r_object(input_path, output_path, rscript="Rscript"):
    script = Path(__file__).with_name("r_object_inspector.R")
    input_file = Path(input_path)
    if not input_file.is_file():
        raise FileNotFoundError(f"R object not found: {input_file}")
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [rscript, str(script), str(input_file), str(output)],
        check=False,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown R error"
        raise RuntimeError(f"R object inspection failed: {detail}")
    if not output.is_file():
        raise RuntimeError("R inspector completed without creating its inventory")
    return output


def main():
    parser = argparse.ArgumentParser(
        description="Inspect RDS structure without biological analysis or matrix export."
    )
    parser.add_argument("--input", required=True, help="Path to .rds, .Rds, or gzipped RDS")
    parser.add_argument("--output", required=True, help="r_object_inventory.json")
    parser.add_argument("--rscript", default="Rscript", help="Rscript executable")
    args = parser.parse_args()
    try:
        output = inspect_r_object(args.input, args.output, args.rscript)
    except (FileNotFoundError, OSError, RuntimeError) as error:
        raise SystemExit(str(error)) from error
    print(f"Saved R object inventory to: {output}")


if __name__ == "__main__":
    main()
