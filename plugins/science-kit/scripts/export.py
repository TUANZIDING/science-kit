#!/usr/bin/env python3
"""export — bundle an analysis for a colleague.

    python3 export.py analysis/<name> [--out export/<name>] [--execute]

Creates a self-contained folder with:
  README.md          what, how to rerun, file list with sha256
  notebook.ipynb     the step scripts (00_*.py, 01_*.py …) as notebook cells, in order
  LOG.md             copied from the analysis
  runs.jsonl         scitools provenance log, when the analysis kept one (SCITOOLS_LOG)
  requirements.lock  `pip freeze` of the current environment
  outputs/           copied tables, figures, numbers.json
  scripts/           the original scripts
With --execute and jupyter installed, the notebook is run so it holds outputs.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--out")
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    name = os.path.basename(os.path.normpath(a.src))
    out = a.out or os.path.join("export", name)
    os.makedirs(os.path.join(out, "scripts"), exist_ok=True)

    scripts = sorted(glob.glob(os.path.join(a.src, "[0-9][0-9]_*.py")))
    if not scripts:
        sys.exit("no step scripts (00_*.py, 01_*.py …) found")
    cells = [{"cell_type": "markdown", "metadata": {}, "source": [f"# {name}\n",
              f"Exported {dt.date.today()} by science-kit. Each section is one step script; run top to bottom.\n"]}]
    for s in scripts:
        shutil.copy2(s, os.path.join(out, "scripts"))
        code = open(s, encoding="utf-8").read()
        cells.append({"cell_type": "markdown", "metadata": {}, "source": [f"## {os.path.basename(s)}\n"]})
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                      "source": [f"import os; os.chdir({os.path.abspath(a.src)!r})  # run in the analysis folder\n",
                                 code]})
    nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                      "language": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    nbp = os.path.join(out, "notebook.ipynb")
    json.dump(nb, open(nbp, "w"), indent=1)
    if a.execute and shutil.which("jupyter"):
        subprocess.run(["jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", nbp], check=False)

    if os.path.isdir(os.path.join(a.src, "outputs")):
        shutil.copytree(os.path.join(a.src, "outputs"), os.path.join(out, "outputs"), dirs_exist_ok=True)
    for f in ("LOG.md", "requirements.txt", "runs.jsonl"):
        if os.path.exists(os.path.join(a.src, f)):
            shutil.copy2(os.path.join(a.src, f), out)
    freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
    open(os.path.join(out, "requirements.lock"), "w").write(f"# python {sys.version.split()[0]}\n" + freeze)

    files = sorted(p for p in glob.glob(os.path.join(out, "**", "*"), recursive=True) if os.path.isfile(p))
    lines = [f"# {name}", "", f"Exported {dt.datetime.now():%Y-%m-%d %H:%M}.", "", "## Rerun", "",
             "```bash", "python -m venv .venv && . .venv/bin/activate && pip install -r requirements.lock"]
    lines += [f"python scripts/{os.path.basename(s)}" for s in scripts]
    lines += ["```", "", "Scripts read inputs relative to the original analysis folder; adjust paths if moved.",
              "", "## Files", "", "| file | sha256 (16) |", "|---|---|"]
    lines += [f"| {os.path.relpath(p, out)} | {_sha(p)} |" for p in files]
    open(os.path.join(out, "README.md"), "w").write("\n".join(lines) + "\n")
    print(json.dumps({"exported": out, "scripts": len(scripts), "files": len(files) + 1}))


if __name__ == "__main__":
    main()
