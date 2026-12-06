---
name: sci-core-citation-check
description: Check that every reference in a draft, manuscript, grant or answer resolves to the real paper it claims to be, and whether it was retracted or corrected. Use before handing over any write-up with citations, or when asked "are these references real". 核查参考文献、查撤稿、引用真实性。
---

# Citation check

## Tool

`scitools` = `python3 <plugin-root>/scripts/scitools.py` (plugin root = two
directories above this SKILL.md).

## Procedure

1. **Extract references** from the draft into `refs.txt`, one per line.
   Keep the original text of each line (authors, title, journal, year, DOI,
   PMID) — the checker pulls the DOI / PMID / PMCID out of the line if
   present, otherwise matches the whole citation (PubMed citation matcher,
   then Crossref bibliographic search).
2. **Run** `scitools citecheck refs.txt > citecheck.json` (add `--strict` to
   get exit code 3 when anything is not OK, e.g. in a pre-submission script).
3. **Read `issues` and `warnings`** for each reference. The checker already
   compares the first author's surname and the year (±1 for epub vs print)
   with the resolved record and sets MISMATCH when they differ — the DOI may
   point to a different paper. It cannot judge journal abbreviations or
   titles reliably, so also compare `resolved_title / journal` yourself and
   treat a `title:` warning or a `matched_by` other than `identifier` as
   "confirm by reading".
4. For every in-text claim attributed to a reference, spot-check that the
   paper actually supports it (abstract via `scitools paper <id>`; full text
   via `scitools fulltext`). Mark UNSUPPORTED where it does not.
5. **Report** a table:

   | # | Reference as written | Status | Problem | Fix |
   |---|---|---|---|---|

   Status, worst first: RETRACTED · EXPRESSION_OF_CONCERN · MISMATCH ·
   HAS_UPDATES (correction / erratum) · NOT_FOUND · OK (addenda and new
   versions stay OK, listed under `updates`) — plus UNSUPPORTED, which only
   you can assign after reading, and ERROR (lookup failed — retry, do not
   treat as fake).

## Rules

- NOT_FOUND by title search is not proof a paper is fake (books, conference
  papers, non-English journals). Say "could not verify" and why.
- Never "fix" a reference by inventing a DOI. Only replace it with a record
  you resolved.
- Retracted papers must be flagged even if the draft cites them critically.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
