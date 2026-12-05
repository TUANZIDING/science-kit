---
name: sci-bio-gene-regulation
description: Transcriptional regulation — TF binding motifs (JASPAR), ChIP-seq-derived binding sites (UniBind), genome-browser tracks and conservation (UCSC), and non-coding RNA families (Rfam). 转录因子motif、结合位点、保守性、非编码RNA。
---

# Gene regulation

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| A TF's binding motif (PFM) | `scitools jaspar SMAD3` · `scitools jaspar --matrix-id MA0795.1` |
| Where a TF actually binds (ChIP-seq) | `scitools unibind SMAD3` |
| Conservation, ENCODE tracks, CpG islands | `scitools ucsc --genome hg38 --track phyloP100way --region chr3:30600000-30601000` |
| Which tracks exist | `scitools ucsc --list-tracks --genome hg38` |
| ncRNA family, consensus structure | `scitools rfam --accession RF00005` |
| Promoter sequence to scan | `scitools seq --region "3:30606000-30608000" --type genomic` |

## Rules

- **A motif match is not a binding site.** A 6–10 bp PFM occurs by chance
  every few hundred bp. Require experimental support (UniBind/ENCODE
  ChIP-seq in a relevant cell type), accessibility (ATAC/DNase), and
  conservation before claiming regulation — and name the cell type, because
  binding is cell-type specific.
- Say which genome build and which cell line/tissue every track comes from.
- Conservation (phyloP/phastCons) supports function but does not identify
  which TF acts there.
- Sequence-based predictors (Enformer/Borzoi) and genomic language models
  (Evo 2) are not bundled here: this kit cannot run them. Say so plainly and
  offer the lookups above, or point to the model's own repository if the
  person wants to run it themselves.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
