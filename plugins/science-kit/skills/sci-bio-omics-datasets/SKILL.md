---
name: sci-bio-omics-datasets
description: Find public omics datasets to reanalyse — expression (GEO, ArrayExpress), proteomics (PRIDE), metabolomics (MetaboLights) and metagenomics (MGnify) — and read what a GSE/E-MTAB/PXD/MTBLS/MGYS accession contains. 公共数据集检索、GEO、蛋白组、代谢组。
---

# Public omics datasets

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Data type | Command |
|---|---|
| RNA-seq, microarray, single-cell (GEO) | `scitools geo "fibro-adipogenic progenitor irradiation" -n 20` |
| Functional genomics (ArrayExpress/BioStudies) | `scitools arrayexpress "muscle fibrosis"` |
| Proteomics (PRIDE) | `scitools pride "skeletal muscle fibrosis"` |
| Metabolomics (MetaboLights) | `scitools metabolights --accession MTBLS1234` |
| Metagenomics (MGnify) | `scitools mgnify "gut microbiome fibrosis"` |
| The paper behind an accession | `scitools search "GSE123456"` |

## Judging a dataset before you commit to it

Record for each candidate: accession · platform/technology · organism ·
n per group and the actual design (paired? time course? batches?) ·
tissue/cell type · whether raw and processed files are both available ·
the publication · licence/controlled access.

- **Check the design, not the title.** Sample characteristics in the GEO
  record decide whether the dataset can answer your question; titles mislead.
- Human data may be controlled access (dbGaP/EGA) even when the GEO record is
  public — the counts matrix may be absent.
- Processed matrices use different pipelines and normalisations between
  studies; do not merge them without reprocessing or explicit batch handling.
- Note the reference genome/annotation version; results are not comparable
  across builds.

## Downloading

Give the accession and the FTP link rather than bulk-downloading. Fetch only
what the analysis needs (usually the processed matrix and the sample table),
and record the download date and file checksum in the analysis LOG.md
(`sci-core-analysis`).

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
