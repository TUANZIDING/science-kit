---
name: sci-lit-review
description: Find the papers on a scientific or medical question and say what they show, with every citation checked against a database. Use for literature reviews, "what does the evidence say", who first showed X, finding a half-remembered paper, research gaps, or comparing methods/treatments. 文献综述、查文献、证据梳理、研究空白。
---

# Literature review with verified citations

Papers in your memory may be wrong, merged, or invented. Every paper you name
must come from a search result in this session, never from recall alone.

## Tool

`scitools` = `python3 <plugin-root>/scripts/scitools.py` (the plugin root is two
directories above this SKILL.md). Stdlib only; needs network.

| Need | Command |
|---|---|
| Search PubMed + PMC + preprints | `scitools search "<query>" -n 25 [--since 2018] [--sort "CITED desc"] [--abstracts] [--no-preprints]` |
| Resolve one paper (DOI/PMID/PMCID/title) + retraction flag | `scitools paper <id>` |
| Open-access full text | `scitools fulltext <PMCID or DOI> --out paper.txt` |
| Who cites a paper | `scitools citations <PMID> -n 50` |

Europe PMC query syntax works in `search`: `TITLE:"..."`, `AUTH:"Smith J"`,
`MESH:"Fibrosis"`, `AND/OR/NOT`, `SRC:PPR` (preprints only).

## Procedure

1. **Frame the question** in one line (PICO for clinical questions:
   population, intervention, comparator, outcome). Write down 2–4 query
   variants: synonyms, MeSH terms, gene aliases, mouse vs human names.
2. **Search broad, then narrow.** Run every variant; also run a
   `--sort "CITED desc"` pass to catch landmark papers and a `--since <year-3>`
   pass for recent work. Keep a running table: id, year, design, n, finding.
3. **Read before you claim.** Abstract at minimum (`--abstracts`); for any
   paper the conclusion rests on, read the full text when open access. Note
   species, model, sample size, and whether the claim is the paper's main
   result or a side remark.
4. **Grade the evidence.** For each claim say what kind of evidence backs it:
   RCT / meta-analysis / cohort / case series / animal / in vitro / preprint
   (not peer reviewed). Flag contradictions between papers explicitly rather
   than averaging them away.
5. **Check every citation** (see `sci-citation-check`): run `scitools paper`
   on each one you will cite. Drop anything NOT_FOUND; mark RETRACTED or
   corrected papers as such.
6. **Write the answer**: direct answer first, then evidence grouped by
   claim, then gaps / open questions, then a reference list with DOI or PMID
   for every entry. State the search date and queries used so the review can
   be repeated.

## Rules

- Never fabricate a DOI, PMID, author list, journal or year. If you could not
  find a paper you half-remember, say so.
- Say "no paper found" rather than stretching a loosely related paper to fit.
- Preprints are labelled as preprints every time they are cited.
- Quote sparingly (under ~15 words); paraphrase findings.

## Paths

`<plugin-root>` is two directories above this SKILL.md (plugin install). If the skills were installed with `install.sh` instead, it is `~/.science-kit`.
