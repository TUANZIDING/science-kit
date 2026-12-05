---
name: sci-core-examples
description: Three worked examples with simulated data and known answers — bulk RNA-seq differential expression, dose-response IC50 fitting, and pairwise sequence alignment. Use when the person asks what the plugin can do, wants a demo, has no data yet, or names an example. 演示示例、自测。
---

# Worked examples

```bash
E="python3 <plugin-root>/scripts/examples.py"
$E list
$E make all --out examples/          # writes data + TASK.md (+ hidden .truth.json)
```

Run each as a real analysis following `sci-core-analysis` (scripts in
`analysis/<example>/`, numbers in `outputs/numbers.json`, figure per
`sci-core-figure-style`), **without reading `.truth.json`**. Then score:

```bash
$E check rnaseq --out examples/ --result analysis/rnaseq/outputs/de_genes.txt   # one gene id per line
$E check dose-response --out examples/ --result <IC50 in µM>
$E check alignment --out examples/ --result <% identity>
```

Suggested methods: rnaseq — negative-binomial GLM (PyDESeq2 or edgeR/DESeq2
in R) with BH-FDR 0.05; a plain t-test on log-CPM is expected to miss many
genes, which is a useful teaching point. dose-response — 4-parameter
logistic fit (`scipy.optimize.curve_fit`) on log-concentration with a
bootstrap CI. alignment — Needleman–Wunsch (Biopython `PairwiseAligner`,
global, affine gaps).

Show the person the result, the score, and a short report (`sci-core-report`).

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
