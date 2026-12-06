---
name: sci-clinical-reporting-check
description: Check a clinical manuscript against its reporting guideline item by item (CONSORT 2025 for randomised trials, STROBE for cohort/case-control/cross-sectional studies, TRIPOD+AI for prediction models, PRISMA 2020 for systematic reviews, READUS-PV for FAERS/VigiBase/JADER disproportionality analyses), with every "reported" item backed by an exact quote from the manuscript, and produce the filled checklist and a fix list before submission. Use when asked to "check against CONSORT/STROBE/TRIPOD/PRISMA/READUS-PV", "fill in the reporting checklist", "is this manuscript ready to submit", or when a journal asks for a checklist. 报告规范自查、填写 CONSORT/STROBE/TRIPOD/PRISMA/READUS-PV 清单、投稿前检查。
---

# Reporting-guideline check

## Tool

`gcheck` = `python3 <plugin-root>/scripts/guidelinecheck.py` (plugin root =
two directories above this SKILL.md). Standard library only; reads `.md`,
`.txt`, `.docx`, and `.pdf` (PDF needs `pdftotext`).

## 1. Pick the guideline (ask if the design is unclear)

| Study design | Guideline | Shipped here |
|---|---|---|
| Randomised trial | CONSORT 2025 | `consort-2025` |
| Cohort, case-control, cross-sectional | STROBE | `strobe-2007` |
| Prediction model, regression or machine learning (development, validation, or both) | TRIPOD+AI (supersedes TRIPOD 2015) | `tripod-ai-2024` (`--stage D` development only, `--stage E` validation only) |
| Trial protocol | SPIRIT 2025 | no: use the official checklist |
| Systematic review / meta-analysis | PRISMA 2020 | `prisma-2020` |
| Diagnostic accuracy | STARD 2015 | no |
| Case report | CARE | no |
| Animal study | ARRIVE 2.0 | no |
| Economic evaluation | CHEERS 2022 | no |
| Routinely collected data (EHR, claims, registries) | RECORD, on top of STROBE | STROBE only |
| Mendelian randomisation | STROBE-MR | no |
| LLM-based prediction or text models | TRIPOD-LLM | no |
| Pharmacovigilance disproportionality (FAERS, VigiBase, JADER, EudraVigilance) | READUS-PV | `readus-pv-2024` |

For a design marked "no", say which guideline applies, link the EQUATOR
Network page (https://www.equator-network.org), and do the same
quote-backed, item-by-item review by hand. Do not reconstruct a checklist's
items from memory. Many designs have extensions (cluster, non-inferiority,
crossover, pilot trials). Name the one that applies and say the shipped core
checklist does not cover its extra items.

## 2. Procedure

1. `gcheck prepare <guideline> manuscript.docx --out checklist.json`
   The worksheet lists every item, with up to three **candidate** passages
   (line number and sentence) found by keyword. Candidates are leads for
   where to look. They are not evidence.
2. **Read the manuscript** (whole text: methods, results, tables, figure
   legends, declarations), and for each item set:
   - `status`: `reported` (everything the item asks for is there) ·
     `partial` (some of it is there) · `missing` · `not_applicable`
   - `quote`: for reported or partial, one **exact** sentence copied from the
     manuscript that shows it
   - `location`: section, or page and line
   - `fix`: for partial or missing, what to add and where, in one sentence;
     for not_applicable, why
   Read the item text literally. Multi-part items (CONSORT 26, STROBE 16a,
   TRIPOD 20b) are `partial` unless every part is there.
3. `gcheck verify checklist.json manuscript.docx --md checklist.md`
   This is refused when a quote is not in the manuscript, a status is
   missing, or a partial/missing item has no fix. Fix the worksheet and rerun
   until it reports `"valid": true`.
4. **Report** to the person:
   - completeness (`counts`): reported / partial / missing / not applicable
   - the "To fix before submission" list, highest-impact first (registration,
     primary outcome definition, sample size, missing data, flow numbers,
     effect sizes with CIs, harms)
   - the path to `checklist.md`, which can be pasted into the journal's
     checklist with page numbers added at proof stage

## Rules

- "Reported" needs a quote that `verify` accepts. Never mark an item
  reported because a keyword appeared or because the paper "probably" says it.
- A statement in a supplement or protocol counts only if that text is in
  the file being checked. Otherwise mark it `partial` and say "confirm it is
  in Supplement X".
- Do not edit the manuscript unless asked. When asked, draft the missing
  sentences in the manuscript's own terms, and never invent values
  (registration numbers, dates, sample-size assumptions, numbers of
  participants). Leave `[[to fill: ...]]` placeholders instead.
- A complete checklist is about how fully the study is reported, not how
  good it is. Say so if the person seems to read it as a quality score.
- Item wording is from the official checklists. CONSORT, STROBE, TRIPOD+AI
  and PRISMA are CC BY; READUS-PV is CC BY-NC 4.0 (non-commercial use only).
  Cite the guideline paper the worksheet names when the checklist goes to a
  journal.
- Abstract checklists (CONSORT, TRIPOD+AI, PRISMA, READUS-PV for abstracts)
  are not shipped: check the abstract against the official abstract
  checklist by hand when the journal asks for it.

---

`<plugin-root>` is the directory two levels above this file. It contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
