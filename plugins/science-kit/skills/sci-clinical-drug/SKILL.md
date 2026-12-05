---
name: sci-clinical-drug
description: Look up clinical trials (ClinicalTrials.gov), FDA drug labels (openFDA) and drug mechanisms (ChEMBL); build an indication or drug landscape. Use for "which trials are running for X", a drug's boxed warning, dosing, contraindications, mechanism or targets, or a competitive landscape. 临床试验、药物说明书、药物机制、适应症格局。
---

# Clinical and drug lookups

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Trials by condition / intervention / status | `scitools trials --condition "idiopathic pulmonary fibrosis" --intervention nintedanib --status RECRUITING -n 30` |
| FDA label sections | `scitools druglabel nintedanib` |
| Mechanism and target IDs | `scitools chembl pirfenidone` |
| Supporting papers | `scitools search "<drug> <indication> randomized" --sort "CITED desc"` |

## Indication landscape (when asked for one)

Sections: disease burden · standard of care · unmet need · approved drugs
(mechanism, approval) · pipeline by phase (trials table: NCT, phase, n,
status, primary endpoint, sponsor) · accepted regulatory endpoints · key
trials and their readouts · open questions. Every row cites an NCT number,
label, or DOI/PMID.

## Rules

- Never give personal dosing advice; quote the label and say it is the label.
- Trial status changes — state the date of the lookup.
- Distinguish completed-with-results from completed-without-posted-results.

## Paths

`<plugin-root>` is two directories above this SKILL.md (plugin install). If the skills were installed with `install.sh` instead, it is `~/.science-kit`.
