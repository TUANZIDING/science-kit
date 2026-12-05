---
name: sci-core-doctor
description: Check whether science-kit can run here and what it lacks — Python version, analysis/plotting/PDF packages, command-line tools, and live reachability of all 45+ databases. Use on first install, when a lookup or import fails, or when the person asks "is everything set up?". 环境自检、数据库连通性检查。
---

# Doctor

```bash
python3 <plugin-root>/scripts/scitools.py doctor            # everything
python3 <plugin-root>/scripts/scitools.py doctor --only chemistry   # one group or one source
```

Groups: `literature`, `gene/protein`, `pathways`, `datasets`, `expression`,
`human genetics`, `cancer`, `regulation`, `structure`, `chemistry`, `drugs`,
`clinical`, `funding`.

## Reporting

Give the person three things: what works, what is missing, and the exact fix.

- **Missing Python package** — name it and the install command, but install
  only with the person's agreement and into their project environment
  (`pip install statsmodels`), never system-wide without asking.
- **Missing CLI tool** — `pandoc` (report export), `poppler-utils`
  (`pdftotext`/`pdftoppm`, for `pdfx.py`), `git`.
- **Unreachable database** — usually a proxy, firewall or offline machine,
  not a broken command. Name the host and the HTTP status; do not try to
  route around a block. A `403 ... blocked` from a corporate proxy is for
  the person's IT, not something to work around.
- Each check reports its latency; a source that is slow but `ok` is fine.

A failing source only rules out the skills that need it — say which ones
still work, and carry on with those.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
