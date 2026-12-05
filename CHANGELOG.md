# Changelog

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

75 commands, 30 skills.

## 0.2.0 — 2026-12-05

Full Claude Science skill coverage: 14 core skills (lit-review,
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
