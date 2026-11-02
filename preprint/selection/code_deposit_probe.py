"""Third eligibility route: is the missing quantity deposited in the authors' code?

GitHub sits inside Claude Science's Package-management domain group, which cannot
be disabled without breaking the sandbox. A paper that deposits analysis code
therefore hands over its thresholds and parameters regardless of every other
network control. Cycle 1 runs 03 and 05 were voided this way.

A candidate is eligible only if NO reachable code deposit contains the quantity.
"""
import re, glob, sys, importlib.util
spec=importlib.util.spec_from_file_location("cc","selection/corroboration_check.py")
cc=importlib.util.module_from_spec(spec); spec.loader.exec_module(cc)

HOSTS = r"(github\.com|github\.io|gitlab|bitbucket|zenodo|codeocean|figshare\.com/.*code|sourceforge|conda-forge|CRAN)"
STMT  = r"(code availability|code is available|analysis (?:code|scripts?)|custom (?:code|scripts?)|scripts? (?:are|is) available|source code|pipeline (?:is )?available|deposited (?:code|scripts?))"

def scan(path):
    r = cc.extract(path); pg=[x[1] if isinstance(x,tuple) else x for x in r[0]]
    t = re.sub(r"\s+"," "," ".join(pg))
    hosts = sorted({m.group(0).lower() for m in re.finditer(HOSTS, t, re.I)})
    stmts = [t[max(0,m.start()-60):m.end()+220].strip() for m in re.finditer(STMT, t, re.I)][:2]
    return hosts, stmts

GROUPS = {
 "C4 pool": "papers/C4/*.pdf",
 "C0 pool": "papers/C0/*.pdf",
 "C2 selected (sanity)": "papers/C2/Upregulation*|papers/C2/YAP*",
}
for label, pat in GROUPS.items():
    print("#"*78); print(label)
    files = []
    for p in pat.split("|"): files += glob.glob(p)
    for f in sorted(set(files)):
        hosts, stmts = scan(f)
        name = f.split("/")[-1][:50]
        flag = "DEPOSIT" if hosts else "clean  "
        print(f"\n  [{flag}] {name}")
        if hosts: print(f"      hosts: {', '.join(hosts)}")
        for s in stmts: print(f"      >>> {s[:230]}")
