---
name: sci-report
description: Write a report of an analysis or study in which every number is footnoted to the script and output file that produced it, then check it before calling it final. Use when asked for a report, write-up, results section, or lab summary of work done. 分析报告、结果撰写、实验总结。
---

# Traceable report

## Procedure

1. Collect sources: `analysis/*/outputs/numbers.json`, tables, figures, LOG.md.
2. Write `reports/<name>.md`:
   - **Summary** (3–5 sentences: question, approach, main result, caveat)
   - **Data** (source, n, inclusion/exclusion, preprocessing)
   - **Methods** (tests/models, software + versions, multiple-comparison
     handling, seeds)
   - **Results** (one subsection per question; figure + text)
   - **Limitations**
   - **Reproduce** (exact commands, in order)
3. **Footnote every number** to where it came from, e.g.
   `effect 1.8-fold (95% CI 1.3–2.4)[^n3]` with
   `[^n3]: analysis/fap/02_model.py → outputs/numbers.json:"fold_change"`.
   Literature claims cite DOI/PMID (see `sci-citation-check`).
4. **Check before final** — run through this list and fix or state each:
   - every number in the text matches its source file exactly (re-read the
     file; do not trust memory);
   - every figure referenced exists and its legend states n, error bars, test;
   - every citation resolved;
   - no claim stronger than the evidence ("suggests" vs "demonstrates";
     correlation is not mechanism; mouse is not human).
5. Export if asked: `pandoc reports/<name>.md -o reports/<name>.docx` (or
   `.pdf`) when pandoc is available.

## Paths

`<plugin-root>` is two directories above this SKILL.md (plugin install). If the skills were installed with `install.sh` instead, it is `~/.science-kit`.
