---
name: sci-bio-single-cell
description: Single-cell and tissue expression — integrating scRNA-seq batches with scvi-tools/scanpy, cell-type identity and markers (CZ CELLxGENE CellGuide), and bulk tissue expression and eQTLs (GTEx). 单细胞整合、细胞类型注释、组织表达、eQTL。
---

# Single-cell and expression

## Lookups

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Which tissues express a gene, how strongly | `scitools gtex TGFBR2` |
| Is a variant an eQTL for a gene | `scitools gtex-eqtl TGFBR2 --tissue Muscle_Skeletal` |
| What a cell type is and its markers | `scitools cellguide fibroblast` |

GTEx is **bulk** RNA-seq: a tissue-level median hides which cell type
expresses the gene. Say so when using it to argue about a cell population.

## Analysing single-cell data

Needs `scanpy` (+ `scvi-tools` for integration); install into the project
environment with the person's agreement. Follow `sci-core-analysis`: numbered
scripts, outputs to files, seeds recorded.

Standard path, with the decisions that actually matter:

1. **QC per sample** — filter on counts, genes, and % mitochondrial reads.
   Choose thresholds from the data's own distributions (plot them), not from
   remembered defaults; record them. Flag doublets (`scrublet`/`solo`).
2. **Normalise** (`sc.pp.normalize_total` + `log1p`), select HVGs per batch.
3. **Integrate** only if batches are confounded with biology you must
   compare: `scVI` (unsupervised) or `scANVI` (with known labels). Always
   show the pre-integration embedding too — over-integration erases real
   biological difference between conditions.
4. **Cluster** (Leiden) at several resolutions; the resolution is a choice,
   not a result. Annotate with known markers (CellGuide, the tissue's
   literature), and say which clusters are uncertain.
5. **Differential expression between conditions**: aggregate counts to
   **pseudobulk per sample** and test with a negative-binomial model.
   Per-cell Wilcoxon tests treat cells as replicates — that is
   pseudo-replication and inflates significance; do not report it as a
   between-condition result.
6. Report: n samples per condition (not just n cells), cells per sample,
   integration method, and the resolution used.

For a reference atlas, map onto it (`scvi.model.SCVI.load_query_data`) rather
than re-clustering from scratch, and keep the reference's labels.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
