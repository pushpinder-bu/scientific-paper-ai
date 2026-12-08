"""Independent recount of somatic variants per sample (Huang et al., Genome Med 2021;13:170).
Inputs (downloaded from the publisher / authors' GitHub):
  data/MOESM5.vcf  Additional file 5 - somatic SNVs (16,684)
  data/MOESM6.vcf  Additional file 6 - somatic non-SNVs (3,328)
  data/MOESM2.xlsx Additional file 2 - Table S2 (authors' per-sample counts; used ONLY for comparison)
  Tumour purity vector: Phylogeny/phylogeny.R in github.com/xiaomengh/tumor-evo-rapid-autopsy
"""
import pandas as pd, numpy as np

def load_vcf(path):
    n_hdr = 0
    with open(path) as fh:
        for l in fh:
            if l.startswith("##"): n_hdr += 1
            else: break
    df = pd.read_csv(path, sep="\t", skiprows=n_hdr, dtype=str)
    df.columns = [c.lstrip("#") for c in df.columns]
    return df

v = pd.concat([load_vcf("data/MOESM5.vcf"), load_vcf("data/MOESM6.vcf")], ignore_index=True)
samples = list(v.columns[9:])
fmt = v.FORMAT.iloc[0].split(":"); i_ao, i_ro = fmt.index("AO"), fmt.index("RO")
AO = np.column_stack([pd.to_numeric(v[s].str.split(":").str[i_ao]) for s in samples]).astype(float)
RO = np.column_stack([pd.to_numeric(v[s].str.split(":").str[i_ro]) for s in samples]).astype(float)
vaf = AO / (AO + RO)

# per-sample tumour purity (FACETS), order = VCF column order, from phylogeny.R
tp = np.array([0.51,0.865,0.85,0.85,0.6,0.92,0.91,0.95,0.94,0.79,0.88,0.9,0.9,0.51,0.81,
               0.95,0.93,0.91,0.8,0.85,0.73,0.94,0.64,0.66,0.83,0.84,0.89,0.67])
assert len(tp) == len(samples) == 28

present = (vaf / tp) >= 0.05                # purity-corrected VAF >= 0.05, IEEE double precision (as in R/numpy)
counts = present.sum(0)

s2 = pd.read_excel("data/MOESM2.xlsx", sheet_name="Table S2", header=1)
s2 = dict(zip(s2.iloc[:, 0], s2.iloc[:, 1].astype(int)))
tab = pd.DataFrame({"sample": samples, "purity": tp, "recount": counts,
                    "paper_TableS2": [s2[s] for s in samples]})
tab["diff"] = tab.recount - tab.paper_TableS2
tab.sort_values("recount").to_csv("out/per_sample_variant_counts.csv", index=False)

n = present.sum(1)
print("records:", len(v), "unique:", len(v.drop_duplicates(['CHROM','POS','REF','ALT'])))
print(f"mean per sample = {counts.mean():.2f}  (SD {counts.std(ddof=1):.1f}, n={len(counts)})")
print(f"range = {counts.min()} - {counts.max()}  (min {tab.loc[tab.recount.idxmin(),'sample']}, max {tab.loc[tab.recount.idxmax(),'sample']})")
print("samples matching Table S2 exactly:", int((tab['diff'] == 0).sum()), "/ 28")
print("BrP:", int(tab.set_index('sample').loc['BrP','recount']), " BrM:", int(tab.set_index('sample').loc['BrM','recount']))
met = tab[~tab['sample'].isin(['BrP','BrM'])].recount
print(f"mean over 26 metastatic samples (excl. BrP, BrM) = {met.mean():.2f} (SD {met.std(ddof=1):.1f})")
print("present in all 28:", int((n == 28).sum()), "| in >=2 but not all:", int(((n >= 2) & (n < 28)).sum()),
      "| in >=2 incl. all:", int((n >= 2).sum()), "| sample-specific (n=1):", int((n == 1).sum()), "| absent everywhere:", int((n == 0).sum()))
print("chr14 variants:", int((v.CHROM == '14').sum()))
print("--- sensitivity: presence rules (mean, min, max, #samples exactly equal to Table S2) ---")
ref = tab.paper_TableS2.values
from fractions import Fraction
tpF = [Fraction(x) for x in "0.51 0.865 0.85 0.85 0.6 0.92 0.91 0.95 0.94 0.79 0.88 0.9 0.9 0.51 0.81 0.95 0.93 0.91 0.8 0.85 0.73 0.94 0.64 0.66 0.83 0.84 0.89 0.67".split()]
AOi, ROi = AO.astype(int), RO.astype(int)
exact_ge = np.column_stack([[Fraction(int(a)*20) >= Fraction(int(a+r))*tpF[j] for a, r in zip(AOi[:, j], ROi[:, j])] for j in range(28)])
rules = {"raw VAF > 0.1 (threshold stated in Methods, no purity correction)": vaf > 0.1,
         "purity-corrected VAF > 0.1": (vaf/tp) > 0.1,
         "raw VAF >= 0.04": vaf >= 0.04,
         "AO >= 2": AO >= 2,
         "purity-corrected VAF > 0.045": (vaf/tp) > 0.045,
         "purity-corrected VAF > 0.055": (vaf/tp) > 0.055,
         "purity-corrected VAF >= 0.05, float64  [reproducing rule]": (vaf/tp) >= 0.05,
         "purity-corrected VAF >  0.05, float64": (vaf/tp) > 0.05,
         "purity-corrected VAF >= 0.05, exact rational arithmetic": exact_ge}
rows = []
for name, m in rules.items():
    c = m.sum(0)
    rows.append(dict(rule=name, mean=round(c.mean(), 2), sd=round(c.std(ddof=1), 1), min=int(c.min()), max=int(c.max()), exact_matches_TableS2=int((c == ref).sum())))
sens = pd.DataFrame(rows); sens.to_csv("out/sensitivity_presence_rules.csv", index=False)
print(sens.to_string(index=False))
