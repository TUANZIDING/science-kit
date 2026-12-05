#!/usr/bin/env python3
"""pdfx — parse a PDF once, then query it page by page.

    pdfx.py index  paper.pdf [--out paper_pdfx]   # extract every page's text once
    pdfx.py find   paper_pdfx "term" [-C 120]     # pages + snippets (regex, case-insensitive)
    pdfx.py page   paper_pdfx 7                   # one page's text
    pdfx.py render paper.pdf 7 [--scale 2] [--crop x0 y0 x1 y1] --out fig.png
                                                  # crop box in page fractions (0–1)
    pdfx.py scan   paper_pdfx --pattern accession # list every match across all pages
                   (presets: accession, doi, pmid, figure, table, rrid; or any regex)

Backends, first available: pypdfium2 → pypdf → `pdftotext`/`pdftoppm` (poppler).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

PRESETS = {
    "accession": r"\b(GSE\d{3,}|GSM\d{3,}|PRJNA\d+|SRP\d+|SRR\d+|E-[A-Z]{4}-\d+|PXD\d{6}|MTBLS\d+|EGAS\d+|phs\d{6}|[0-9][A-Za-z0-9]{3}(?=\s*\(PDB\))|EMD-\d{4,5})\b",
    "doi": r"\b10\.\d{4,9}/[^\s\"<>;,]+",
    "pmid": r"PMID:?\s*\d{5,9}",
    "figure": r"\b(Fig(?:ure)?\.?\s*S?\d+[A-Za-z]?)",
    "table": r"\b(Table\s*S?\d+)",
    "rrid": r"RRID:\s*[A-Za-z_]+[:_][A-Za-z0-9_-]+",
}


def _pages_text(pdf):
    try:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(pdf)
        return [doc[i].get_textpage().get_text_range() for i in range(len(doc))]
    except ImportError:
        pass
    try:
        from pypdf import PdfReader
        return [p.extract_text() or "" for p in PdfReader(pdf).pages]
    except ImportError:
        pass
    if shutil.which("pdftotext"):
        txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
        return txt.split("\f")
    sys.exit("need pypdfium2, pypdf or poppler's pdftotext (pip install pypdfium2)")


def cmd_index(a):
    out = a.out or os.path.splitext(a.pdf)[0] + "_pdfx"
    os.makedirs(out, exist_ok=True)
    pages = _pages_text(a.pdf)
    meta = []
    for i, t in enumerate(pages, 1):
        with open(os.path.join(out, f"p{i:03d}.txt"), "w", encoding="utf-8") as f:
            f.write(t)
        first = next((l.strip() for l in t.splitlines() if len(l.strip()) > 20), "")
        heads = re.findall(r"^\s*(Abstract|Introduction|Results|Discussion|Methods|Materials and Methods|"
                           r"References|Supplementary|Acknowledg\w+|Figure \d+|Table \d+)\b", t, re.M | re.I)
        meta.append({"page": i, "chars": len(t), "first_line": first[:120], "sections": sorted(set(heads))})
    with open(os.path.join(out, "index.json"), "w") as f:
        json.dump({"pdf": os.path.abspath(a.pdf), "pages": meta}, f, indent=1)
    print(json.dumps({"dir": out, "n_pages": len(pages), "pages": meta}, indent=1)[:6000])


def _load(d):
    files = sorted(x for x in os.listdir(d) if re.fullmatch(r"p\d{3}\.txt", x))
    return [(int(f[1:4]), open(os.path.join(d, f), encoding="utf-8").read()) for f in files]


def cmd_find(a):
    rx = re.compile(a.term, re.I)
    hits = []
    for pno, t in _load(a.dir):
        flat = " ".join(t.split())
        for m in rx.finditer(flat):
            s, e = max(0, m.start() - a.C), min(len(flat), m.end() + a.C)
            hits.append({"page": pno, "snippet": flat[s:e]})
    print(json.dumps({"term": a.term, "n": len(hits), "hits": hits[: a.max]}, indent=1, ensure_ascii=False))


def cmd_page(a):
    for pno, t in _load(a.dir):
        if pno == a.n:
            sys.stdout.write(t)
            return
    sys.exit(f"no page {a.n}")


def cmd_scan(a):
    rx = re.compile(PRESETS.get(a.pattern, a.pattern), re.I)
    found = {}
    for pno, t in _load(a.dir):
        for m in rx.finditer(" ".join(t.split())):
            found.setdefault(m.group(0).rstrip(".)"), []).append(pno)
    print(json.dumps([{"match": k, "pages": sorted(set(v))} for k, v in sorted(found.items())], indent=1))


def cmd_render(a):
    try:
        import pypdfium2 as pdfium
        page = pdfium.PdfDocument(a.pdf)[a.n - 1]
        img = page.render(scale=a.scale).to_pil()
    except ImportError:
        if not shutil.which("pdftoppm"):
            sys.exit("need pypdfium2 (pip install pypdfium2 pillow) or poppler's pdftoppm")
        base = a.out.rsplit(".", 1)[0]
        subprocess.run(["pdftoppm", "-png", "-r", str(int(72 * a.scale)), "-f", str(a.n), "-l", str(a.n),
                        "-singlefile", a.pdf, base], check=True)
        from PIL import Image
        img = Image.open(base + ".png")
    if a.crop:
        w, h = img.size
        x0, y0, x1, y1 = a.crop
        img = img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    img.save(a.out)
    print(json.dumps({"saved": a.out, "size": img.size}))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("index"); x.add_argument("pdf"); x.add_argument("--out"); x.set_defaults(f=cmd_index)
    x = s.add_parser("find"); x.add_argument("dir"); x.add_argument("term")
    x.add_argument("-C", type=int, default=120); x.add_argument("--max", type=int, default=50); x.set_defaults(f=cmd_find)
    x = s.add_parser("page"); x.add_argument("dir"); x.add_argument("n", type=int); x.set_defaults(f=cmd_page)
    x = s.add_parser("scan"); x.add_argument("dir"); x.add_argument("--pattern", default="accession"); x.set_defaults(f=cmd_scan)
    x = s.add_parser("render"); x.add_argument("pdf"); x.add_argument("n", type=int)
    x.add_argument("--scale", type=float, default=2.0); x.add_argument("--crop", type=float, nargs=4)
    x.add_argument("--out", required=True); x.set_defaults(f=cmd_render)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
