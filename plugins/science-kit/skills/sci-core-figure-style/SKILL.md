---
name: sci-core-figure-style
description: Correctness and legibility rules for scientific figures — plots, charts, schematics, multi-panel figures for a paper, poster, grant or talk, including restyling an existing plot or script. Open before drawing any research figure. 科研作图、论文配图、图表规范、多面板图。
---

# Scientific figure style

Apply `assets/sci.mplstyle` (in the plugin root) for matplotlib:
`plt.style.use("<plugin-root>/assets/sci.mplstyle")`.

## Correctness (non-negotiable)

- **Show the data.** For n < ~30 per group plot every point (strip/swarm)
  over the summary; a bar of means alone hides the distribution.
- **Say what error bars are** (SD, SEM, 95% CI) in the legend, and n per
  group, and what n counts (mice, patients, independent experiments).
- Bars start at zero; log axes are labelled as log; never truncate an axis to
  exaggerate an effect without a visible break.
- Same quantity → same axis range across panels that will be compared.
- Statistics annotations name the test and give exact p or the correction.
- Colour-blind safe palettes (Okabe–Ito for categories, viridis/cividis for
  continuous; diverging maps centred on the meaningful zero). Never encode
  meaning in red vs green alone.
- No 3-D bars, no pie charts for more than ~4 categories, no dual y-axes
  unless unavoidable (then colour-match each axis to its series).

## Legibility

- Final size first: single column ≈ 85 mm, 1.5 col ≈ 114 mm, double ≈ 174 mm
  wide. Fonts 6–8 pt at final size (Arial/Helvetica), lines ≥ 0.5 pt.
- Axis labels with units: `Fibrotic area (% of section)`, not `fib_area`.
- Panel letters bold, upper-left, consistent (A, B, C …).
- Remove chart junk: top/right spines, heavy gridlines, redundant legends
  (label lines directly where possible).
- Save both `.pdf` (vector, for journals) and `.png` at 300–600 dpi.

## Multi-panel figures

1. Write the one-sentence claim the figure makes.
2. Order panels as the argument: model/schematic → key result → controls →
   mechanism. Each panel must earn its place in support of the claim.
3. Draft, render, then **look at the rendered file** and critique it as a
   reviewer: is anything unreadable at print size, ambiguous, or unsupported?
   Fix and re-render at least once.

## Schematics

Draw with code (matplotlib patches, graphviz, or SVG) so they are editable;
label every arrow's meaning (activates, inhibits, secretes, differentiates).

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
