---
name: sci-core-pdf-explore
description: Parse a long PDF (paper, thesis, report, supplement) once and query it page by page — find where a topic is discussed, keep relevant pages' text at hand, crop and look at figures, read values off charts, and list every dataset accession, DOI, RRID, figure or table across all pages. Not for a short PDF that fits in context whole. 长PDF检索、提取数据集编号、看图读数。
---

# Explore a long PDF

```bash
X="python3 <plugin-root>/scripts/pdfx.py"
$X index paper.pdf                       # once: per-page text in paper_pdfx/, index.json with sections
$X find paper_pdfx "TGFBR2|Tgfbr2" -C 150   # which pages, with snippets
$X page paper_pdfx 12                    # read just that page
$X scan paper_pdfx --pattern accession   # GEO/SRA/PRIDE/MetaboLights/EGA/PDB/EMDB IDs; also doi, pmid, figure, table, rrid
$X render paper.pdf 5 --scale 3 --crop 0.05 0.1 0.95 0.55 --out fig2a.png   # then look at the image
```

## Rules

- Work from `index.json` + `find` to choose pages; read only those pages
  into context. For "list every X" questions use `scan` over all pages
  (appendices and supplements included), never a skim.
- Values read off a chart are estimates: say so, give the axis scale and
  the uncertainty from pixel resolution; prefer numbers in text/tables.
- Scanned PDFs have no text layer: render pages and read them visually, or
  OCR with `ocrmypdf` if installed.
- Cite page numbers for every extracted fact.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
