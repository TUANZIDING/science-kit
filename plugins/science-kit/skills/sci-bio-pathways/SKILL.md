---
name: sci-bio-pathways
description: Map genes and proteins to pathways (Reactome), functional networks (STRING), physical interactions (IntAct) and curated complexes (Complex Portal), including enrichment of a gene list. 通路富集、蛋白互作网络、复合物。
---

# Pathways, networks and complexes

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Pathway over-representation for a gene list | `scitools pathways "TGFBR2,SMAD2,SMAD3,PDGFRA,COL1A1" [--species "Mus musculus"]` |
| Functional association network | `scitools string "TGFBR2,SMAD2,SMAD3" --score 700` |
| Experimentally detected binding partners | `scitools intact TGFBR2` |
| Curated complexes containing a protein | `scitools complex TGFBR2` |

## Interpreting enrichment honestly

- **Background matters.** Reactome's default background is the whole
  annotated genome. For a differential-expression result the correct
  background is the genes *tested* (expressed in that tissue). Say which
  background was used; if it was the default, flag that it inflates
  significance.
- Report FDR, not raw p, and the overlap size (`found / total`). A pathway
  "hit" of 2 genes out of 300 is noise.
- Pathways overlap heavily — a list of 40 significant terms is usually 5
  themes. Group them before reporting.
- Enrichment shows association, never causation or direction. It does not
  say the pathway is activated; for that you need directional evidence.

## Networks

- A STRING edge is a *functional association* combining text mining,
  co-expression, databases and experiments — not proof of binding. Say which
  evidence channels support an edge you rely on; use `--score 700` (high) or
  900 (highest) for claims.
- IntAct gives physical interactions with a detection method and a paper:
  prefer these when the claim is "X binds Y", and name the method
  (two-hybrid and pull-down are weaker than co-crystal).

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
