#!/usr/bin/env python3
"""examples — three simulated datasets with known answers, for demos and self-tests.

    python3 examples.py list
    python3 examples.py make rnaseq|dose-response|alignment|all --out examples/
    python3 examples.py check rnaseq --out examples/ --result my_de_genes.txt
    python3 examples.py check dose-response --out examples/ --result 1.48   # your IC50 (µM)
    python3 examples.py check alignment --out examples/ --result 96.2        # your % identity

Each example writes data files plus a hidden `.truth.json`. Analyse the data
without opening the truth file, then run `check` to score the result.
Needs numpy (the rest is stdlib).
"""
from __future__ import annotations

import argparse
import json
import os
import random

EXAMPLES = {
    "rnaseq": "Bulk RNA-seq counts, 2 groups × 4 replicates, 2000 genes; 100 truly DE (|log2FC| ≥ 1). "
              "Task: find DE genes (e.g. NB GLM / DESeq2-style) at FDR 0.05.",
    "dose-response": "Viability vs. 10 concentrations (3 replicates). Task: fit a 4-parameter logistic and report IC50 with 95% CI.",
    "alignment": "Two 600-nt sequences (FASTA) differing by known substitutions and one indel. "
                 "Task: global alignment and % identity.",
}


def _w(path, txt):
    with open(path, "w") as f:
        f.write(txt)


def make_rnaseq(out, rng):
    import numpy as np
    g, reps = 2000, 4
    mu = np.exp(rng.normal(5, 1.6, g))
    lfc = np.zeros(g)
    de = rng.choice(g, 100, replace=False)
    lfc[de] = rng.choice([-1, 1], 100) * rng.uniform(1, 3, 100)
    disp = 0.03 + 1 / np.sqrt(mu)
    sf = rng.uniform(0.7, 1.3, 2 * reps)
    cols, mat = [], []
    for j in range(2 * reps):
        grp = j // reps
        m = mu * (2 ** (lfc * grp)) * sf[j]
        n = 1 / disp
        p = n / (n + m)
        mat.append(rng.negative_binomial(n, p))
        cols.append(f"{'ctrl' if grp == 0 else 'treat'}_{j % reps + 1}")
    mat = np.array(mat).T
    lines = ["gene," + ",".join(cols)] + [f"G{i:04d}," + ",".join(map(str, row)) for i, row in enumerate(mat)]
    _w(os.path.join(out, "rnaseq_counts.csv"), "\n".join(lines) + "\n")
    _w(os.path.join(out, "rnaseq_samples.csv"),
       "sample,group\n" + "\n".join(f"{c},{c.split('_')[0]}" for c in cols) + "\n")
    return {"de_genes": sorted(f"G{i:04d}" for i in de), "log2fc": {f"G{i:04d}": round(float(lfc[i]), 3) for i in de}}


def make_dose(out, rng):
    import numpy as np
    bottom, top, ic50, hill = 5.0, 100.0, 1.5, 1.2
    conc = np.logspace(-3, 2, 10)
    rows = ["conc_uM,replicate,viability_pct"]
    for c in conc:
        y = bottom + (top - bottom) / (1 + (c / ic50) ** hill)
        for r in range(3):
            rows.append(f"{c:.5g},{r + 1},{y + rng.normal(0, 4):.2f}")
    _w(os.path.join(out, "dose_response.csv"), "\n".join(rows) + "\n")
    return {"ic50_uM": ic50, "hill": hill, "bottom": bottom, "top": top, "tolerance_log10": 0.15}


def make_alignment(out, rng):
    r = random.Random(int(rng.integers(1 << 30)))
    a = "".join(r.choice("ACGT") for _ in range(600))
    b = list(a)
    subs = r.sample(range(20, 580), 18)
    for i in subs:
        b[i] = r.choice([x for x in "ACGT" if x != b[i]])
    del b[300:303]  # 3-nt deletion
    b = "".join(b)
    _w(os.path.join(out, "alignment.fasta"), f">seqA\n{a}\n>seqB\n{b}\n")
    identity = 100 * (600 - 18 - 3) / 600
    return {"substitutions": 18, "deletion_len": 3, "deletion_at": 300,
            "identity_pct_over_alignment_length": round(identity, 2), "tolerance_pct": 0.6}


MAKERS = {"rnaseq": make_rnaseq, "dose-response": make_dose, "alignment": make_alignment}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    s.add_parser("list")
    m = s.add_parser("make"); m.add_argument("name", choices=list(MAKERS) + ["all"])
    m.add_argument("--out", default="examples"); m.add_argument("--seed", type=int, default=7)
    c = s.add_parser("check"); c.add_argument("name", choices=list(MAKERS))
    c.add_argument("--out", default="examples"); c.add_argument("--result", required=True)
    a = ap.parse_args()
    if a.cmd == "list":
        for k, v in EXAMPLES.items():
            print(f"{k:14} {v}")
        return
    if a.cmd == "make":
        import numpy as np
        os.makedirs(a.out, exist_ok=True)
        names = list(MAKERS) if a.name == "all" else [a.name]
        for n in names:
            d = os.path.join(a.out, n)
            os.makedirs(d, exist_ok=True)
            truth = MAKERS[n](d, np.random.default_rng(a.seed))
            _w(os.path.join(d, ".truth.json"), json.dumps(truth))
            _w(os.path.join(d, "TASK.md"), f"# {n}\n\n{EXAMPLES[n]}\n\nDo not open .truth.json; score with "
               f"`examples.py check {n} --out {a.out} --result ...`.\n")
            print(f"made {d}")
        return
    truth = json.load(open(os.path.join(a.out, a.name, ".truth.json")))
    if a.name == "rnaseq":
        called = {l.strip() for l in open(a.result) if l.strip()}
        true = set(truth["de_genes"])
        tp = len(called & true)
        prec = tp / len(called) if called else 0
        rec = tp / len(true)
        print(json.dumps({"called": len(called), "true_de": len(true), "true_positives": tp,
                          "precision": round(prec, 3), "recall": round(rec, 3),
                          "pass": prec >= 0.85 and rec >= 0.5}))
    elif a.name == "dose-response":
        import math
        v = float(a.result)
        err = abs(math.log10(v) - math.log10(truth["ic50_uM"]))
        print(json.dumps({"your_ic50": v, "true_ic50": truth["ic50_uM"], "log10_error": round(err, 3),
                          "pass": err <= truth["tolerance_log10"]}))
    else:
        v = float(a.result)
        t = truth["identity_pct_over_alignment_length"]
        print(json.dumps({"your_identity": v, "expected": t, "pass": abs(v - t) <= truth["tolerance_pct"],
                          "note": "expected = matches / alignment length (600 columns incl. 3-gap)"}))


if __name__ == "__main__":
    main()
