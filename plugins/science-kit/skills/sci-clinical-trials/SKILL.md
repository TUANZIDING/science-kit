---
name: sci-clinical-trials
description: Search ClinicalTrials.gov — trials by condition, intervention, sponsor, status or phase; trial details, endpoints and enrolment; pipeline tables for a disease or drug. Use for "which trials are running for X", endpoint benchmarking, or recruiting status. 临床试验检索、终点比较、在研管线。
---

# Clinical trials (ClinicalTrials.gov v2)

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Trials by condition / intervention / status | `scitools trials --condition "idiopathic pulmonary fibrosis" --intervention nintedanib --status RECRUITING -n 50` |
| Free-text (sponsor, NCT, keyword) | `scitools trials --term "Boehringer Ingelheim fibrosis"` |
| One trial in full | `scitools trial NCT01335464` |
| Results papers | `scitools search "NCT01335464"` (Europe PMC indexes NCT IDs) |

For a drug's approval, label or mechanism use `sci-chem-drug-research`.

## Pipeline / endpoint table

Columns: NCT · phase · status · n · population · arms · primary endpoint
(with time frame) · sponsor · start/completion · results posted? Sort by
phase then start date. When benchmarking endpoints, group trials by primary
endpoint and note which endpoints led to approvals.

## Rules

- Status and dates change: give the lookup date.
- "Completed" ≠ "results posted"; check `has_results` in the search output, or `scitools trial <NCT>` for the results section.
- Never give personal treatment or dosing advice; trial eligibility questions
  go back to the trial team / clinician.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
