#!/usr/bin/env python3
"""guidelinecheck - check a manuscript against a reporting guideline, item by item.

    python3 guidelinecheck.py list
    python3 guidelinecheck.py prepare <guideline> <manuscript> [--stage D|E] [--out worksheet.json]
    python3 guidelinecheck.py verify  <worksheet.json> <manuscript> [--md report.md]

Guidelines shipped: consort-2025, strobe-2007, tripod-ai-2024, prisma-2020,
readus-pv-2024 (assets/guidelines/).
Manuscripts: .md, .txt, .docx (read with the standard library), .pdf (needs pdftotext).

prepare  writes a worksheet: every checklist item with up to three candidate
         passages (line number + sentence) found by keyword, and empty fields
         for the agent to fill: status, quote, location, fix.
verify   refuses a worksheet unless every item has a valid status and every
         "reported" or "partial" item quotes text that really is in the
         manuscript (whitespace and case folded). Prints the summary and,
         with --md, writes the table to hand to the authors.
Keyword hits are only leads. Whether an item is reported is decided by
reading, never by the keyword score. Exit code 0 only when the worksheet is valid.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
GDIR = os.path.join(os.path.dirname(HERE), "assets", "guidelines")
STATUSES = ("reported", "partial", "missing", "not_applicable")
__version__ = "0.6.0"


def _guidelines():
    out = {}
    for f in sorted(os.listdir(GDIR)):
        if f.endswith(".json"):
            with open(os.path.join(GDIR, f), encoding="utf-8") as fh:
                g = json.load(fh)
            out[g["id"]] = g
    return out


def _load_guideline(name):
    gs = _guidelines()
    key = name.lower().replace("+", "-").replace("_", "-")
    if key in gs:
        return gs[key]
    hits = [g for k, g in gs.items() if k.startswith(key)]
    if len(hits) == 1:
        return hits[0]
    sys.exit(f"unknown guideline {name!r}; available: {', '.join(gs)}")


def read_manuscript(path):
    """Return the manuscript as a list of text lines."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
        paras = re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)
        lines = []
        for p in paras:
            p = re.sub(r"<w:tab/>", "\t", p)
            p = re.sub(r"<w:br/>", "\n", p)
            t = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, re.S))
            for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"), ("&amp;", "&")):
                t = t.replace(a, b)
            lines.extend(t.split("\n"))
        return lines
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            sys.exit("reading PDF needs pdftotext (poppler); or convert the manuscript to .docx/.md")
        txt = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
        return txt.splitlines()
    with open(path, encoding="utf-8", errors="replace") as f:
        return html.unescape(f.read()).splitlines()


def _norm(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")
    s = re.sub(r"-\s*\n\s*", "", s)               # hyphenation across lines
    return re.sub(r"\s+", " ", s).strip().lower()


def _sentences(lines):
    """(line_no, sentence) for every sentence, line numbers 1-based."""
    out = []
    for i, line in enumerate(lines, 1):
        for s in re.split(r"(?<=[.!?;])\s+(?=[A-Z0-9(\[])", line.strip()):
            if len(s) > 15:
                out.append((i, s))
    return out


def _candidates(item, sents, k=3):
    kws = [w.lower() for w in item.get("keywords", [])]
    scored = []
    for ln, s in sents:
        low = s.lower()
        hit = sum(1 for w in kws if w and w in low)
        if hit:
            scored.append((hit, -ln, ln, s))
    scored.sort(reverse=True)
    return [{"line": ln, "text": s[:400]} for _, _, ln, s in scored[:k]]


def cmd_list(a):
    for g in _guidelines().values():
        print(f"{g['id']:16s} {len(g['items']):3d} items  {g['for']}")


def cmd_prepare(a):
    g = _load_guideline(a.guideline)
    lines = read_manuscript(a.manuscript)
    sents = _sentences(lines)
    items = []
    for it in g["items"]:
        applies = it.get("applies")
        if a.stage and applies and a.stage not in applies.split(";"):
            continue
        items.append({"id": it["id"], "section": it["section"], "topic": it["topic"],
                      "item": it["text"], "applies": applies,
                      "candidates": _candidates(it, sents),
                      "status": "", "quote": "", "location": "", "fix": ""})
    ws = {"guideline": g["id"], "guideline_name": g["name"], "citation": g["citation"],
          "official_checklist": g["official_checklist"], "manuscript": os.path.abspath(a.manuscript),
          "stage": a.stage, "lines": len(lines),
          "instructions": "For each item set status to one of " + ", ".join(STATUSES) +
                          ". For reported/partial, copy an exact sentence from the manuscript into quote"
                          " and give location (section or line). For partial/missing, say in fix what to add."
                          " not_applicable needs a reason in fix. Candidates are keyword leads, not evidence.",
          "items": items}
    text = json.dumps(ws, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(json.dumps({"worksheet": a.out, "guideline": g["id"], "items": len(items),
                          "manuscript_lines": len(lines)}))
    else:
        print(text)


def cmd_verify(a):
    with open(a.worksheet, encoding="utf-8") as f:
        ws = json.load(f)
    g = _load_guideline(ws["guideline"])
    body = _norm("\n".join(read_manuscript(a.manuscript)))
    expected = {it["id"] for it in g["items"]
                if not (ws.get("stage") and it.get("applies")
                        and ws["stage"] not in it["applies"].split(";"))}
    seen, problems, counts = set(), [], {s: 0 for s in STATUSES}
    for it in ws.get("items", []):
        iid, st = it.get("id"), (it.get("status") or "").strip().lower()
        seen.add(iid)
        if st not in STATUSES:
            problems.append(f"item {iid}: status {st!r} is not one of {', '.join(STATUSES)}")
            continue
        counts[st] += 1
        if st in ("reported", "partial"):
            q = _norm(it.get("quote") or "")
            q = q.strip(" .\"'")
            if len(q) < 12:
                problems.append(f"item {iid}: {st} needs a quote of at least a few words from the manuscript")
            elif q not in body:
                problems.append(f"item {iid}: quote not found in the manuscript: {it.get('quote')[:80]!r}")
        if st in ("partial", "missing") and not (it.get("fix") or "").strip():
            problems.append(f"item {iid}: {st} needs a fix (what to add, and where)")
        if st == "not_applicable" and not (it.get("fix") or "").strip():
            problems.append(f"item {iid}: not_applicable needs a reason in fix")
    for iid in sorted(expected - seen, key=_itemkey):
        problems.append(f"item {iid}: missing from the worksheet")
    total = sum(counts.values())
    applicable = total - counts["not_applicable"]
    res = {"guideline": g["name"], "valid": not problems, "items": total, "counts": counts,
           "completeness": (f"{counts['reported']}/{applicable} fully reported"
                            if applicable else None),
           "problems": problems}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if a.md and not problems:
        _write_md(a.md, ws, g, counts, applicable)
    sys.exit(0 if not problems else 1)


def _itemkey(iid):
    m = re.match(r"(\d+)([a-z]*)", iid or "")
    return (int(m.group(1)), m.group(2)) if m else (999, iid)


def _cell(s):
    return (s or "").replace("|", "/").replace("\n", " ").strip()


def _write_md(path, ws, g, counts, applicable):
    mark = {"reported": "Yes", "partial": "Partly", "missing": "No", "not_applicable": "N/A"}
    out = [f"# {g['name']} checklist", "",
           f"Manuscript: `{os.path.basename(ws['manuscript'])}`. "
           f"Fully reported {counts['reported']} of {applicable} applicable items; "
           f"partly {counts['partial']}; missing {counts['missing']}.", "",
           "| Item | Topic | Reported | Where | Evidence / what to add |", "|---|---|---|---|---|"]
    for it in sorted(ws["items"], key=lambda x: _itemkey(x["id"])):
        st = it["status"].lower()
        ev = f"\"{_cell(it.get('quote'))}\"" if st in ("reported", "partial") else ""
        if it.get("fix"):
            ev = (ev + " — " if ev else "") + _cell(it["fix"])
        out.append(f"| {it['id']} | {_cell(it['topic'])} | {mark[st]} | {_cell(it.get('location'))} | {ev} |")
    gaps = [it for it in ws["items"] if it["status"].lower() in ("missing", "partial")]
    if gaps:
        out += ["", "## To fix before submission", ""]
        out += [f"- **{it['id']} {it['topic']}**: {it['fix']}" for it in sorted(gaps, key=lambda x: _itemkey(x["id"]))]
    out += ["", f"Checklist: {g['citation']} ({g['license']}). Official version: {g['official_checklist']}"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def main(argv=None):
    p = argparse.ArgumentParser(prog="guidelinecheck", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"guidelinecheck {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list", help="guidelines available"); s.set_defaults(f=cmd_list)
    s = sub.add_parser("prepare", help="build a worksheet with candidate passages")
    s.add_argument("guideline"); s.add_argument("manuscript")
    s.add_argument("--stage", choices=["D", "E"], help="TRIPOD+AI: D development, E evaluation; omit for both")
    s.add_argument("--out"); s.set_defaults(f=cmd_prepare)
    s = sub.add_parser("verify", help="validate a filled worksheet and write the table")
    s.add_argument("worksheet"); s.add_argument("manuscript"); s.add_argument("--md")
    s.set_defaults(f=cmd_verify)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
