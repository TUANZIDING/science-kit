---
name: sci-core-final
description: Make a report's last draft final, or say exactly what stands in the way — runs the automatic checks (numbers vs sources, missing figures, citations, retractions) and a human-judgement checklist. Use when the person says "finalise", "ready to send?", or before submitting a report, thesis chapter or grant section. 定稿检查。
---

# Final check

1. Run `python3 <plugin-root>/scripts/report_check.py <report.md> --root <project> --citations`.
   Every listed problem is blocking until fixed or explicitly accepted by the
   person.
2. Re-run the analysis scripts from a clean state (or `export.py --execute`)
   and confirm `outputs/numbers.json` is unchanged; a report built on stale
   numbers is not final.
3. Checklist (answer each yes/no with evidence):
   - Every claim's strength matches its evidence; limitations section names
     the real weaknesses.
   - Methods let a peer reproduce the work (software versions, parameters,
     seeds, inclusion/exclusion, n per group and what n counts).
   - Figures: legends complete; files referenced exist; style rules met.
   - Citations: resolved, none retracted, each supports its sentence.
   - No placeholder text (TODO, XX, ??, lorem), no leftover comments.
   - Data/code availability statement present if it will be shared.
4. If everything passes, add `Status: final (YYYY-MM-DD)` at the top, export
   if requested (`pandoc report.md -o report.docx|pdf`), and say so. Otherwise
   return the blocking list — do not mark it final.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
