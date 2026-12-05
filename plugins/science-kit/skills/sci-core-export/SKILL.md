---
name: sci-core-export
description: Export an analysis for a colleague as a self-contained folder — README with rerun steps and file hashes, a notebook built from the step scripts, the log, a locked package list and the outputs. Use when asked to share, hand over, archive or package an analysis, or "give me a notebook". 导出分析、打包给合作者、生成 notebook。
---

# Export an analysis

```bash
python3 <plugin-root>/scripts/export.py analysis/<name> --out export/<name> [--execute]
```

- Expects the layout from `sci-core-analysis` (numbered step scripts
  `00_*.py`, `01_*.py`…, `outputs/`, `LOG.md`).
- `--execute` runs the notebook with Jupyter so it contains outputs (needs
  `jupyter`); do this when the recipient wants to read results inline.
- Then open `export/<name>/README.md`, add two or three sentences on what the
  analysis answers and any data they must obtain separately (raw data under
  access control is referenced by accession, not copied).
- Check the bundle does not contain secrets, patient identifiers, or files
  over the size the person can send; zip it (`zip -r <name>.zip export/<name>`)
  and give the person the path.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
