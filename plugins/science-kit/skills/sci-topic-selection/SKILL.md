---
name: sci-topic-selection
description: Generate and rank 3–5 candidate research topics (e.g. a signalling-pathway question in a disease model) with novelty, feasibility and significance scores grounded in a literature search, then turn the chosen one into a wet-lab-ready aims outline. Use for 选题, 课题设计, finding an innovative research question, or grant aims. 医学科研选题、创新性评估、国自然思路。
---

# Evidence-grounded topic selection

The human chooses the direction; your job is candidates with honest evidence.

## Procedure

1. **Scope** — disease/tissue, model systems available (cells, mice,
   patient samples), techniques the lab can run, time and budget horizon.
   Ask for whatever is missing that changes the candidates.
2. **Map the field** with `sci-core-lit-review`: what is established, what is
   contested, what is recent (last 3 years), and which reviews list open
   questions. Use `sci-bio-gene-protein-lookup` / `sci-bio-pathways` / `sci-bio-omics-datasets` for pathway/network context and `geo` for
   public datasets that could give preliminary data.
3. **Generate 3–5 candidates**, each a falsifiable question
   ("Is X required for Y in Z after W?"), not a theme.
4. **Novelty check each candidate**: search the exact combination
   (gene + cell type + condition + model) and near variants; list the closest
   prior papers with DOI/PMID. If someone has already shown it, say so and
   drop or reshape the candidate.
5. **Score** (1–5, with one-line justification each):
   - Novelty (closest prior work cited)
   - Significance (clinical or mechanistic stake)
   - Feasibility (models, reagents, readouts available; time)
   - Risk / falsifiability (what result would kill it; is there a plan B)
   - Preliminary-data path (public dataset or quick pilot)
   Present as a table + a short opinion per candidate. Do not pick for the
   person unless asked; say which you would choose and why.
6. **After the person chooses**: aims outline — central hypothesis, 2–3
   aims, each with experiments (model, groups, n with a power rationale,
   readouts, controls, expected vs. alternative outcomes), timeline, and the
   key references. Run `sci-core-citation-check` on the references.

## 基金维度（中国用户）

除了文献新颖性，用 `sci-cn-nsfc` 查该方向的 NSFC 资助格局：已资助多少、
哪个学部、哪些团队。竞争密度和机会窗口对选题的影响不亚于文献空白。
US federal funding: `sci-core-grants-gov`.

## Retrospective validation (optional)

To test the procedure, pick a published high-impact paper, restrict searches
to before its publication date (`--since` + a `FIRST_PDATE` upper bound in the
query), and see whether its question appears among your candidates.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
