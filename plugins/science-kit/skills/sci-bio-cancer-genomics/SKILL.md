---
name: sci-bio-cancer-genomics
description: Tumour genomics — how often a gene is mutated, amplified or deleted across cohorts (cBioPortal, TCGA/MSK-IMPACT/GENIE) and what clinical evidence links a somatic variant to a therapy (CIViC). 肿瘤基因组、突变频率、变异可成药性。
---

# Cancer genomics

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Which cohorts exist | `scitools cbioportal --list-studies -n 100` |
| Mutation frequency and hotspots for a gene | `scitools cbioportal --gene TP53 --study msk_impact_2017` |
| Clinical evidence for a somatic variant | `scitools civic BRAF` |
| Trials for an actionable alteration | `scitools trials --term "BRAF V600E melanoma" --status RECRUITING` |

Useful study ids: `msk_impact_2017` (pan-cancer, large), `luad_tcga_pan_can_atlas_2018`,
`brca_tcga_pan_can_atlas_2018`, `coadread_tcga_pan_can_atlas_2018`.

## Rules

- **Cohorts are not populations.** MSK-IMPACT is a targeted panel of
  metastatic, treated patients; TCGA is mostly untreated primaries. A
  frequency only means something next to the cohort's composition — state
  the study, n, and sequencing type (panel vs. WES/WGS) every time.
- A panel that does not cover a gene reports 0 % — check coverage before
  concluding a gene is unmutated.
- Distinguish somatic from germline, and driver from passenger; recurrence at
  a hotspot is the usual evidence for a driver.
- CIViC evidence carries a level (A–E) and an AMP/ASCO/CAP tier: report them.
  Preclinical evidence is not clinical actionability.
- Never give treatment advice; actionability questions belong to a molecular
  tumour board.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
