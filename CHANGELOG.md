# Changelog

## 0.4.0 — 2026-12-06

**Security**
- `doctor` no longer prints the full `HTTPS_PROXY` value. It shows only
  `scheme://host:port` and notes when credentials were hidden, so pasting
  doctor output into an issue cannot leak a proxy password or token.

**Citation checking (`citecheck`)**
- New `MISMATCH` status: the first author's surname and the year (±1 for
  epub vs print) cited in each line are compared with the resolved record;
  `issues` says what differs ("first author: cited Smith, record has Zhou").
  Accents and particles are folded, and a co-author cited as first author is
  reported as such.
- Lines without a DOI, PMID or PMCID are matched by the PubMed citation
  matcher, then Crossref bibliographic search, instead of an exact-title
  search that almost always failed; `matched_by` records which.
- Post-publication updates are graded: `RETRACTED` > `EXPRESSION_OF_CONCERN`
  (new) > `HAS_UPDATES` (correction / erratum). Addenda and new versions stay
  `OK` and are listed under `updates`.
- A retraction *notice* is no longer itself flagged as a retracted paper.
- `--strict` exits with code 3 when any reference is not OK.

**Provenance**
- `scitools --log FILE` (or `SCITOOLS_LOG`) appends one JSON line per run:
  UTC time, scitools version, command and arguments, exit code, duration and
  the SHA-256 of the output. `export.py` copies `runs.jsonl` into the bundle.
- `scitools --version`.

**Fixes**
- New `crossref` command (cross-discipline works search with author, journal,
  date and type filters). `sci-core-lit-review` already told agents to use it,
  but it did not exist.
- `arxiv --sort relevance|submittedDate|lastUpdatedDate` (also documented but missing).
- Corrected counts in the docs: 30 skills, 74 commands.

**Tests and CI**
- `tests/`: offline stdlib `unittest` suite (identifiers, proxy redaction,
  citation parsing and comparison, update grading, citecheck end to end on
  fixtures, provenance log) plus repository checks (all manifest versions
  agree, Codex manifest points at the skills, every skill's front matter,
  every `scitools <command>` and `--flag` a skill cites exists, documented counts).
- GitHub Actions: tests on Python 3.8 and 3.12 for every push and pull
  request; a weekly live `doctor` run that opens or updates an issue when a
  data source stops answering.

**Wording**
- Descriptions no longer say "Claude Science-style" or "mirroring Claude
  Science". The README now says the skill scope was informed by Claude
  Science's public skill list and that this is an independent implementation
  of a subset. The 0.2.0 entry below originally said "full coverage"; that
  overstated it.

## 0.3.1 — 2026-12-06

- Restore CELLxGENE Cell Guide metadata, GWAS Catalog v2 associations, ClinGen curation records, CIViC gene queries, BindingDB affinities and Rhea reactions.
- On Apple Silicon macOS, supplement Python’s default TLS trust store with the existing Homebrew CA bundle when available. This restores verified HTTPS access to ClinGen, UCSC and RCSB PDB on affected installations.
- Exercise the updated data queries in the built-in database self-check.

## 0.3.0 — 2026-12-05

**NSFC / 国家自然科学基金**
- New `sci-cn-nsfc` skill and `scitools nsfc`: find NSFC-funded work, grant
  numbers and their 学部, and a grant's publication output, via funding
  acknowledgements in Europe PMC. Works for any funder with `--agency`.
  Explicitly does not touch the NSFC portal's encrypted search or captcha.

**Closing gaps against Claude Science's MCP servers**
- Literature: `idconvert` (PMID/PMCID/DOI), `related`, `lookup` (free-text
  citation → paper), `published` (has this preprint appeared in a journal?).
- Trials: `endpoints` (compare primary endpoints across a condition),
  `investigators` (PIs and sites), `eligibility`.
- FDA safety: `faers` (adverse events), `recalls`, `device` (510k / PMA /
  MAUDE / classification / recall), `vaers`.
- Chemistry: `admet` (ChEMBL computed descriptors).

**Compliance**
- All NCBI calls now send `tool=` and `email=` and are rate-limited to NCBI's
  3 requests/second (10 with `SCITOOLS_NCBI_API_KEY`), as NCBI's usage policy
  requires. Set `SCITOOLS_EMAIL` before any large job.

**Declarations**
- `DATA_SOURCES.md` — every host, its terms and licence, and what this kit
  will not do (no captcha solving, no login automation, no bulk mirroring).
- `DISCLAIMER.md` — not affiliated with Anthropic; not clinical advice.
- `CITATION.cff`, `SECURITY.md`, `CONTRIBUTING.md`, this changelog.

74 commands, 30 skills.

## 0.2.0 — 2026-12-05

Skills modelled on Claude Science's public list (a subset; originally described as "full coverage"): 14 core skills (lit-review,
citation-check, pdf-explore, read-many, analysis, figure style / composer /
review, report, final, export, doctor, examples, grants-gov) and 12 domain
skills (literature, gene-protein-lookup, pathways, omics-datasets,
single-cell, human-genetics, cancer-genomics, gene-regulation,
protein-structure, protein-design, small-molecules, drug-research), plus
sci-clinical-trials, sci-paper-reader and sci-topic-selection.

Added the `reader` subagent, four slash commands, and `pdfx.py`,
`report_check.py`, `export.py`, `examples.py`.

Fixes: DOIs containing parentheses were truncated, so a reference like
`10.1016/S0140-6736(97)11096-0` was wrongly reported as not found; GO
annotations came back without term names; Open Targets queries used field
names that no longer exist.

## 0.1.0 — 2026-12-05

First release: 10 skills, one dependency-free CLI, dual manifests so the same
repository installs as a plugin in both Claude Code and Codex.
