"""Check what the Fig 6A caption's 0.993 +/- 0.01 and 0.996 +/- 0.005 correspond to.

POST HOC, 8 Dec 2026. Amstler et al. 2024, Fig 6A caption: "sensitivity and
specificity are close to perfect (mean +/- SD: 0.993 +/- 0.01, 0.996 +/- 0.005)"
for 48 samples.

Reads the per-sample confusion matrices deposited at
runs/figures/fig6A_per_sample_metrics.csv, recomputes each metric from TP/TN/FP/FN
and reports mean, SD, median, quartiles and the pooled (micro-averaged) value.

    python3 analysis/verify_fig6a_caption_median.py

Writes runs/figures/fig6A_caption_median_check.json.
The position of the black diamond in the published panel (near 0.99, above a bar
ending near 0.69) was read by eye from page 12 of the article and is not checked
here.
"""
import csv, json, statistics as st

SRC = "runs/figures/fig6A_per_sample_metrics.csv"
OUT = "runs/figures/fig6A_caption_median_check.json"
CAPTION = {"sensitivity": (0.993, 0.01), "specificity": (0.996, 0.005)}

rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
tp = [int(r["TP"]) for r in rows]; tn = [int(r["TN"]) for r in rows]
fp = [int(r["FP"]) for r in rows]; fn = [int(r["FN"]) for r in rows]
per = {
    "sensitivity": [a / (a + b) for a, b in zip(tp, fn)],
    "specificity": [a / (a + b) for a, b in zip(tn, fp)],
}
pooled = {
    "sensitivity": sum(tp) / (sum(tp) + sum(fn)),
    "specificity": sum(tn) / (sum(tn) + sum(fp)),
}
res = {"n_samples": len(rows), "source": SRC, "metrics": {}}
for k, v in per.items():
    q = st.quantiles(v, n=4, method="inclusive")
    cm, cs = CAPTION[k]
    res["metrics"][k] = {
        "caption_value": cm, "caption_spread": cs,
        "mean": round(st.mean(v), 4), "sd": round(st.stdev(v), 4),
        "median": round(st.median(v), 4), "q1": round(q[0], 4), "q3": round(q[2], 4),
        "pooled_micro_average": round(pooled[k], 4),
        "caption_equals_mean_to_3dp": round(st.mean(v), 3) == cm,
        "caption_within_0.001_of_median": abs(st.median(v) - cm) <= 0.001,
    }
json.dump(res, open(OUT, "w"), indent=2)
print(json.dumps(res, indent=2))
