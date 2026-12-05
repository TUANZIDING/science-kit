---
name: sci-core-figure-review
description: Review a paper's whole set of figures against its manuscript as a handling editor would and reshape the story — whether Figure 1 hooks, what sits in the wrong figure, what is missing or should be cut, the best order, and which figures the paper needs. Not for composing one figure (use sci-core-figure-composer). 论文图表整体审阅、故事线调整。
---

# Figure-set review (editor's eye)

## Inputs

Manuscript text (abstract, results headings, discussion) and every main and
supplementary figure (render PDFs to PNG with
`python3 <plugin-root>/scripts/pdfx.py render paper.pdf <page> --out pN.png`
and look at them).

## Procedure

1. **Extract the paper's claims**: the one-sentence headline and the 3–6
   supporting claims, from the abstract and results headings.
2. **Map figures → claims**: a matrix with figures/panels as rows and claims
   as columns. Flag claims with no figure, panels supporting no claim, and
   claims spread confusingly across several figures.
3. **Figure 1 test**: within 30 seconds, does it tell a non-specialist what
   the question is and why the answer matters? If it is a methods figure or a
   dataset overview, propose what it should show instead (often the key
   phenotype or a summary schematic).
4. **Flow**: propose an order where each figure answers the question the
   previous one raised. Merge thin figures; split overloaded ones (> ~8
   panels or > 2 claims).
5. **Missing evidence** an editor or referee will ask for: controls,
   orthogonal methods, human relevance, dose/time response, rescue,
   quantification for every representative image.
6. **Cut list**: what moves to supplement and why.
7. **Deliver**: (a) a revised figure outline (Figure → claim → panels),
   (b) a prioritised change list (must / should / nice), (c) per-figure
   style issues referencing `sci-core-figure-style`.

Be candid: say plainly when the data do not yet support the headline.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
