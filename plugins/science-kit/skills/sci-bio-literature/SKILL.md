---
name: sci-bio-literature
description: Find biomedical papers and preprints in PubMed, PubMed Central, Europe PMC, bioRxiv/medRxiv and arXiv, including by PMID/PMCID, and get abstracts or free full text. Where sci-core-lit-review is available, open that first — it holds the rules for reading, checking and citing. 生物医学文献检索、PubMed、预印本。
---

# Biomedical literature sources

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Need | Command |
|---|---|
| Search PubMed + PMC + preprints at once | `scitools search "<query>" -n 50 --abstracts` |
| Peer-reviewed only | `scitools search "<query>" --no-preprints` |
| Reviews only / open access only | `scitools search "<query>" --reviews --open-access` |
| One record by PMID / PMCID / DOI | `scitools paper 23903748` |
| Free full text | `scitools fulltext PMC4221854 --out paper.txt` |
| Citing papers / reference list | `scitools citations <PMID>` · `scitools references <PMID>` |
| Preprints by date + category | `scitools preprint --server biorxiv --start 2026-01-01 --end 2026-06-30 --category "cell biology" --query "fibrosis"` |
| Physics/CS/quant-bio preprints | `scitools arxiv "<query>"` |
| Counts, venues, OA status at scale | `scitools openalex "<query>" -n 100` |

## Europe PMC query syntax

`TITLE:"..."` · `ABSTRACT:"..."` · `AUTH:"Smith J"` · `AFF:"Harvard"` ·
`JOURNAL:"Nature"` · `MESH:"Fibrosis"` · `PUB_YEAR:2024` ·
`FIRST_PDATE:[2020-01-01 TO 2024-12-31]` · `SRC:PPR` (preprints) ·
`OPEN_ACCESS:Y` · `AND` / `OR` / `NOT` / parentheses / `*` wildcard.

## Rules

- Search several phrasings: MeSH term, free text, gene aliases, and the
  mouse and human spellings of a gene.
- A preprint is labelled as a preprint every time it is cited.
- Europe PMC indexes NCT numbers and accessions, so `scitools search
  "NCT01335464"` or `"GSE123456"` finds the papers behind a trial or dataset.
- Verify anything you will cite with `sci-core-citation-check`.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
