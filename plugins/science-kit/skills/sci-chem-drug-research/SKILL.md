---
name: sci-chem-drug-research
description: Drugs and disease targets — targets ranked for a disease and a drug's mechanism and indications (Open Targets), FDA approvals and marketing status (Drugs@FDA), US label sections (openFDA), and writing an indication dossier. 药物研究、靶点-疾病关联、FDA批准与说明书、适应症报告。
---

# Drug and target research

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Resolve a disease/target/drug to an id | `scitools opentargets --search "pulmonary fibrosis"` |
| Targets ranked for a disease | `scitools opentargets --disease EFO_0000768 -n 50` |
| A target's tractability and diseases | `scitools opentargets --target ENSG00000163513` |
| A drug's mechanism and indications | `scitools drug pirfenidone` |
| Approval, sponsor, marketing status | `scitools drugsatfda nintedanib` |
| Label: boxed warning, dosing, interactions | `scitools druglabel nintedanib` |
| Trials | `sci-clinical-trials` |

## Indication dossier

When asked for a landscape or dossier, write these sections, each cited:

1. **Disease** — definition, epidemiology, natural history, EFO/MONDO id.
2. **Standard of care** — approved drugs with mechanism, approval year,
   effect size from the pivotal trial, tolerability.
3. **Unmet need** — stated concretely (what the current drugs fail to do).
4. **Target landscape** — Open Targets association scores with the evidence
   types behind them, plus tractability and known safety liabilities.
5. **Pipeline** — trial table by phase (`sci-clinical-trials`).
6. **Regulatory endpoints** — the endpoints that actually supported
   approvals in this indication, and their accepted measurement.
7. **Open questions and risks.**

## Rules

- An Open Targets association score is an aggregate of heterogeneous evidence
  (genetics, expression, text mining). Say what drives a high score — a
  genetics-driven score is far stronger than a literature-driven one.
- Quote the label as the label, with its effective date; never give personal
  dosing or treatment advice.
- Approval status is country-specific: openFDA is the US only.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
