---
name: sci-core-figure-composer
description: Compose one publication-grade multi-panel figure that makes a single claim from the user's data, panel by panel, with an adversarial review loop; or rebuild an existing multi-panel figure. Use for "make Figure 2 for the paper", a figure for a grant or poster from real data. Not for one standalone plot (use sci-core-figure-style). 多面板组图、论文主图。
---

# Multi-panel figure composer

Read `sci-core-figure-style` first; every panel obeys it.

## 1. Claim and storyboard (write it down before plotting)

- **Claim**: one sentence the figure proves (e.g. "Loss of TGFBR2 in FAPs
  after irradiation reduces collagen deposition without impairing
  regeneration").
- **Storyboard**: a table — panel letter · what it shows · data file ·
  plot type · why the claim needs it. Typical arc: design/schematic → main
  effect → quantification → specificity/controls → mechanism → summary model.
- Drop any panel that does not support the claim; move it to supplement.
- Fix the final width (85 / 114 / 174 mm) and a grid (e.g. 2 rows × 3)
  before drawing.

## 2. Build

- One script `figures/figN.py` that builds every panel from data files with
  `plt.subplot_mosaic` or `GridSpec`, using `assets/sci.mplstyle`.
- Shared axes for comparable panels; one colour per condition across the
  whole figure (a legend panel or direct labels, not a legend per panel).
- Panel letters via `ax.text(-0.15, 1.05, "A", transform=ax.transAxes, weight="bold")`.
- Statistics computed in the analysis scripts and read from
  `outputs/numbers.json`, never re-typed.
- Save `figN.pdf` + `figN.png` (600 dpi) and a draft legend `figN_legend.md`
  (title sentence = the claim; then per-panel description, n, error bars,
  tests).

## 3. Adversarial review loop (at least 2 rounds)

Open the rendered PNG and review it as a hostile referee:
1. Can each panel be read at final print size? (zoom to 100 %)
2. Does every panel support the claim, and does the figure show the strongest
   alternative explanation being ruled out?
3. Are n, error bars, tests and units stated? Any pseudo-replication?
4. Consistency: colours, fonts, axis ranges, ordering of groups.
5. Is anything misleading (truncated axes, cherry-picked image, dual axes)?
Write the issues as a numbered list, fix them in the script, re-render,
re-review. Stop only when a round finds nothing material; report the
remaining judgement calls to the person.

## 4. Micrographs and blots

Representative images must state how they were chosen; keep scale bars;
apply identical display ranges across conditions; never splice lanes
without a visible divider and a statement in the legend.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
