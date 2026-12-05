---
name: sci-paper-reader
description: Read one paper (PDF, PMCID, DOI or link) deeply — structured summary, methods critique, figure-by-figure reading, and what it does and does not show. Use when asked to summarise, critique, journal-club, or extract details (n, model, reagents, values) from a specific paper. 精读论文、文献汇报、方法学评价。
---

# Deep reading of one paper

## Get the text

- PMCID / DOI with open access: `python3 <plugin-root>/scripts/scitools.py fulltext <id> --out paper.txt`
- PDF file: `pdftotext -layout paper.pdf paper.txt` (poppler) or
  `python3 -c "import pypdf,sys;print('\n'.join(p.extract_text() for p in pypdf.PdfReader(sys.argv[1]).pages))" paper.pdf > paper.txt`
- For figure values, render the page to an image and look at it
  (`pdftoppm -png -r 150 -f N -l N paper.pdf page`).

Search the text (`grep -n`) for sections rather than reading 50 pages into
context at once.

## Output

1. **Citation** (resolved with `scitools paper`) and retraction status.
2. **One-paragraph summary**: question, model, main finding, so-what.
3. **Design**: species/strain, cell types, n per group and what n counts,
   key reagents (antibodies, Cre lines, doses), statistics used.
4. **Figure-by-figure**: claim of each figure, evidence, and whether the
   evidence supports the claim.
5. **Critique**: confounders, missing controls, pseudo-replication,
   overreach (mouse→human, correlation→causation), reproducibility signals
   (data/code availability).
6. **Take-aways** for the reader's own work (methods to borrow, open
   questions it leaves).

Quote at most a short phrase at a time; paraphrase the rest.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
