---
name: sci-core-analysis
description: Reproducible scientific data analysis — clean, merge or reshape a data table, compute statistics, fit a model, run a simulation, parse instrument or sequence files, or check a numerical claim. Use before answering any question that needs numbers computed from research data. 数据分析、统计检验、建模、可重复分析。
---

# Reproducible analysis

Every number you report must come from code that ran in this session, saved
to a file someone else can rerun. Never compute research statistics in your
head or estimate them in prose.

## Layout (create in the working project)

```
analysis/<short-name>/
  00_load.py        # read raw data, validate, write data/clean.parquet|csv
  01_<step>.py      # one script per step; each reads files and writes files
  outputs/          # tables (.csv), figures (.png + .pdf), numbers.json
  LOG.md            # what was run, when, and what came out
  runs.jsonl        # scitools provenance: export SCITOOLS_LOG=analysis/<short-name>/runs.jsonl
  requirements.txt  # exact versions: `pip freeze | grep -iE 'pandas|numpy|scipy|statsmodels|...'`
```

Raw input files are never modified; copy or read them.

## Procedure

1. **Look before computing.** Print shape, dtypes, head, missingness, unique
   counts of key columns, and units. Write what each column means in LOG.md.
   Ask the person when a column's meaning or the unit of analysis
   (animal vs. cell vs. well) is unclear — it decides the statistics.
2. **State the question and the test before running it**: outcome, groups,
   unit of replication, paired or not, number of comparisons.
3. **Choose methods deliberately**
   - Check distribution/variance assumptions; fall back to non-parametric or
     use a model that fits the data (GLM, mixed model for repeated measures
     or nested data such as cells within mice).
   - Correct for multiple comparisons (Holm, BH-FDR) and say which.
   - Report effect sizes with 95% CIs, not only p-values. Give exact p.
   - Pseudo-replication (technical replicates as n) is an error: aggregate
     to the biological unit first.
   - Set and record random seeds.
4. **Write results to files**: `outputs/numbers.json` holds every number you
   will quote, keyed by name. Quote from that file, not from memory.
5. **Figures**: follow `sci-core-figure-style`.
6. **Log**: append to LOG.md the command, date, input file hash
   (`sha256sum`), and the key outputs.
7. **Answer** with the result, the method in one or two sentences, n per
   group, effect size + CI + p, and the caveats (assumptions, outliers,
   power). Point to the script that produced each number.

## Environment

Run `python3 <plugin-root>/scripts/scitools.py doctor` once if imports fail or the
machine is new (`sci-core-doctor`). Install missing packages into the
project's virtualenv/conda env, never silently into system Python, and record
them in requirements.txt. To hand the work to a colleague use
`sci-core-export`; to try the workflow on data with known answers use
`sci-core-examples`. Domain skills (`sci-bio-*`, `sci-chem-*`,
`sci-biochem-*`) say which database or tool to use for each kind of data.

## Never

- Invent data, fill missing values silently, or drop outliers without saying
  so and showing results both ways.
- Report a library's output you did not actually get. If a package cannot be
  installed, say so and do what is possible.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
