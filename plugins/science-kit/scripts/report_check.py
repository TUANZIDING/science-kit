#!/usr/bin/env python3
"""report_check — what stands between a report draft and "final".

    python3 report_check.py reports/<name>.md [--root .] [--citations]

Checks, and lists every problem with its line number:
  1. footnotes of the form  [^id]: path/to/numbers.json:"key"  (or path.csv / path.png)
     → the file exists and, for JSON keys, the value matches the number in the text
  2. numbers in Results/Summary sentences that carry no footnote
  3. image links ![..](path) that do not exist
  4. footnotes referenced but not defined, or defined but unused
  5. with --citations: every DOI / PMID resolves (via scitools paper) and is not retracted
Exit code 0 only when nothing blocks.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

def _find_dois(text):
    """Extract DOIs, keeping balanced parentheses (10.1016/S0140-6736(97)11096-0)."""
    out = []
    for m in re.finditer(r"10\.\d{4,9}/[^\s\"<>]+", text):
        d = m.group(0)
        while d:
            if d[-1] in ".,;:" or (d[-1] in ")]" and d.count(d[-1]) > d.count("([".__getitem__(")]".index(d[-1])))):
                d = d[:-1]
                continue
            break
        if d:
            out.append(d)
    return out


NUM = re.compile(r"(?<![\w.^])[-−]?\d+(?:\.\d+)?(?:e[-+]?\d+)?%?")


def _nums(s):
    return [float(x.replace("−", "-").rstrip("%")) for x in NUM.findall(s)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report")
    ap.add_argument("--root", default=".")
    ap.add_argument("--citations", action="store_true")
    a = ap.parse_args()
    lines = open(a.report, encoding="utf-8").read().splitlines()
    defs, problems = {}, []
    for i, l in enumerate(lines, 1):
        m = re.match(r"\[\^([^\]]+)\]:\s*(.+)", l)
        if m:
            defs[m[1]] = (i, m[2].strip())
    used = {}
    section = ""
    for i, l in enumerate(lines, 1):
        if l.startswith("#"):
            section = l.lower()
        if re.match(r"\[\^[^\]]+\]:", l) or l.startswith("```"):
            continue
        for ref in re.findall(r"\[\^([^\]]+)\]", l):
            used.setdefault(ref, []).append(i)
        for img in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", l):
            if not img.startswith("http") and not os.path.exists(os.path.join(a.root, img)):
                problems.append((i, f"image not found: {img}"))
        if any(k in section for k in ("result", "summary", "abstract")):
            for sent in re.split(r"(?<=[.;])\s+", l):
                plain = re.sub(r"\[\^[^\]]+\]|\(\d{4}\)|Fig(ure)?\.?\s*\d+\w?|n\s*=\s*\d+", "", sent)
                if _nums(plain) and "[^" not in sent and not re.search(r"(doi|pmid|10\.\d{4})", sent, re.I):
                    problems.append((i, f"number(s) without a source footnote: {sent.strip()[:90]}"))
    for ref, where in used.items():
        if ref not in defs:
            problems.append((where[0], f"footnote [^{ref}] used but not defined"))
    for ref, (i, target) in defs.items():
        if ref not in used:
            problems.append((i, f"footnote [^{ref}] defined but never used"))
        m = re.search(r"([\w./-]+\.(json|csv|tsv|png|pdf|svg|py|txt|xlsx))(?::\"([^\"]+)\")?", target)
        if not m:
            if not re.search(r"(doi|pmid|10\.\d{4}|http)", target, re.I):
                problems.append((i, f"footnote [^{ref}] does not name a file or citation: {target[:80]}"))
            continue
        path = os.path.join(a.root, m[1])
        if not os.path.exists(path):
            problems.append((i, f"footnote [^{ref}] source missing: {m[1]}"))
            continue
        if m[2] == "json" and m[3]:
            try:
                val = json.load(open(path))
                for k in m[3].split("."):
                    val = val[int(k)] if isinstance(val, list) else val[k]
            except Exception:  # noqa: BLE001
                problems.append((i, f"footnote [^{ref}] key not in {m[1]}: {m[3]}"))
                continue
            vals = val if isinstance(val, list) else [val]
            text_nums = [n for ln in used.get(ref, []) for n in _nums(re.sub(r"\[\^[^\]]+\]", "", lines[ln - 1]))]
            for v in vals:
                if isinstance(v, (int, float)) and text_nums and not any(
                        abs(v - t) <= max(abs(v) * 0.005, 0.5 * 10 ** -max(0, _dec(t))) for t in text_nums):
                    problems.append((used[ref][0], f"value {v} from {m[1]}:{m[3]} not found in the sentence"))
    if a.citations:
        sci = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scitools.py")
        ids = set()
        for l in lines:
            ids.update(_find_dois(l))
            ids.update(re.findall(r"PMID:?\s*(\d{5,9})", l))
        for ident in sorted(ids):
            r = subprocess.run([sys.executable, sci, "paper", ident], capture_output=True, text=True)
            if r.returncode == 2:
                problems.append((0, f"citation not found: {ident}"))
            elif r.returncode == 0 and json.loads(r.stdout).get("retracted"):
                problems.append((0, f"citation RETRACTED: {ident}"))
            elif r.returncode:
                problems.append((0, f"citation lookup failed (retry): {ident}"))
    problems.sort()
    print(json.dumps({"report": a.report, "blocking": len(problems),
                      "problems": [{"line": i, "issue": p} for i, p in problems]}, indent=1, ensure_ascii=False))
    sys.exit(1 if problems else 0)


def _dec(x):
    s = repr(x)
    return len(s.split(".")[1]) if "." in s else 0


if __name__ == "__main__":
    main()
