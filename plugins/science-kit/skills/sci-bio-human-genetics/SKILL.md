---
name: sci-bio-human-genetics
description: Human variants and genes — population allele frequencies and gene constraint (gnomAD), trait associations (GWAS Catalog, FinnGen) and clinical curation (ClinGen), plus predicted variant consequences. 人类遗传变异、等位基因频率、GWAS、临床解读。
---

# Human genetics

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Allele frequency of a variant | `scitools gnomad --variant 3-30691872-G-A` |
| How constrained a gene is (pLI, LOEUF) | `scitools gnomad --gene TGFBR2` |
| Published GWAS hits | `scitools gwas --rsid rs699` · `scitools gwas --gene TGFBR2` |
| Phenome-wide scan in a Finnish biobank | `scitools finngen 3-30691872-G-A` |
| Gene–disease validity, dosage sensitivity | `scitools clingen HGNC:11773` |
| Predicted consequence | `scitools vep --rsid rs699` |

## Rules that keep this honest

- **Frequency is population-specific.** Report the per-population counts, not
  only the global AF; a variant rare overall can be common in one ancestry
  group. Give the gnomAD version (v4 ≠ v2) and whether it is exomes or
  genomes.
- **Constraint describes the gene, not your variant.** A low LOEUF means
  loss-of-function is depleted in the population; it says nothing about a
  specific missense change.
- **GWAS hits tag a locus, not a gene.** The lead SNP is usually
  non-coding and the nearest gene is often not the causal one. Say "associated
  locus", and look for colocalisation with an eQTL (`scitools gtex-eqtl`)
  before naming a gene.
- **In-silico predictions are not evidence of pathogenicity** on their own
  (SIFT/PolyPhen are supporting-level at most under ACMG). For clinical
  interpretation, defer to ClinGen/ClinVar expert-panel classifications and
  say when a variant is of uncertain significance.
- This is never a clinical diagnosis. Variant interpretation for a patient
  belongs to a clinical genetics service; say so when the question sounds
  personal.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
