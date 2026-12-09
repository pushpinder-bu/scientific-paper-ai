"""Check the deposited Fig 6A per-sample table against the article's own supplement.

POST HOC, 8 Dec 2026. The per-sample confusion matrices in
runs/figures/fig6A_per_sample_metrics.csv were extracted from Table S27 of
Amstler et al. 2024 by the system under test. This script reads Table S27
directly from the publisher's supplementary PDF (Additional file 1) with
pdftotext and compares every row.

    python3 analysis/verify_fig6a_table_s27.py

Needs the `pdftotext` command (poppler). The supplementary PDF is the
publisher's file and is not redistributed in the repository; download
Additional file 1 from doi:10.1186/s13073-024-01391-8 to
papers/_supplementary/13073_2024_1391_MOESM1_ESM.pdf.

Writes runs/figures/fig6A_table_s27_check.json and exits non-zero on any mismatch.
"""
import csv, json, re, subprocess, sys

PDF = "papers/_supplementary/13073_2024_1391_MOESM1_ESM.pdf"
CSV = "runs/figures/fig6A_per_sample_metrics.csv"
OUT = "runs/figures/fig6A_table_s27_check.json"

text = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True, text=True, check=True).stdout
start = text.index("Table S27")
end = text.find("Table S28", start)
block = text[start:end if end > 0 else None]

src = {}
for line in block.splitlines():
    m = re.match(r"\s*((?:NA|HG)\d+)\s+([A-Z]{3})\s+(.*)$", line)
    if not m:
        continue
    nums = re.findall(r"-?\d+(?:\.\d+)?", m.group(3))
    if len(nums) < 10:
        continue
    raw, cons, tp, tn, fp, fn, sens, spec, prec, f1 = nums[-10:]
    src[m.group(1)] = dict(population=m.group(2), only_2A="only KIV-2A" in m.group(3),
                           raw_reads=int(raw), consensus=int(cons), TP=int(tp), TN=int(tn),
                           FP=int(fp), FN=int(fn), sens=float(sens), spec=float(spec),
                           prec=float(prec), f1=float(f1))

dep = {r["sample"]: r for r in csv.DictReader(open(CSV, encoding="utf-8"))}
mismatch = []
for s, d in dep.items():
    p = src.get(s)
    if p is None:
        mismatch.append({"sample": s, "problem": "not found in Table S27"}); continue
    for k in ("TP", "TN", "FP", "FN"):
        if int(d[k]) != p[k]:
            mismatch.append({"sample": s, "field": k, "deposit": d[k], "supplement": p[k]})
    for k_dep, k_src in (("sensitivity_published", "sens"), ("specificity_published", "spec"),
                         ("precision_published", "prec"), ("F1_published", "f1")):
        if abs(float(d[k_dep]) - p[k_src]) > 1e-9:
            mismatch.append({"sample": s, "field": k_dep, "deposit": d[k_dep], "supplement": p[k_src]})
    if ("only KIV-2A" in d["KIV2_subtype_group"]) != p["only_2A"]:
        mismatch.append({"sample": s, "field": "subtype group", "deposit": d["KIV2_subtype_group"]})
    # the printed metric should follow from the printed counts
    calc = p["TP"] / (p["TP"] + p["FN"])
    if abs(round(calc, 3) - p["sens"]) > 0.0011:
        mismatch.append({"sample": s, "field": "sensitivity vs counts in supplement", "calc": round(calc, 4), "printed": p["sens"]})

res = {"supplement": PDF, "rows_in_supplement": len(src), "rows_in_deposit": len(dep),
       "samples_only_in_supplement": sorted(set(src) - set(dep)),
       "only_KIV2A_in_supplement": sum(1 for v in src.values() if v["only_2A"]),
       "mismatches": mismatch, "result": "PASS" if (not mismatch and len(src) == len(dep) == 48) else "FAIL"}
json.dump(res, open(OUT, "w"), indent=2)
print(json.dumps(res, indent=2))
sys.exit(0 if res["result"] == "PASS" else 1)
