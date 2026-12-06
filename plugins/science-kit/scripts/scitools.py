#!/usr/bin/env python3
"""scitools - one stdlib-only CLI for public science databases.

Backs the science-kit skills in Claude Code, Codex and any other agent.
No third-party packages: Python 3.8+ and network access are enough.

    python3 scitools.py <command> [args]    # -h on any command for options
    python3 scitools.py doctor              # what works on this machine

Every command prints JSON to stdout. Errors go to stderr with a non-zero
exit code, so "no hits" is distinguishable from "the lookup failed".
"""
from __future__ import annotations

import hashlib
import html
import unicodedata

import argparse
import csv
import io
import ssl
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

__version__ = "0.6.0"
UA = f"science-kit/{__version__} (+https://github.com/TUANZIDING/science-kit)"
# This macOS Python installation has an older default root store.
_TLS_CONTEXT = ssl.create_default_context()
_mac_ca = "/opt/homebrew/etc/ca-certificates/cert.pem"
if sys.platform == "darwin" and not os.environ.get("SSL_CERT_FILE") and os.path.isfile(_mac_ca):
    _TLS_CONTEXT.load_verify_locations(cafile=_mac_ca)

TIMEOUT = int(os.environ.get("SCITOOLS_TIMEOUT", "40"))
EMAIL = os.environ.get("SCITOOLS_EMAIL", "")  # polite pool for Crossref/OpenAlex; also NCBI contact
NCBI_KEY = os.environ.get("SCITOOLS_NCBI_API_KEY", "")
TOOL = "science-kit"

# NCBI asks for <=3 requests/second without an API key, 10 with one, and for
# every request to carry tool= and email=. _ncbi() below enforces both.
_NCBI_MIN_INTERVAL = 0.11 if NCBI_KEY else 0.35
_ncbi_last = [0.0]


# ============================================================ http plumbing
def _req(url, params=None, *, accept="application/json", data=None, ctype=None,
         raw=False, retries=3, method=None, headers=None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(
            {k: v for k, v in params.items() if v is not None}, doseq=True)
    h = {"User-Agent": UA, "Accept": accept}
    if ctype:
        h["Content-Type"] = ctype
    if headers:
        h.update(headers)
    last = None
    for attempt in range(retries):
        try:
            rq = urllib.request.Request(url, data=data, headers=h, method=method)
            with urllib.request.urlopen(rq, timeout=TIMEOUT, context=_TLS_CONTEXT) as r:
                body = r.read().decode("utf-8", "replace")
            return body if raw else (json.loads(body) if body.strip() else None)
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (attempt + 1))
                continue
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                pass
            raise RuntimeError(f"HTTP {e.code} from {url.split('?')[0]} {detail}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"request failed: {url.split('?')[0]} ({last})")


_get = _req


def _post_json(url, payload, **kw):
    return _req(url, data=json.dumps(payload).encode(), ctype="application/json", **kw)


def _gql(url, query, variables=None, **kw):
    res = _post_json(url, {"query": query, "variables": variables or {}}, **kw)
    if res and res.get("errors"):
        raise RuntimeError("GraphQL error: " + json.dumps(res["errors"])[:400])
    return (res or {}).get("data")


def _find_dois(text):
    """Extract DOIs, keeping balanced parentheses (10.1016/S0140-6736(97)11096-0)."""
    out = []
    for m in re.finditer(r"10\.\d{4,9}/[^\s\"<>]+", text):
        d = m.group(0)
        while d:
            # drop trailing punctuation, and a ')' only if it is unbalanced
            if d[-1] in ".,;:" or (d[-1] in ")]" and d.count(d[-1]) > d.count("([".__getitem__(")]".index(d[-1])))):
                d = d[:-1]
                continue
            break
        if d:
            out.append(d)
    return out


_RUN = {"sha256": None, "bytes": 0}


def _out(obj):
    text = json.dumps(obj, ensure_ascii=False, indent=2, default=str) + "\n"
    h = hashlib.sha256(text.encode("utf-8"))
    _RUN["sha256"] = h.hexdigest()
    _RUN["bytes"] += len(text.encode("utf-8"))
    sys.stdout.write(text)


def _ids(s):
    """Split a comma/space separated list."""
    return [x for x in re.split(r"[,\s]+", s or "") if x]


# ============================================================== literature
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"


def _epmc_row(r):
    pts = (r.get("pubTypeList") or {}).get("pubType") or []
    if isinstance(pts, str):
        pts = [pts]
    return {
        "title": r.get("title"),
        "authors": r.get("authorString"),
        "journal": (r.get("journalTitle")
                    or ((r.get("journalInfo") or {}).get("journal") or {}).get("title")
                    or (r.get("bookOrReportDetails") or {}).get("publisher")),
        "year": r.get("pubYear"),
        "pmid": r.get("pmid"),
        "pmcid": r.get("pmcid"),
        "doi": r.get("doi"),
        "source": r.get("source"),
        "is_preprint": r.get("source") == "PPR",
        "cited_by": r.get("citedByCount"),
        "open_access": r.get("isOpenAccess") == "Y",
        "has_full_text": r.get("hasTextMinedTerms") == "Y" or r.get("inEPMC") == "Y",
        "pub_types": pts,
        "retracted": any(p.strip().lower() == "retracted publication" for p in pts),
        "journal_abbrev": (((r.get("journalInfo") or {}).get("journal") or {}).get("isoabbreviation")
                           or ((r.get("journalInfo") or {}).get("journal") or {}).get("medlineAbbreviation")),
        "abstract": r.get("abstractText"),
    }


def cmd_search(a):
    """Search the literature (Europe PMC: PubMed + PMC + preprints + agricola)."""
    q = a.query
    if a.since:
        q += f" AND FIRST_PDATE:[{a.since}-01-01 TO {a.until or 3000}-12-31]"
    elif a.until:
        q += f" AND FIRST_PDATE:[1800-01-01 TO {a.until}-12-31]"
    if a.no_preprints:
        q += " NOT SRC:PPR"
    if a.open_access:
        q += " AND OPEN_ACCESS:Y"
    if a.reviews:
        q += " AND PUB_TYPE:\"Review\""
    rows, cursor, seen = [], "*", 0
    while len(rows) < a.n:
        page = min(100, a.n - len(rows))
        res = _get(f"{EPMC}/search", {"query": q, "format": "json", "resultType": "core",
                                      "pageSize": page, "cursorMark": cursor, "sort": a.sort})
        res = res or {}
        batch = res.get("resultList", {}).get("result", [])
        rows += [_epmc_row(r) for r in batch]
        seen = res.get("hitCount")
        nxt = res.get("nextCursorMark")
        if not batch or not nxt or nxt == cursor:
            break
        cursor = nxt
    if not a.abstracts:
        for r in rows:
            r.pop("abstract", None)
    _out({"query": q, "hit_count": seen, "returned": len(rows), "results": rows})


def _resolve_id(ident):
    s = (ident or "").strip()
    s = re.sub(r"^https?://(dx\.)?doi\.org/", "", s, flags=re.I)
    s = re.sub(r"^(doi|pmid|pmcid)\s*[:=]\s*", "", s, flags=re.I)
    if s.startswith("10."):
        found = _find_dois(s)
        if found:
            return "doi", found[0]
    if re.fullmatch(r"\d{1,9}", s):
        return "pmid", s
    if re.fullmatch(r"PMC\d+", s, re.I):
        return "pmcid", s.upper()
    if s.startswith("10."):
        return "doi", s
    return "title", s


def _epmc_lookup(kind, val):
    q = {"pmid": f"EXT_ID:{val} AND SRC:MED", "pmcid": f"PMCID:{val}",
         "doi": f'DOI:"{val}"', "title": f'TITLE:"{val}"'}[kind]
    res = _get(f"{EPMC}/search", {"query": q, "format": "json", "resultType": "core", "pageSize": 3})
    hits = (res or {}).get("resultList", {}).get("result", [])
    return _epmc_row(hits[0]) if hits else None


def _crossref(doi):
    if not doi:
        return None
    res = _get(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}",
               {"mailto": EMAIL or None})
    if not res:
        return None
    m = res["message"]
    updates = []
    for u in m.get("updated-by", []) or []:
        updates.append({"type": u.get("type"), "doi": u.get("DOI"),
                        "date": (u.get("updated") or {}).get("date-time")})
    for rel_type, rels in (m.get("relation") or {}).items():
        if any(k in rel_type for k in ("retract", "correct", "concern")):
            for r in rels:
                updates.append({"type": rel_type, "doi": r.get("id")})
    title = (m.get("title") or [""])[0]
    return {
        "doi": m.get("DOI"), "title": title or None,
        "journal": (m.get("container-title") or [None])[0],
        "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
        "authors": "; ".join(f"{x.get('family','')} {x.get('given','')}".strip()
                             for x in (m.get("author") or [])[:10]),
        "type": m.get("type"), "publisher": m.get("publisher"),
        "cited_by": m.get("is-referenced-by-count"),
        "updates": updates,
        "retracted": any(_update_level(u.get("type")) == "retraction" for u in updates),
        "update_level": _worst_update(updates),
    }


# Severity of a post-publication update, worst first.
_UPDATE_ORDER = ["retraction", "expression_of_concern", "correction", "minor"]


def _update_level(utype):
    t = (utype or "").lower().replace("-", "_").replace(" ", "_")
    if "retract" in t or "withdraw" in t or "removal" in t:
        return "retraction"
    if "concern" in t:
        return "expression_of_concern"
    if any(k in t for k in ("correct", "errat", "corrigend")):
        return "correction"
    return "minor"   # addendum, new_version, clarification, ...


def _worst_update(updates):
    levels = {_update_level(u.get("type")) for u in updates or []}
    for lv in _UPDATE_ORDER:
        if lv in levels:
            return lv
    return None


def cmd_paper(a):
    """Resolve one paper by DOI / PMID / PMCID / exact title, with retraction check."""
    kind, val = _resolve_id(a.id)
    rec = _epmc_lookup(kind, val)
    doi = val if kind == "doi" else (rec or {}).get("doi")
    cr = _crossref(doi)
    if not rec and not cr:
        print(f"not found: {a.id}", file=sys.stderr)
        sys.exit(2)
    _out({"input": a.id, "europepmc": rec, "crossref": cr,
          "retracted": bool((rec or {}).get("retracted") or (cr or {}).get("retracted")),
          "updates": (cr or {}).get("updates")})


def cmd_fulltext(a):
    """Open-access full text (Europe PMC JATS -> plain text)."""
    kind, val = _resolve_id(a.id)
    if kind != "pmcid":
        rec = _epmc_lookup(kind, val)
        if not rec or not rec.get("pmcid"):
            print("no open-access PMC full text for this record", file=sys.stderr)
            sys.exit(2)
        val = rec["pmcid"]
    xml = _get(f"{EPMC}/{val}/fullTextXML", accept="application/xml", raw=True)
    if not xml:
        print("full text not available", file=sys.stderr)
        sys.exit(2)
    title = re.search(r"<article-title>(.*?)</article-title>", xml, re.S)
    abstract = re.search(r"<abstract[^>]*>(.*?)</abstract>", xml, re.S)
    body = re.search(r"<body>(.*)</body>", xml, re.S)
    doc = ("# " + (title.group(1) if title else val) + "\n\n"
           + (abstract.group(1) if abstract else "") + "\n"
           + (body.group(1) if body else xml))
    doc = re.sub(r"</(title|sec-title)>", "\n", doc)
    doc = re.sub(r"<(title|sec-title)>", "\n\n## ", doc)
    doc = re.sub(r"</p>", "\n", doc)
    doc = re.sub(r"<[^>]+>", "", doc)
    doc = html.unescape(doc)
    doc = re.sub(r"\n{3,}", "\n\n", doc)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(doc)
        _out({"pmcid": val, "saved": a.out, "chars": len(doc)})
    else:
        sys.stdout.write(doc[: a.max_chars])


def cmd_citations(a):
    """Papers that cite this one (Europe PMC)."""
    kind, val = _resolve_id(a.id)
    if kind != "pmid":
        rec = _epmc_lookup(kind, val)
        val = (rec or {}).get("pmid")
        if not val:
            print("need a record with a PMID", file=sys.stderr)
            sys.exit(2)
    _out(_get(f"{EPMC}/MED/{val}/citations", {"format": "json", "pageSize": a.n}))


def cmd_references(a):
    """The reference list of a paper (Europe PMC)."""
    kind, val = _resolve_id(a.id)
    src = "MED"
    if kind != "pmid":
        rec = _epmc_lookup(kind, val)
        val = (rec or {}).get("pmid") or (rec or {}).get("pmcid")
        src = "MED" if (rec or {}).get("pmid") else "PMC"
        if not val:
            print("could not resolve to a Europe PMC record", file=sys.stderr)
            sys.exit(2)
    _out(_get(f"{EPMC}/{src}/{val}/references", {"format": "json", "pageSize": a.n}))


_STOP = set("""a an and the of in on for with to from by at as or is are was were be
into via its their using use among between after before during under over vs versus""".split())


def _fold(t):
    t = unicodedata.normalize("NFKD", t or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def _words(t):
    return [w for w in re.findall(r"[a-z0-9]+", _fold(t)) if len(w) > 2 and w not in _STOP]


def _claimed(line):
    """What a free-text reference line claims: first-author surname and year."""
    body = re.sub(r"(doi:?\s*|https?://\S+|10\.\d{4,9}/\S+|PMID:?\s*\d+|PMCID:?\s*PMC\d+)", " ",
                  line, flags=re.I)
    body = re.sub(r"^\s*(\[\d+\]|\d+[.)])\s*", "", body)        # "[12]" / "12." numbering
    years = [int(y) for y in re.findall(r"(?<!\d)(1[89]\d\d|20\d\d)(?!\d)", body)]
    m = re.match(r"\s*([A-Z\u00C0-\u024F][A-Za-z\u00C0-\u024F'\-]+(?:\s+(?:van|von|de|der|da|di|le|la)\s+[A-Z][A-Za-z'\-]+)?)"
                 r"(?=\s*,?\s+[A-Z]{1,3}\b|\s*,\s*[A-Z]\.|\s+et\s+al|\s*,)", body)
    surname = m.group(1) if m else None
    return {"surname": surname, "year": years[0] if years else None, "text": body}


def _first_author(authors):
    first = re.split(r"[;,]", authors or "")[0].strip()
    return first.split()[0] if first else ""


def _compare(claim, rec):
    """Return (hard problems, soft warnings) between a claimed reference and a resolved record."""
    hard, soft = [], []
    if claim["surname"] and rec.get("authors"):
        want = _fold(claim["surname"]).replace(" ", "")
        fa = _fold(_first_author(rec["authors"])).replace(" ", "")
        all_auth = _fold(rec["authors"]).replace(" ", "")
        if want and fa and want != fa and not fa.startswith(want) and not want.startswith(fa):
            where = "listed as a co-author" if want in all_auth else "not among the authors"
            hard.append(f"first author: cited {claim['surname']}, record has {_first_author(rec['authors'])} ({where})")
    try:
        ry = int(str(rec.get("year"))[:4]) if rec.get("year") else None
    except ValueError:
        ry = None
    if claim["year"] and ry and abs(claim["year"] - ry) > 1:    # +/-1 for epub vs print year
        hard.append(f"year: cited {claim['year']}, record has {ry}")
    title_w = set(_words(rec.get("title")))
    line_w = set(_words(claim["text"]))
    if title_w and len(line_w) >= 8:
        overlap = len(title_w & line_w) / len(title_w)
        if overlap < 0.3:
            soft.append(f"title: little overlap with the record's title ({overlap:.0%}); check the DOI points to the paper you mean")
    return hard, soft


def _fuzzy_match(line):
    """Free-text citation -> (kind, value, method) via NCBI citation matcher, then Crossref."""
    try:
        res = _ncbi("https://pubmed.ncbi.nlm.nih.gov/api/citmatch/",
                    {"method": "heuristic", "raw-text": line})
        uids = (((res or {}).get("result") or {}).get("uids")) or []
        if uids and uids[0].get("pubmed"):
            return "pmid", uids[0]["pubmed"], "pubmed-citmatch"
    except Exception:
        pass
    res = _get("https://api.crossref.org/works",
               {"query.bibliographic": line, "rows": 1, "mailto": EMAIL or None})
    items = ((res or {}).get("message") or {}).get("items") or []
    if items and (items[0].get("score") or 0) >= 60:
        return "doi", items[0]["DOI"], "crossref-bibliographic"
    return None, None, None


def _check_one(line):
    dois = _find_dois(line)
    pmid_m = re.search(r"PMID:?\s*(\d{5,9})", line, re.I)
    pmc_m = re.search(r"PMC\d+", line)
    method = "identifier"
    if dois:
        kind, val = "doi", dois[0]
    elif pmid_m:
        kind, val = "pmid", pmid_m.group(1)
    elif pmc_m:
        kind, val = "pmcid", pmc_m.group(0)
    else:
        kind, val, method = _fuzzy_match(line)
    rec = _epmc_lookup(kind, val) if kind else None
    doi = val if kind == "doi" else (rec or {}).get("doi")
    cr = _crossref(doi)
    best = rec or cr
    row = {"input": line, "matched_by": method if best else None}
    if not best:
        row.update(status="NOT_FOUND", issues=["no record found by identifier or citation matching"])
        return row
    merged = dict(cr or {}); merged.update({k: v for k, v in (rec or {}).items() if v})
    claim = _claimed(line)
    hard, soft = _compare(claim, merged)
    updates = (cr or {}).get("updates") or []
    level = _worst_update(updates)
    if (rec or {}).get("retracted"):
        level = "retraction"
    issues = list(hard)
    if level == "retraction":
        status = "RETRACTED"
    elif level == "expression_of_concern":
        status = "EXPRESSION_OF_CONCERN"
    elif hard:
        status = "MISMATCH"
    elif level == "correction":
        status = "HAS_UPDATES"
    else:
        status = "OK"
    if level and level != "minor":
        issues.append(f"post-publication update: {level}")
    if method != "identifier":
        soft.append(f"no DOI/PMID in the line; matched by {method}, confirm it is the intended paper")
    row.update(status=status, issues=issues, warnings=soft,
               claimed={"first_author": claim["surname"], "year": claim["year"]},
               resolved_title=merged.get("title"), year=merged.get("year"),
               journal=merged.get("journal"), authors=merged.get("authors"),
               doi=(cr or rec or {}).get("doi"), pmid=(rec or {}).get("pmid"),
               is_preprint=(rec or {}).get("is_preprint"),
               update_level=level, updates=updates)
    return row


def cmd_citecheck(a):
    """Verify a reference list: one reference per line of a text file."""
    with open(a.file, encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]
    rows = []
    for line in lines:
        try:
            rows.append(_check_one(line))
        except Exception as e:
            rows.append({"input": line, "status": "ERROR", "detail": str(e)[:200]})
        time.sleep(0.15)
    summary = {}
    for r in rows:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    _out({"summary": summary, "references": rows,
          "note": "MISMATCH compares first author and year (+/-1) with the resolved record. "
                  "Whether a paper supports the sentence citing it still needs reading (UNSUPPORTED)."})
    if a.strict and any(r["status"] != "OK" for r in rows):
        sys.exit(3)


def cmd_crossref(a):
    """Crossref works search across every field (titles, authors, journals, years)."""
    flt = []
    if a.since:
        flt.append(f"from-pub-date:{a.since}")
    if a.until:
        flt.append(f"until-pub-date:{a.until}")
    if a.type:
        flt.append(f"type:{a.type}")
    res = _get("https://api.crossref.org/works",
               {"query.bibliographic": a.query, "query.author": a.author,
                "query.container-title": a.journal, "filter": ",".join(flt) or None,
                "rows": min(a.n, 100), "mailto": EMAIL or None,
                "select": "DOI,title,author,container-title,issued,type,is-referenced-by-count,update-to"})
    msg = (res or {}).get("message") or {}
    out = []
    for m in msg.get("items") or []:
        out.append({"doi": m.get("DOI"), "title": (m.get("title") or [None])[0],
                    "authors": "; ".join(f"{x.get('family', '')} {x.get('given', '')}".strip()
                                         for x in (m.get("author") or [])[:6]),
                    "journal": (m.get("container-title") or [None])[0],
                    "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
                    "type": m.get("type"), "cited_by": m.get("is-referenced-by-count"),
                    "is_update_notice": bool(m.get("update-to"))})
    _out({"query": a.query, "total": msg.get("total-results"), "results": out})


def cmd_preprint(a):
    """bioRxiv / medRxiv: search by date+category, or details for one DOI."""
    if a.doi:
        res = _get(f"https://api.biorxiv.org/details/{a.server}/{a.doi}")
        _out(res)
        return
    res = _get(f"https://api.biorxiv.org/details/{a.server}/{a.start}/{a.end}/0")
    items = (res or {}).get("collection", [])
    if a.category:
        items = [i for i in items if a.category.lower() in (i.get("category") or "").lower()]
    if a.query:
        pat = re.compile("|".join(re.escape(w) for w in a.query.split()), re.I)
        items = [i for i in items if pat.search((i.get("title") or "") + (i.get("abstract") or ""))]
    _out(items[: a.n])


def cmd_arxiv(a):
    """arXiv search (Atom feed parsed to JSON)."""
    xml = _get("https://export.arxiv.org/api/query",
               {"search_query": a.query, "start": 0, "max_results": a.n,
                "sortBy": a.sort, "sortOrder": "descending"}, accept="application/atom+xml", raw=True)
    out = []
    for entry in re.findall(r"<entry>(.*?)</entry>", xml or "", re.S):
        def g(tag):
            m = re.search(rf"<{tag}>(.*?)</{tag}>", entry, re.S)
            return re.sub(r"\s+", " ", m.group(1)).strip() if m else None
        out.append({"id": g("id"), "title": g("title"), "published": g("published"),
                    "updated": g("updated"),
                    "authors": [re.sub(r"\s+", " ", n).strip() for n in
                                re.findall(r"<author>\s*<name>(.*?)</name>", entry, re.S)],
                    "doi": g("arxiv:doi"), "summary": g("summary")})
    _out(out)


def cmd_openalex(a):
    """OpenAlex works search (counts, venues, authors, open access status)."""
    params = {"search": a.query, "per-page": a.n, "mailto": EMAIL or None}
    if a.filter:
        params["filter"] = a.filter
    res = _get("https://api.openalex.org/works", params)
    _out([{"id": w.get("id"), "title": w.get("display_name"), "year": w.get("publication_year"),
           "doi": w.get("doi"), "type": w.get("type"),
           "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
           "cited_by": w.get("cited_by_count"),
           "open_access": (w.get("open_access") or {}).get("is_oa"),
           "retracted": w.get("is_retracted"),
           "authors": [au["author"]["display_name"] for au in (w.get("authorships") or [])[:8]]}
          for w in (res or {}).get("results", [])])


# ======================================================== genes and proteins
def cmd_gene(a):
    """Gene symbol/alias/ID -> identifiers, location, summary, GO terms (MyGene.info)."""
    res = _get("https://mygene.info/v3/query", {
        "q": a.query, "species": a.species, "size": a.n,
        "fields": "symbol,name,alias,entrezgene,ensembl.gene,uniprot.Swiss-Prot,"
                  "genomic_pos,type_of_gene,summary,go.BP.term,homologene.genes,map_location"})
    hits = (res or {}).get("hits", [])
    for h in hits:
        go = h.pop("go", None)
        if go:
            bp = go.get("BP", [])
            bp = bp if isinstance(bp, list) else [bp]
            h["go_bp"] = sorted({x.get("term") for x in bp if x.get("term")})[:15]
    _out(hits)


ENSEMBL = "https://rest.ensembl.org"


def cmd_ensembl(a):
    """Ensembl: gene coordinates, transcripts, orthologues, or genes in a region."""
    sp = a.species
    if a.region:
        _out(_get(f"{ENSEMBL}/overlap/region/{sp}/{a.region}",
                  {"feature": a.feature, "content-type": "application/json"}))
    elif a.orthologues:
        res = _get(f"{ENSEMBL}/homology/symbol/{sp}/{a.symbol}",
                   {"content-type": "application/json", "type": "orthologues",
                    "target_species": a.target or None, "format": "condensed"})
        _out([{"source": h.get("id"),
               "orthologues": [{"species": d["target"]["species"], "id": d["target"]["id"],
                                "type": d.get("type"), "identity": d["target"].get("perc_id")}
                               for d in h.get("homologies", [])]}
              for h in (res or {}).get("data", [])])
    else:
        _out(_get(f"{ENSEMBL}/lookup/symbol/{sp}/{a.symbol}",
                  {"content-type": "application/json", "expand": 1 if a.transcripts else 0}))


def cmd_vep(a):
    """Predicted consequence of a variant (Ensembl VEP), by rsID or region/allele."""
    sp = a.species
    if a.rsid:
        res = _get(f"{ENSEMBL}/vep/{sp}/id/{a.rsid}", {"content-type": "application/json"})
    else:
        res = _get(f"{ENSEMBL}/vep/{sp}/region/{a.region}/{a.allele}",
                   {"content-type": "application/json"})
    out = []
    for v in res or []:
        out.append({"input": v.get("input"), "most_severe": v.get("most_severe_consequence"),
                    "consequences": [{"gene": c.get("gene_symbol"), "transcript": c.get("transcript_id"),
                                      "terms": c.get("consequence_terms"),
                                      "impact": c.get("impact"), "hgvsp": c.get("hgvsp"),
                                      "sift": c.get("sift_prediction"),
                                      "polyphen": c.get("polyphen_prediction")}
                                     for c in (v.get("transcript_consequences") or [])[:10]]})
    _out(out)


def cmd_seq(a):
    """DNA/protein sequence for a gene symbol or region (Ensembl)."""
    if a.region:
        res = _get(f"{ENSEMBL}/sequence/region/{a.species}/{a.region}",
                   {"content-type": "application/json", "type": a.type})
    else:
        params = {"content-type": "application/json", "type": a.type}
        if a.type != "genomic":
            # a gene id yields one sequence per transcript; ask for them all
            params["multiple_sequences"] = 1
        res = _get(f"{ENSEMBL}/sequence/id/{a.id}", params)
        if a.canonical and isinstance(res, list) and len(res) > 1:
            look = _get(f"{ENSEMBL}/lookup/id/{a.id}", {"content-type": "application/json"}) or {}
            canon = (look.get("canonical_transcript") or "").split(".")[0]
            if canon:
                res = [r for r in res if canon in json.dumps(r)] or res
    _out(res)


def cmd_protein(a):
    """UniProt entry or search: function, domains, localisation, length."""
    q = a.query
    if re.fullmatch(r"([OPQ][0-9][A-Z0-9]{3}[0-9])|([A-NR-Z][0-9]([A-Z][A-Z0-9]{2}[0-9]){1,2})", q):
        hits = [_get(f"https://rest.uniprot.org/uniprotkb/{q}.json")]
    else:
        res = _get("https://rest.uniprot.org/uniprotkb/search", {
            "query": f"({q}) AND organism_id:{a.taxon}" + ("" if a.unreviewed else " AND reviewed:true"),
            "size": a.n, "format": "json"})
        hits = (res or {}).get("results", [])
    out = []
    for e in hits:
        if not e:
            continue
        comments = {}
        for c in e.get("comments", []):
            comments.setdefault(c.get("commentType"), []).append(c)
        fn = (comments.get("FUNCTION") or [{}])[0].get("texts", [{}])
        loc = (comments.get("SUBCELLULAR LOCATION") or [{}])[0].get("subcellularLocations", [])
        dis = [d.get("disease", {}).get("diseaseId")
               for d in comments.get("DISEASE", []) if d.get("disease")]
        rec = {
            "accession": e.get("primaryAccession"), "id": e.get("uniProtkbId"),
            "gene": ((e.get("genes") or [{}])[0].get("geneName") or {}).get("value"),
            "protein": ((e.get("proteinDescription") or {}).get("recommendedName") or {})
                       .get("fullName", {}).get("value"),
            "organism": (e.get("organism") or {}).get("scientificName"),
            "length": (e.get("sequence") or {}).get("length"),
            "function": fn[0].get("value") if fn else None,
            "subcellular": [l.get("location", {}).get("value") for l in loc][:8],
            "diseases": dis[:8],
            "ptm": sorted({f.get("type") for f in e.get("features", [])
                           if f.get("type") in ("Modified residue", "Glycosylation", "Disulfide bond")}),
            "domains": sorted({f.get("description") for f in e.get("features", [])
                               if f.get("type") in ("Domain", "Region") and f.get("description")})[:15],
        }
        if a.sequence:
            rec["sequence"] = (e.get("sequence") or {}).get("value")
        out.append(rec)
    _out(out)


def cmd_interpro(a):
    """InterPro domains and families for a UniProt accession."""
    res = _get(f"https://www.ebi.ac.uk/interpro/api/entry/InterPro/protein/uniprot/{a.accession}/",
               {"page_size": a.n})
    _out([{"interpro": r["metadata"]["accession"], "name": r["metadata"]["name"],
           "type": r["metadata"]["type"],
           "locations": [[f["start"], f["end"]]
                         for p in r.get("proteins", []) for e in p.get("entry_protein_locations", [])
                         for f in e.get("fragments", [])]}
          for r in (res or {}).get("results", [])])


def cmd_go(a):
    """GO annotations for a protein (QuickGO)."""
    res = _get("https://www.ebi.ac.uk/QuickGO/services/annotation/search",
               {"geneProductId": a.accession, "limit": a.n, "aspect": a.aspect})
    seen, out = set(), []
    for r in (res or {}).get("results", []):
        key = r.get("goId")
        if key in seen:
            continue
        seen.add(key)
        out.append({"go_id": key, "name": None, "aspect": r.get("goAspect"),
                    "evidence": r.get("goEvidence"), "reference": r.get("reference")})
    # the annotation endpoint returns ids only; fetch the term names in one call
    for chunk in [list(seen)[i:i + 50] for i in range(0, len(seen), 50)]:
        try:
            terms = _get("https://www.ebi.ac.uk/QuickGO/services/ontology/go/terms/"
                         + ",".join(chunk))
        except Exception:
            break
        names = {t["id"]: t.get("name") for t in (terms or {}).get("results", [])}
        for row in out:
            if row["go_id"] in names:
                row["name"] = names[row["go_id"]]
    _out(out)


def cmd_hpa(a):
    """Human Protein Atlas: tissue/cell expression and subcellular location."""
    cols = ("g,gs,eg,up,pc,upbp,rnatsm,rnatd,rnats,scl,ab,"
            "t_RNA_skeletal_muscle,t_RNA_heart_muscle,t_RNA_lung,t_RNA_liver")
    res = _get("https://www.proteinatlas.org/api/search_download.php",
               {"search": a.gene, "format": "json", "columns": cols, "compress": "no"})
    _out((res or [])[: a.n])


def cmd_ols(a):
    """Ontology term lookup across EFO, MONDO, GO, UBERON, HP, CL (OLS4)."""
    res = _get("https://www.ebi.ac.uk/ols4/api/search",
               {"q": a.query, "rows": a.n, "ontology": a.ontology})
    _out([{"iri": d.get("iri"), "label": d.get("label"), "ontology": d.get("ontology_prefix"),
           "short_form": d.get("short_form"), "description": (d.get("description") or [None])[0]}
          for d in (res or {}).get("response", {}).get("docs", [])])


def cmd_antibody(a):
    """Antibody Registry: antibodies against a target, with RRIDs."""
    res = _get("https://www.antibodyregistry.org/api/antibodies",
               {"search": a.query, "size": a.n})
    items = res if isinstance(res, list) else (res or {}).get("items", res)
    _out(items)


# ====================================================== pathways / networks
def cmd_pathways(a):
    """Reactome over-representation analysis for a gene list."""
    genes = _ids(a.genes)
    res = _get("https://reactome.org/AnalysisService/identifiers/projection",
               {"pageSize": a.n, "page": 1, "species": a.species},
               data="\n".join(genes).encode(), ctype="text/plain")
    _out({"genes": genes, "not_found": (res or {}).get("identifiersNotFound"),
          "pathways": [{"stId": p["stId"], "name": p["name"],
                        "found": p["entities"]["found"], "total": p["entities"]["total"],
                        "p": p["entities"]["pValue"], "fdr": p["entities"]["fdr"]}
                       for p in (res or {}).get("pathways", [])]})


def cmd_string(a):
    """STRING functional association network for a gene list."""
    res = _get("https://string-db.org/api/json/network", {
        "identifiers": "\r".join(_ids(a.genes)), "species": a.taxon,
        "required_score": a.score, "caller_identity": "science-kit"})
    _out([{"a": r["preferredName_A"], "b": r["preferredName_B"], "score": r["score"]}
          for r in (res or [])])


def cmd_intact(a):
    """IntAct: experimentally detected binding partners of a protein."""
    res = _get(f"https://www.ebi.ac.uk/intact/ws/interaction/findInteractions/{urllib.parse.quote(a.query)}",
               {"page": 0, "pageSize": a.n})
    _out([{"a": r.get("moleculeA"), "b": r.get("moleculeB"),
           "type": r.get("type"), "method": r.get("detectionMethod"),
           "score": r.get("intactMiscore"), "publication": r.get("publicationPubmedIdentifier")}
          for r in (res or {}).get("content", [])])


def cmd_complex(a):
    """Complex Portal: curated complexes containing a protein."""
    res = _get(f"https://www.ebi.ac.uk/intact/complex-ws/search/{urllib.parse.quote(a.query)}",
               {"size": a.n})
    _out([{"complex_ac": e.get("complexAC"), "name": e.get("complexName"),
           "organism": e.get("organismName"), "description": e.get("description")}
          for e in (res or {}).get("elements", [])])


# =========================================================== omics datasets
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _ncbi(url, params=None, **kw):
    """Any NCBI call: adds tool/email/api_key and keeps under the rate limit."""
    wait = _NCBI_MIN_INTERVAL - (time.time() - _ncbi_last[0])
    if wait > 0:
        time.sleep(wait)
    p = dict(params or {})
    p.setdefault("tool", TOOL)
    if EMAIL:
        p.setdefault("email", EMAIL)
    if NCBI_KEY:
        p.setdefault("api_key", NCBI_KEY)
    try:
        return _get(url, p, **kw)
    finally:
        _ncbi_last[0] = time.time()


def cmd_geo(a):
    """GEO DataSets / Series search (NCBI E-utilities)."""
    ids = (_ncbi(f"{EUTILS}/esearch.fcgi",
                 {"db": "gds", "term": a.query, "retmax": a.n, "retmode": "json"})
           or {}).get("esearchresult", {}).get("idlist", [])
    if not ids:
        _out([])
        return
    res = (_ncbi(f"{EUTILS}/esummary.fcgi",
                 {"db": "gds", "id": ",".join(ids), "retmode": "json"}) or {}).get("result", {})
    _out([{"accession": res[i].get("accession"), "title": res[i].get("title"),
           "type": res[i].get("gdstype"), "taxon": res[i].get("taxon"),
           "n_samples": res[i].get("n_samples"), "platform": res[i].get("gpl"),
           "pubmed": res[i].get("pubmedids"), "ftp": res[i].get("ftplink"),
           "summary": (res[i].get("summary") or "")[:400]}
          for i in ids if i in res])


def cmd_arrayexpress(a):
    """ArrayExpress / BioStudies functional genomics search."""
    res = _get("https://www.ebi.ac.uk/biostudies/api/v1/arrayexpress/search",
               {"query": a.query, "pageSize": a.n})
    _out([{"accession": h.get("accession"), "title": h.get("title"),
           "release_date": h.get("release_date"), "organism": h.get("organism"),
           "assay": h.get("assay_by_molecule"), "n_samples": h.get("samples")}
          for h in (res or {}).get("hits", [])])


def cmd_pride(a):
    """PRIDE proteomics projects."""
    res = _get("https://www.ebi.ac.uk/pride/ws/archive/v3/search/projects",
               {"keyword": a.query, "pageSize": a.n, "page": 0})
    items = res if isinstance(res, list) else (res or {}).get("_embedded", {}).get("projects", res)
    _out([{"accession": p.get("accession"), "title": p.get("title"),
           "species": p.get("organisms"), "instruments": p.get("instruments"),
           "submission_date": p.get("submissionDate")}
          for p in (items or [])][: a.n])


def cmd_metabolights(a):
    """MetaboLights study list or one study (MTBLS accession)."""
    if a.accession:
        _out(_get(f"https://www.ebi.ac.uk/metabolights/ws/studies/{a.accession}"))
    else:
        res = _get("https://www.ebi.ac.uk/metabolights/ws/studies")
        _out((res or {}).get("content", res))


def cmd_mgnify(a):
    """MGnify metagenomics studies."""
    res = _get("https://www.ebi.ac.uk/metagenomics/api/v1/studies",
               {"search": a.query, "page_size": a.n},
               headers={"Accept": "application/json"})
    _out([{"accession": d["attributes"].get("accession"),
           "name": d["attributes"].get("study-name"),
           "biome": (d.get("relationships", {}).get("biomes", {}).get("data") or [{}])[0].get("id"),
           "samples": d["attributes"].get("samples-count")}
          for d in (res or {}).get("data", [])])


# ================================================= single cell / expression
def cmd_gtex(a):
    """GTEx: median gene expression across tissues (bulk RNA-seq)."""
    gid = a.gencode_id
    if not gid:
        ref = _get("https://gtexportal.org/api/v2/reference/gene",
                   {"geneId": a.gene, "page": 0, "itemsPerPage": 5})
        hits = (ref or {}).get("data", [])
        if not hits:
            print(f"gene not found in GTEx: {a.gene}", file=sys.stderr)
            sys.exit(2)
        gid = hits[0]["gencodeId"]
    res = _get("https://gtexportal.org/api/v2/expression/medianGeneExpression",
               {"gencodeId": gid, "itemsPerPage": 100})
    rows = sorted(({"tissue": d.get("tissueSiteDetailId"), "median_tpm": d.get("median")}
                   for d in (res or {}).get("data", [])),
                  key=lambda r: -(r["median_tpm"] or 0))
    _out({"gene": a.gene, "gencodeId": gid, "unit": "median TPM", "tissues": rows[: a.n]})


def _cell_types():
    base = "https://cellguide.cellxgene.cziscience.com"
    snapshot = _get(f"{base}/latest_snapshot_identifier", raw=True).strip()
    if not snapshot.isdecimal():
        raise ValueError("Unexpected Cell Guide snapshot identifier")
    return _get(f"{base}/{snapshot}/celltype_metadata.json")

def cmd_cellguide(a):
    """Search Cell Guide ontology labels, descriptions and synonyms."""
    matches = [cell for cell in _cell_types().values()
               if a.query.lower() in json.dumps(cell, ensure_ascii=False).lower()][:a.n]
    _out(matches or {"note": "no match; try a Cell Ontology label such as 'fibroblast'"})


# ============================================================ human genetics
GNOMAD = "https://gnomad.broadinstitute.org/api"


def cmd_gnomad(a):
    """gnomAD: allele frequency for a variant, or constraint for a gene."""
    if a.variant:
        q = """query($v:String!,$d:DatasetId!){ variant(variantId:$v, dataset:$d){
                 variant_id rsids
                 genome{ ac an af homozygote_count populations{id ac an} }
                 exome{ ac an af homozygote_count } } }"""
        _out(_gql(GNOMAD, q, {"v": a.variant, "d": a.dataset}))
    else:
        q = """query($g:String!){ gene(gene_symbol:$g, reference_genome:GRCh38){
                 gene_id symbol chrom start stop
                 gnomad_constraint{ pli oe_lof oe_lof_lower oe_lof_upper lof_z mis_z syn_z } } }"""
        _out(_gql(GNOMAD, q, {"g": a.gene}))


def _gwas(rsid, gene, limit):
    if not (rsid or gene):
        raise ValueError("Supply --rsid or --gene")
    params = {"rs_id": rsid} if rsid else {"mapped_gene": gene, "extended_geneset": "true"}
    params["size"] = max(1, min(limit, 100))
    url = "https://www.ebi.ac.uk/gwas/rest/api/v2/associations"
    rows = []
    while url and len(rows) < limit:
        res = _get(url, params)
        rows.extend(res["_embedded"]["associations"])
        url = res.get("_links", {}).get("next", {}).get("href")
        params = None
    return rows[:limit]

def cmd_gwas(a):
    rows = _gwas(a.rsid, a.gene, a.n)
    _out([{"p_value": row["p_value"], "or_beta": row.get("or_per_copy_num") or row.get("beta"),
           "beta_unit": row.get("beta_unit"), "risk_allele": row.get("snp_effect_allele"),
           "reported_trait": row.get("reported_trait"), "accession_id": row.get("accession_id"),
           "association_id": row["association_id"]} for row in rows])

def _clingen(gene):
    url = "https://search.clinicalgenome.org/kb/reports/curation-activity-summary-report"
    rows = csv.reader(io.StringIO(_get(url, accept="text/csv", raw=True)))
    header = next(row for row in rows if "hgnc_id" in row)
    index = header.index("hgnc_id")
    return [dict(zip(header, row)) for row in rows if len(row) > index and row[index] == gene]

def cmd_clingen(a):
    _out(_clingen(a.gene))


# =========================================================== cancer genomics
CBIO = "https://www.cbioportal.org/api"


def cmd_cbioportal(a):
    """cBioPortal: how often a gene is mutated in a study cohort."""
    if a.list_studies:
        res = _get(f"{CBIO}/studies", {"projection": "SUMMARY", "pageSize": a.n})
        _out([{"id": s.get("studyId"), "name": s.get("name"),
               "cancer_type": s.get("cancerTypeId"), "samples": s.get("allSampleCount")}
              for s in (res or [])])
        return
    g = _get(f"{CBIO}/genes/{a.gene}")
    if not g:
        print(f"gene not found: {a.gene}", file=sys.stderr)
        sys.exit(2)
    res = _post_json(f"{CBIO}/molecular-profiles/{a.study}_mutations/mutations/fetch"
                     f"?sampleListId={a.study}_all&projection=SUMMARY",
                     {"entrezGeneIds": [g["entrezGeneId"]]})
    muts = res or []
    counts = {}
    for m in muts:
        counts[m.get("proteinChange")] = counts.get(m.get("proteinChange"), 0) + 1
    _out({"gene": a.gene, "study": a.study, "entrez": g["entrezGeneId"],
          "mutated_samples": len({m.get("sampleId") for m in muts}),
          "top_changes": sorted(counts.items(), key=lambda kv: -kv[1])[:20]})


def _civic(gene):
    query = """query($n:String!){ genes(entrezSymbols:[$n], first:1){ nodes{ id name description
             variants(first:50){ nodes{ id name } } } } }"""
    return _gql("https://civicdb.org/api/graphql", query, {"n": gene})


def cmd_civic(a):
    _out(_civic(a.gene))


# =========================================================== gene regulation
def cmd_jaspar(a):
    """JASPAR: transcription factor binding motifs (PFM)."""
    if a.matrix_id:
        _out(_get(f"https://jaspar.elixir.no/api/v1/matrix/{a.matrix_id}/", {"format": "json"}))
        return
    res = _get("https://jaspar.elixir.no/api/v1/matrix/",
               {"search": a.query, "format": "json", "page_size": a.n,
                "collection": a.collection, "tax_group": a.tax_group})
    _out([{"matrix_id": m.get("matrix_id"), "name": m.get("name"),
           "collection": m.get("collection"), "class": m.get("class"),
           "species": m.get("species")} for m in (res or {}).get("results", [])])


def cmd_ucsc(a):
    """UCSC Genome Browser: track data for a region, or list tracks/genomes."""
    if a.list_tracks:
        _out(_get("https://api.genome.ucsc.edu/list/tracks", {"genome": a.genome}))
        return
    chrom, rng = a.region.split(":")
    start, end = rng.replace(",", "").split("-")
    _out(_get("https://api.genome.ucsc.edu/getData/track",
              {"genome": a.genome, "track": a.track, "chrom": chrom,
               "start": start, "end": end}))


def cmd_rfam(a):
    """Rfam: non-coding RNA families."""
    if a.accession:
        _out(_get(f"https://rfam.org/family/{a.accession}", {"content-type": "application/json"}))
        return
    _out(_get("https://rfam.org/search", {"q": a.query, "content-type": "application/json"}))


# ============================================================== structures
def cmd_pdb(a):
    """RCSB PDB full-text search -> entries with method and resolution."""
    body = {"query": {"type": "terminal", "service": "full_text",
                      "parameters": {"value": a.query}},
            "return_type": "entry",
            "request_options": {"paginate": {"start": 0, "rows": a.n}}}
    res = _post_json("https://search.rcsb.org/rcsbsearch/v2/query", body) or {}
    out = []
    for hit in res.get("result_set", []):
        e = _get(f"https://data.rcsb.org/rest/v1/core/entry/{hit['identifier']}") or {}
        out.append({"pdb": hit["identifier"], "title": (e.get("struct") or {}).get("title"),
                    "method": (e.get("exptl") or [{}])[0].get("method"),
                    "resolution": ((e.get("rcsb_entry_info") or {}).get("resolution_combined") or [None])[0],
                    "polymer_entities": (e.get("rcsb_entry_info") or {}).get("polymer_entity_count"),
                    "released": (e.get("rcsb_accession_info") or {}).get("initial_release_date")})
    _out(out)


def cmd_alphafold(a):
    """AlphaFold DB: predicted model and per-residue confidence for a UniProt accession."""
    res = _get(f"https://alphafold.ebi.ac.uk/api/prediction/{a.accession}")
    _out([{"uniprot": m.get("uniprotAccession"), "gene": m.get("gene"),
           "organism": m.get("organismScientificName"),
           "model_version": m.get("latestVersion"), "pdb_url": m.get("pdbUrl"),
           "cif_url": m.get("cifUrl"), "pae_url": m.get("paeImageUrl"),
           "fraction_plddt_very_high": m.get("fractionPlddtVeryHigh"),
           "fraction_plddt_low": m.get("fractionPlddtLow")}
          for m in (res or [])])


def cmd_emdb(a):
    """EMDB: cryo-EM maps, resolution and fitted models."""
    res = _get("https://www.ebi.ac.uk/emdb/api/search/" + urllib.parse.quote(a.query),
               {"rows": a.n, "format": "json"})
    _out(res)


# =============================================================== chemistry
PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"


def cmd_pubchem(a):
    """PubChem: resolve a name/SMILES/InChIKey/CID to a compound with properties."""
    ns = a.namespace
    key = urllib.parse.quote(a.query, safe="")
    props = ("MolecularFormula,MolecularWeight,CanonicalSMILES,InChIKey,IUPACName,"
             "XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,RotatableBondCount")
    rec = _ncbi(f"{PUG}/compound/{ns}/{key}/property/{props}/JSON")
    if not rec:
        print(f"not found in PubChem: {a.query}", file=sys.stderr)
        sys.exit(2)
    out = {"properties": (rec.get("PropertyTable") or {}).get("Properties", [])}
    if a.synonyms:
        syn = _ncbi(f"{PUG}/compound/{ns}/{key}/synonyms/JSON") or {}
        info = (syn.get("InformationList") or {}).get("Information", [{}])[0]
        out["synonyms"] = (info.get("Synonym") or [])[:20]
    _out(out)


def cmd_chebi(a):
    """ChEBI: ontology entry, roles and parent classes for a compound."""
    res = _get("https://www.ebi.ac.uk/chebi/backend/api/public/es_search/",
               {"term": a.query, "size": a.n, "page": 1})
    _out(res)


def _bindingdb(accession):
    return _get("https://www.bindingdb.org/rest/getLigandsByUniprots",
                {"uniprot": accession, "response": "application/json"})

def cmd_bindingdb(a):
    _out(_bindingdb(a.accession))

def _rhea(query, limit):
    body = _get("https://www.rhea-db.org/rhea",
                {"query": query, "columns": "rhea-id,equation", "format": "tsv", "limit": limit},
                accept="text/tab-separated-values", raw=True)
    return [{"id": row["Reaction identifier"], "equation": row["Equation"]}
            for row in csv.DictReader(io.StringIO(body), delimiter="\t")]

def cmd_rhea(a):
    _out(_rhea(a.query, a.n))


def cmd_chembl(a):
    """ChEMBL: molecule search with mechanism of action and development phase."""
    res = _get("https://www.ebi.ac.uk/chembl/api/data/molecule/search.json",
               {"q": a.query, "limit": a.n})
    out = []
    for m in (res or {}).get("molecules", []):
        cid = m.get("molecule_chembl_id")
        mech = _get("https://www.ebi.ac.uk/chembl/api/data/mechanism.json",
                    {"molecule_chembl_id": cid}) or {}
        out.append({"chembl_id": cid, "name": m.get("pref_name"),
                    "max_phase": m.get("max_phase"), "type": m.get("molecule_type"),
                    "first_approval": m.get("first_approval"),
                    "properties": m.get("molecule_properties"),
                    "mechanisms": [{"action": x.get("action_type"),
                                    "moa": x.get("mechanism_of_action"),
                                    "target": x.get("target_chembl_id")}
                                   for x in mech.get("mechanisms", [])]})
    _out(out)


def cmd_bioactivity(a):
    """ChEMBL: measured activities for a target or a molecule."""
    params = {"limit": a.n, "format": "json"}
    if a.target:
        params["target_chembl_id"] = a.target
    if a.molecule:
        params["molecule_chembl_id"] = a.molecule
    if a.type:
        params["standard_type"] = a.type
    res = _get("https://www.ebi.ac.uk/chembl/api/data/activity.json", params)
    _out([{"molecule": x.get("molecule_chembl_id"), "target": x.get("target_chembl_id"),
           "type": x.get("standard_type"), "value": x.get("standard_value"),
           "units": x.get("standard_units"), "assay": x.get("assay_description"),
           "doc": x.get("document_chembl_id")}
          for x in (res or {}).get("activities", [])])


# ============================================================ drugs/clinical
OT = "https://api.platform.opentargets.org/api/v4/graphql"


def cmd_opentargets(a):
    """Open Targets: targets associated with a disease, or a target's profile."""
    if a.disease:
        q = """query($id:String!,$n:Int!){ disease(efoId:$id){ id name
                 associatedTargets(page:{index:0,size:$n}){ count rows{
                   score target{ id approvedSymbol approvedName biotype } } } } }"""
        _out(_gql(OT, q, {"id": a.disease, "n": a.n}))
    elif a.target:
        q = """query($id:String!,$n:Int!){ target(ensemblId:$id){ id approvedSymbol approvedName
                 biotype tractability{ label modality value }
                 geneticConstraint{ constraintType score }
                 associatedDiseases(page:{index:0,size:$n}){ count rows{
                   score disease{ id name } } } } }"""
        _out(_gql(OT, q, {"id": a.target, "n": a.n}))
    else:
        q = """query($s:String!){ search(queryString:$s, entityNames:["disease","target","drug"]){
                 hits{ id name entity description } } }"""
        _out(_gql(OT, q, {"s": a.search}))


def cmd_drugsatfda(a):
    """Drugs@FDA: approvals, application holder and marketing status."""
    res = _get("https://api.fda.gov/drug/drugsfda.json",
               {"search": f'openfda.generic_name:"{a.drug}" OR openfda.brand_name:"{a.drug}"',
                "limit": a.n})
    _out([{"application_number": r.get("application_number"), "sponsor": r.get("sponsor_name"),
           "products": [{"brand": p.get("brand_name"), "dosage_form": p.get("dosage_form"),
                         "strength": p.get("active_ingredients"),
                         "marketing_status": p.get("marketing_status")}
                        for p in r.get("products", [])],
           "submissions": [{"type": s.get("submission_type"), "status": s.get("submission_status"),
                            "date": s.get("submission_status_date")}
                           for s in (r.get("submissions") or [])[:5]]}
          for r in (res or {}).get("results", [])])


def cmd_druglabel(a):
    """openFDA: sections of a drug's US label."""
    res = _get("https://api.fda.gov/drug/label.json",
               {"search": f'openfda.generic_name:"{a.drug}" OR openfda.brand_name:"{a.drug}"',
                "limit": 1})
    if not res or not res.get("results"):
        print("no label found", file=sys.stderr)
        sys.exit(2)
    r = res["results"][0]
    keys = ["boxed_warning", "indications_and_usage", "dosage_and_administration",
            "contraindications", "warnings_and_cautions", "adverse_reactions",
            "drug_interactions", "mechanism_of_action", "pharmacokinetics",
            "use_in_specific_populations"]
    _out({"brand": r.get("openfda", {}).get("brand_name"),
          "generic": r.get("openfda", {}).get("generic_name"),
          "effective_time": r.get("effective_time"),
          **{k: (r.get(k) or [None])[0] for k in keys}})


def cmd_trials(a):
    """ClinicalTrials.gov v2 search."""
    res = _get("https://clinicaltrials.gov/api/v2/studies", {
        "query.cond": a.condition, "query.intr": a.intervention, "query.term": a.term,
        "query.spons": a.sponsor, "query.locn": a.location,
        "filter.overallStatus": a.status, "pageSize": a.n, "format": "json"})
    out = []
    for s in (res or {}).get("studies", []):
        p = s.get("protocolSection", {})
        idm, st, de = (p.get("identificationModule", {}), p.get("statusModule", {}),
                       p.get("designModule", {}))
        out.append({"nct": idm.get("nctId"), "title": idm.get("briefTitle"),
                    "sponsor": (p.get("sponsorCollaboratorsModule", {})
                                .get("leadSponsor", {}).get("name")),
                    "status": st.get("overallStatus"),
                    "start": (st.get("startDateStruct") or {}).get("date"),
                    "completion": (st.get("primaryCompletionDateStruct") or {}).get("date"),
                    "phase": de.get("phases"),
                    "enrollment": (de.get("enrollmentInfo") or {}).get("count"),
                    "conditions": p.get("conditionsModule", {}).get("conditions"),
                    "interventions": [i.get("name") for i in
                                      p.get("armsInterventionsModule", {}).get("interventions", [])],
                    "primary_outcomes": [o.get("measure") for o in
                                         p.get("outcomesModule", {}).get("primaryOutcomes", [])],
                    "has_results": bool(s.get("resultsSection"))})
    _out(out)


def cmd_trial(a):
    """One trial by NCT number, full protocol section."""
    _out(_get(f"https://clinicaltrials.gov/api/v2/studies/{a.nct}", {"format": "json"}))


# ================================================================= funding
def cmd_grants(a):
    """Grants.gov: US federal funding opportunities (NOFOs/FOAs) and deadlines."""
    payload = {"keyword": a.query or "", "rows": a.n, "oppStatuses": a.status}
    if a.agency:
        payload["agencies"] = a.agency
    if a.number:
        payload["oppNum"] = a.number
    res = _post_json("https://api.grants.gov/v1/api/search2", payload)
    hits = ((res or {}).get("data") or {}).get("oppHits", [])
    _out([{"number": h.get("number"), "title": h.get("title"), "agency": h.get("agency"),
           "status": h.get("oppStatus"), "open_date": h.get("openDate"),
           "close_date": h.get("closeDate"), "id": h.get("id"),
           "url": f"https://www.grants.gov/search-results-detail/{h.get('id')}"}
          for h in hits])


def cmd_reporter(a):
    """NIH RePORTER: funded projects (who already has money for this)."""
    payload = {"criteria": {}, "include_fields":
               ["ProjectNum", "ProjectTitle", "Organization", "FiscalYear",
                "AwardAmount", "PrincipalInvestigators", "Terms", "AbstractText"],
               "offset": 0, "limit": a.n}
    if a.query:
        payload["criteria"]["advanced_text_search"] = {
            "operator": "and", "search_field": "projecttitle,abstracttext,terms",
            "search_text": a.query}
    if a.pi:
        payload["criteria"]["pi_names"] = [{"any_name": a.pi}]
    if a.year:
        payload["criteria"]["fiscal_years"] = [int(y) for y in _ids(a.year)]
    res = _post_json("https://api.reporter.nih.gov/v2/projects/search", payload)
    _out([{"project": r.get("project_num"), "title": r.get("project_title"),
           "org": (r.get("organization") or {}).get("org_name"),
           "fy": r.get("fiscal_year"), "amount": r.get("award_amount"),
           "pis": [p.get("full_name") for p in (r.get("principal_investigators") or [])]}
          for r in (res or {}).get("results", [])])


# ================================================================== doctor
CHECKS = [
    ("europepmc", "literature", lambda: _get(f"{EPMC}/search", {"query": "fibrosis", "format": "json", "pageSize": 1})),
    ("crossref", "literature", lambda: _get("https://api.crossref.org/works/10.1038/nature12373")),
    ("openalex", "literature", lambda: _get("https://api.openalex.org/works", {"per-page": 1})),
    ("arxiv", "literature", lambda: _get("https://export.arxiv.org/api/query", {"search_query": "all:crispr", "max_results": 1}, accept="application/atom+xml", raw=True)),
    ("biorxiv", "literature", lambda: _get("https://api.biorxiv.org/details/biorxiv/2024-01-01/2024-01-02/0")),
    ("mygene", "gene/protein", lambda: _get("https://mygene.info/v3/query", {"q": "TP53", "size": 1})),
    ("ensembl", "gene/protein", lambda: _get(f"{ENSEMBL}/lookup/symbol/homo_sapiens/TP53", {"content-type": "application/json"})),
    ("uniprot", "gene/protein", lambda: _get("https://rest.uniprot.org/uniprotkb/P04637.json")),
    ("interpro", "gene/protein", lambda: _get("https://www.ebi.ac.uk/interpro/api/entry/InterPro/protein/uniprot/P04637/", {"page_size": 1})),
    ("quickgo", "gene/protein", lambda: _get("https://www.ebi.ac.uk/QuickGO/services/annotation/search", {"geneProductId": "P04637", "limit": 1})),
    ("proteinatlas", "gene/protein", lambda: _get("https://www.proteinatlas.org/api/search_download.php", {"search": "TP53", "format": "json", "columns": "g", "compress": "no"})),
    ("ols4", "gene/protein", lambda: _get("https://www.ebi.ac.uk/ols4/api/search", {"q": "fibrosis", "rows": 1})),
    ("antibodyregistry", "gene/protein", lambda: _get("https://www.antibodyregistry.org/api/antibodies", {"search": "TP53", "size": 1})),
    ("reactome", "pathways", lambda: _get("https://reactome.org/ContentService/data/query/R-HSA-170834")),
    ("string", "pathways", lambda: _get("https://string-db.org/api/json/network", {"identifiers": "TP53", "caller_identity": "science-kit"})),
    ("intact", "pathways", lambda: _get("https://www.ebi.ac.uk/intact/ws/interaction/findInteractions/TP53", {"page": 0, "pageSize": 1})),
    ("complexportal", "pathways", lambda: _get("https://www.ebi.ac.uk/intact/complex-ws/search/TP53", {"size": 1})),
    ("ncbi_eutils", "datasets", lambda: _ncbi(f"{EUTILS}/esearch.fcgi", {"db": "gds", "term": "fibrosis", "retmax": 1, "retmode": "json"})),
    ("biostudies", "datasets", lambda: _get("https://www.ebi.ac.uk/biostudies/api/v1/arrayexpress/search", {"query": "fibrosis", "pageSize": 1})),
    ("pride", "datasets", lambda: _get("https://www.ebi.ac.uk/pride/ws/archive/v3/search/projects", {"keyword": "fibrosis", "pageSize": 1, "page": 0})),
    ("metabolights", "datasets", lambda: _get("https://www.ebi.ac.uk/metabolights/ws/studies")),
    ("mgnify", "datasets", lambda: _get("https://www.ebi.ac.uk/metagenomics/api/v1/studies", {"page_size": 1})),
    ("gtex", "expression", lambda: _get("https://gtexportal.org/api/v2/reference/gene", {"geneId": "TP53"})),
    ("cellxgene", "expression", lambda: _cell_types()["CL:0000057"]["name"] == "fibroblast"),
    ("gnomad", "human genetics", lambda: _gql(GNOMAD, "{ gene(gene_symbol:\"TP53\", reference_genome:GRCh38){ gene_id } }")),
    ("gwas_catalog", "human genetics", lambda: _gwas("rs7329174", None, 1)[0]["association_id"]),
    ("clingen", "human genetics", lambda: _clingen("HGNC:11998")),
    ("cbioportal", "cancer", lambda: _get(f"{CBIO}/genes/TP53")),
    ("civic", "cancer", lambda: _civic("BRAF")["genes"]["nodes"][0]["name"] == "BRAF"),
    ("jaspar", "regulation", lambda: _get("https://jaspar.elixir.no/api/v1/matrix/", {"search": "SMAD3", "format": "json", "page_size": 1})),
    ("ucsc", "regulation", lambda: _get("https://api.genome.ucsc.edu/list/ucscGenomes")),
    ("rfam", "regulation", lambda: _get("https://rfam.org/family/RF00005", {"content-type": "application/json"})),
    ("rcsb_pdb", "structure", lambda: _get("https://data.rcsb.org/rest/v1/core/entry/1A3N")),
    ("alphafold", "structure", lambda: _get("https://alphafold.ebi.ac.uk/api/prediction/P04637")),
    ("emdb", "structure", lambda: _get("https://www.ebi.ac.uk/emdb/api/search/ribosome", {"rows": 1})),
    ("pubchem", "chemistry", lambda: _ncbi(f"{PUG}/compound/name/aspirin/property/MolecularFormula/JSON")),
    ("chebi", "chemistry", lambda: _get("https://www.ebi.ac.uk/chebi/backend/api/public/es_search/", {"term": "water", "size": 1, "page": 1})),
    ("bindingdb", "chemistry", lambda: _bindingdb("P04637")["getLindsByUniprotsResponse"]["affinities"][0]["monomerid"]),
    ("rhea", "chemistry", lambda: _rhea("CHEBI:15377", 1)[0]["id"].startswith("RHEA:")),
    ("chembl", "chemistry", lambda: _get("https://www.ebi.ac.uk/chembl/api/data/molecule/search.json", {"q": "aspirin", "limit": 1})),
    ("opentargets", "drugs", lambda: _gql(OT, '{ search(queryString:"fibrosis", entityNames:["disease"]){ hits{ id } } }')),
    ("openfda", "drugs", lambda: _get("https://api.fda.gov/drug/label.json", {"search": 'openfda.generic_name:"aspirin"', "limit": 1})),
    ("clinicaltrials", "clinical", lambda: _get("https://clinicaltrials.gov/api/v2/studies", {"pageSize": 1, "format": "json"})),
    ("grants_gov", "funding", lambda: _post_json("https://api.grants.gov/v1/api/search2", {"keyword": "fibrosis", "rows": 1})),
    ("nih_reporter", "funding", lambda: _post_json("https://api.reporter.nih.gov/v2/projects/search", {"criteria": {"fiscal_years": [2024]}, "limit": 1, "offset": 0})),
]


def _redact_proxy(url):
    """Show only scheme://host:port of a proxy; never its user name, password or token."""
    if not url:
        return None
    try:
        u = urllib.parse.urlsplit(url if "://" in url else "http://" + url)
        host = u.hostname or "?"
        port = f":{u.port}" if u.port else ""
        cred = " (credentials hidden)" if (u.username or u.password) else ""
        return f"{u.scheme}://{host}{port}{cred}"
    except Exception:
        return "set (unparseable, hidden)"


def cmd_doctor(a):
    """Check this machine: Python, optional packages and every data source."""
    import platform
    env = {"python": sys.version.split()[0], "platform": platform.platform(),
           "scitools": os.path.abspath(__file__),
           "proxy": _redact_proxy(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")),
           "email_set": bool(EMAIL)}
    pkgs = {}
    for p in ("numpy", "pandas", "scipy", "matplotlib", "statsmodels", "seaborn",
              "pypdf", "scanpy", "biopython"):
        try:
            __import__("Bio" if p == "biopython" else p)
            pkgs[p] = "ok"
        except Exception:
            pkgs[p] = "missing"
    tools = {}
    for t in ("pdftotext", "pdftoppm", "pandoc", "git"):
        tools[t] = "ok" if any(os.access(os.path.join(d, t), os.X_OK)
                               for d in os.environ.get("PATH", "").split(os.pathsep)) else "missing"
    checks, only = [], (a.only or "").lower()
    for name, group, fn in CHECKS:
        if only and only not in name and only not in group:
            continue
        t0 = time.time()
        try:
            r = fn()
            status = "ok" if r else "empty"
            detail = None
        except Exception as e:
            status, detail = "FAIL", str(e)[:140]
        checks.append({"source": name, "group": group, "status": status,
                       "ms": int((time.time() - t0) * 1000), "detail": detail})
    ok = sum(1 for c in checks if c["status"] == "ok")
    _out({"environment": env, "python_packages": pkgs, "command_line_tools": tools,
          "data_sources": {"ok": ok, "checked": len(checks),
                           "failing": [c["source"] for c in checks if c["status"] != "ok"]},
          "checks": checks})


def cmd_unibind(a):
    """UniBind: ChIP-seq-derived TF binding site datasets for a transcription factor."""
    res = _get("https://unibind.uio.no/api/v1/datasets/",
               {"tf_name": a.tf, "format": "json", "page_size": a.n})
    _out((res or {}).get("results", res))


def cmd_gtex_eqtl(a):
    """GTEx: significant single-tissue eQTLs for a gene."""
    gid = a.gencode_id
    if not gid:
        ref = _get("https://gtexportal.org/api/v2/reference/gene",
                   {"geneId": a.gene, "page": 0, "itemsPerPage": 5})
        hits = (ref or {}).get("data", [])
        if not hits:
            print(f"gene not found in GTEx: {a.gene}", file=sys.stderr)
            sys.exit(2)
        gid = hits[0]["gencodeId"]
    res = _get("https://gtexportal.org/api/v2/association/singleTissueEqtl",
               {"gencodeId": gid, "datasetId": a.dataset,
                "tissueSiteDetailId": a.tissue, "itemsPerPage": a.n})
    _out([{"variant": d.get("variantId"), "snp": d.get("snpId"),
           "tissue": d.get("tissueSiteDetailId"), "nes": d.get("nes"), "p": d.get("pValue")}
          for d in (res or {}).get("data", [])])


def cmd_finngen(a):
    """FinnGen: phenome-wide scan (PheWAS) of a variant in the Finnish biobank."""
    base = f"https://r{a.release}.finngen.fi/api"
    if re.fullmatch(r"\w+-\d+-[ACGT]+-[ACGT]+", a.query):
        res = _get(f"{base}/variant/{a.query}")
        phenos = sorted((res or {}).get("results", []) or (res or {}).get("phenos", []),
                        key=lambda x: x.get("pval") if x.get("pval") is not None else 1)[: a.n]
        _out([{"pheno": p.get("phenocode"), "name": p.get("phenostring"), "p": p.get("pval"),
               "beta": p.get("beta"), "cases": p.get("num_cases")} for p in phenos])
    else:
        _out(_get(f"{base}/autocomplete", {"query": a.query}))


def cmd_pubchem_similar(a):
    """PubChem: 2-D similarity search (Tanimoto >= threshold) from a SMILES or CID."""
    ns = "cid" if a.query.isdigit() else "smiles"
    props = ("MolecularFormula,MolecularWeight,CanonicalSMILES,InChIKey,IUPACName,XLogP,TPSA")
    res = _ncbi(f"{PUG}/compound/fastsimilarity_2d/{ns}/"
               f"{urllib.parse.quote(a.query, safe='')}/property/{props}/JSON",
               {"Threshold": a.threshold, "MaxRecords": a.n})
    _out((res or {}).get("PropertyTable", {}).get("Properties", []))


def cmd_drug(a):
    """Open Targets: a drug's mechanisms, targets and indications by phase."""
    s = _gql(OT, 'query($q:String!){search(queryString:$q,entityNames:["drug"],'
                 'page:{index:0,size:1}){hits{id name}}}', {"q": a.drug})
    hits = ((s or {}).get("search") or {}).get("hits") or []
    if not hits:
        print(f"drug not found in Open Targets: {a.drug}", file=sys.stderr)
        sys.exit(2)
    q = """query($id:String!){ drug(chemblId:$id){ id name drugType maximumClinicalStage
             description
             mechanismsOfAction{ rows{ mechanismOfAction actionType targets{ approvedSymbol } } }
             indications{ count rows{ maxClinicalStage disease{ id name } } } } }"""
    _out(_gql(OT, q, {"id": hits[0]["id"]}))


# ================================================= funding-acknowledgement search
NSFC_AGENCY = "National Natural Science Foundation of China"

# NSFC grant numbers start with a two-digit department code.
NSFC_DEPT = {
    "11": "数理科学部 (Mathematics & Physics, A)", "12": "数理科学部 (Mathematics & Physics, A)",
    "21": "化学科学部 (Chemistry, B)", "22": "化学科学部 (Chemistry, B)",
    "31": "生命科学部 (Life Sciences, C)", "32": "生命科学部 (Life Sciences, C)",
    "41": "地球科学部 (Earth Sciences, D)", "42": "地球科学部 (Earth Sciences, D)",
    "51": "工程与材料科学部 (Engineering & Materials, E)",
    "52": "工程与材料科学部 (Engineering & Materials, E)",
    "61": "信息科学部 (Information Sciences, F)", "62": "信息科学部 (Information Sciences, F)",
    "71": "管理科学部 (Management, G)", "72": "管理科学部 (Management, G)",
    "81": "医学科学部 (Health Sciences, H)", "82": "医学科学部 (Health Sciences, H)",
    "91": "交叉学科/重大研究计划 (Major Research Plan)",
    "92": "交叉科学部 (Interdisciplinary)",
}


def _split_grant_ids(raw):
    """One grantId field may hold several numbers: '82470499, 82270457'."""
    return [g for g in re.split(r"[,;/\s]+", str(raw or "")) if re.fullmatch(r"[A-Za-z]?\d{5,10}", g)]


def cmd_nsfc(a):
    """NSFC-funded papers and grant numbers, via funding acknowledgements in Europe PMC."""
    agency = a.agency or NSFC_AGENCY
    if a.grant:
        q = f'GRANT_ID:"{a.grant}"'
    else:
        q = f'GRANT_AGENCY:"{agency}"'
        if a.query:
            q += f" AND ({a.query})"
    if a.since:
        q += f" AND FIRST_PDATE:[{a.since}-01-01 TO {a.until or 3000}-12-31]"
    res = _get(f"{EPMC}/search", {"query": q, "format": "json", "resultType": "core",
                                  "pageSize": min(a.n, 100), "sort": a.sort})
    res = res or {}
    papers, grants = [], {}
    for r in res.get("resultList", {}).get("result", []):
        gl = (r.get("grantsList") or {}).get("grant") or []
        if isinstance(gl, dict):
            gl = [gl]
        mine = [g for g in gl if agency.lower() in (g.get("agency") or "").lower()]
        paper_gids = []
        for g in mine:
            for gid in _split_grant_ids(g.get("grantId")):
                paper_gids.append(gid)
                e = grants.setdefault(gid, {"grant_id": gid,
                                            "department": NSFC_DEPT.get(gid.lstrip("U")[:2]),
                                            "papers": 0, "example_pmid": r.get("pmid")})
                e["papers"] += 1
        papers.append({"title": r.get("title"), "year": r.get("pubYear"),
                       "journal": ((r.get("journalInfo") or {}).get("journal") or {}).get("title")
                                  or r.get("journalTitle"),
                       "pmid": r.get("pmid"), "doi": r.get("doi"),
                       "authors": r.get("authorString"),
                       "cited_by": r.get("citedByCount"),
                       "grant_ids": sorted(set(paper_gids)),
                       "all_funders": sorted({g.get("agency") for g in gl if g.get("agency")}),
                       "abstract": r.get("abstract") if a.abstracts else None})
    if not a.abstracts:
        for pp in papers:
            pp.pop("abstract", None)
    if a.grant:
        grants = {k: v for k, v in grants.items() if k == a.grant} or grants
    _out({"agency": agency, "query": q, "hit_count": res.get("hitCount"),
          "grants_seen": sorted(grants.values(), key=lambda g: -g["papers"]),
          "papers": papers,
          "note": ("Funding acknowledgements indexed by Europe PMC, not the NSFC portal. "
                   "Coverage is limited to papers whose publisher deposited funding data. "
                   "For the official record search https://kd.nsfc.cn/ by hand.")})


# ============================================ article identifiers and matching
def cmd_idconvert(a):
    """Convert between PMID, PMCID, DOI and NIHMS id (NCBI ID Converter)."""
    res = _ncbi("https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/",
                {"ids": ",".join(_ids(a.ids)), "format": "json", "versions": "no"})
    _out((res or {}).get("records", res))


def cmd_related(a):
    """Articles NCBI computes as related to this PMID."""
    kind, val = _resolve_id(a.id)
    if kind != "pmid":
        rec = _epmc_lookup(kind, val)
        val = (rec or {}).get("pmid")
        if not val:
            print("need a record with a PMID", file=sys.stderr)
            sys.exit(2)
    res = _ncbi(f"{EUTILS}/elink.fcgi",
                {"dbfrom": "pubmed", "db": "pubmed", "id": val,
                 "linkname": "pubmed_pubmed", "retmode": "json"})
    links = []
    for ls in ((res or {}).get("linksets") or []):
        for db in ls.get("linksetdbs", []):
            links += db.get("links", [])
    links = [l for l in links if str(l) != str(val)][: a.n]
    if not links:
        _out([])
        return
    summ = (_ncbi(f"{EUTILS}/esummary.fcgi",
                  {"db": "pubmed", "id": ",".join(map(str, links)), "retmode": "json"})
            or {}).get("result", {})
    _out([{"pmid": i, "title": summ[str(i)].get("title"),
           "journal": summ[str(i)].get("fulljournalname"),
           "year": (summ[str(i)].get("pubdate") or "")[:4]}
          for i in links if str(i) in summ])


def cmd_lookup(a):
    """Find a paper from a free-text citation string (NCBI citation matcher)."""
    res = _ncbi("https://pubmed.ncbi.nlm.nih.gov/api/citmatch/",
                {"method": "heuristic", "raw-text": a.citation})
    hits = (((res or {}).get("result") or {}).get("uids")) or []
    out = []
    for h in hits[: a.n]:
        pmid = h.get("pubmed")
        rec = _epmc_lookup("pmid", pmid) if pmid else None
        out.append({"pmid": pmid, "score": h.get("score"),
                    "resolved_title": (rec or {}).get("title"),
                    "year": (rec or {}).get("year"), "doi": (rec or {}).get("doi")})
    _out({"citation": a.citation, "matches": out})


def cmd_published(a):
    """Has this preprint been published in a journal? (bioRxiv/medRxiv publisher link)"""
    res = _get(f"https://api.biorxiv.org/details/{a.server}/{a.doi}")
    pub = _get(f"https://api.biorxiv.org/pubs/{a.server}/{a.doi}")
    coll = (pub or {}).get("collection") or []
    _out({"preprint_doi": a.doi,
          "preprint": ((res or {}).get("collection") or [{}])[-1],
          "published": coll[0] if coll else None,
          "is_published": bool(coll)})


# ============================================== clinical trial analysis extras
def _trial_studies(params, n):
    res = _get("https://clinicaltrials.gov/api/v2/studies",
               dict(params, pageSize=min(n, 100), format="json"))
    return (res or {}).get("studies", [])


def cmd_endpoints(a):
    """Compare primary and secondary endpoints across trials of a condition."""
    studies = _trial_studies({"query.cond": a.condition, "query.intr": a.intervention,
                              "filter.overallStatus": a.status}, a.n)
    rows, tally = [], {}
    for s in studies:
        p = s.get("protocolSection", {})
        om = p.get("outcomesModule", {})
        prim = [o.get("measure") for o in om.get("primaryOutcomes", [])]
        for m in prim:
            if m:
                tally[m.strip().lower()] = tally.get(m.strip().lower(), 0) + 1
        rows.append({"nct": p.get("identificationModule", {}).get("nctId"),
                     "phase": p.get("designModule", {}).get("phases"),
                     "enrollment": (p.get("designModule", {}).get("enrollmentInfo") or {}).get("count"),
                     "status": p.get("statusModule", {}).get("overallStatus"),
                     "primary": prim,
                     "primary_timeframes": [o.get("timeFrame") for o in om.get("primaryOutcomes", [])],
                     "secondary": [o.get("measure") for o in om.get("secondaryOutcomes", [])][:8]})
    _out({"condition": a.condition, "trials": len(rows),
          "most_common_primary_endpoints": sorted(tally.items(), key=lambda kv: -kv[1])[:20],
          "studies": rows})


def cmd_investigators(a):
    """Principal investigators and sites running trials for a condition."""
    studies = _trial_studies({"query.cond": a.condition, "query.locn": a.location,
                              "filter.overallStatus": a.status or "RECRUITING"}, a.n)
    people, sites = {}, {}
    for s in studies:
        p = s.get("protocolSection", {})
        nct = p.get("identificationModule", {}).get("nctId")
        for o in (p.get("contactsLocationsModule", {}) or {}).get("overallOfficials", []) or []:
            k = o.get("name")
            if k:
                e = people.setdefault(k, {"name": k, "affiliation": o.get("affiliation"),
                                          "role": o.get("role"), "trials": []})
                e["trials"].append(nct)
        for loc in (p.get("contactsLocationsModule", {}) or {}).get("locations", []) or []:
            k = loc.get("facility")
            if k:
                e = sites.setdefault(k, {"facility": k, "city": loc.get("city"),
                                         "country": loc.get("country"), "trials": []})
                e["trials"].append(nct)
    _out({"condition": a.condition,
          "investigators": sorted(people.values(), key=lambda x: -len(x["trials"]))[: a.n],
          "sites": sorted(sites.values(), key=lambda x: -len(x["trials"]))[: a.n]})


def cmd_eligibility(a):
    """Trials a patient profile might fit (eligibility text is still read by a human)."""
    params = {"query.cond": a.condition, "filter.overallStatus": a.status or "RECRUITING"}
    if a.location:
        params["query.locn"] = a.location
    out = []
    for s in _trial_studies(params, a.n):
        p = s.get("protocolSection", {})
        el = p.get("eligibilityModule", {})
        out.append({"nct": p.get("identificationModule", {}).get("nctId"),
                    "title": p.get("identificationModule", {}).get("briefTitle"),
                    "sex": el.get("sex"), "min_age": el.get("minimumAge"),
                    "max_age": el.get("maximumAge"),
                    "healthy_volunteers": el.get("healthyVolunteers"),
                    "criteria": (el.get("eligibilityCriteria") or "")[:1500]})
    _out({"note": "Screening is a clinician's judgement; this only surfaces the criteria text.",
          "trials": out})


# ========================================================== FDA safety records
def _openfda(path, search, n, extra=None):
    return _get(f"https://api.fda.gov/{path}.json",
                dict(extra or {}, search=search, limit=n))


def cmd_faers(a):
    """FDA adverse event reports (FAERS) for a drug."""
    if a.count:
        res = _openfda("drug/event", f'patient.drug.medicinalproduct:"{a.drug}"', 0,
                       {"count": "patient.reaction.reactionmeddrapt.exact"})
        _out({"drug": a.drug, "top_reactions": (res or {}).get("results", [])[: a.n],
              "note": "Spontaneous reports: counts are not incidence and imply no causation."})
        return
    res = _openfda("drug/event", f'patient.drug.medicinalproduct:"{a.drug}"', a.n)
    _out([{"report_id": r.get("safetyreportid"), "received": r.get("receivedate"),
           "serious": r.get("serious"), "outcome": r.get("seriousnessdeath"),
           "reactions": [x.get("reactionmeddrapt") for x in r.get("patient", {}).get("reaction", [])]}
          for r in (res or {}).get("results", [])])


def cmd_recalls(a):
    """FDA enforcement reports (recalls) for a drug, device or food."""
    res = _openfda(f"{a.kind}/enforcement", f'product_description:"{a.query}"', a.n)
    _out([{"date": r.get("recall_initiation_date"), "classification": r.get("classification"),
           "status": r.get("status"), "reason": r.get("reason_for_recall"),
           "firm": r.get("recalling_firm"), "product": (r.get("product_description") or "")[:200]}
          for r in (res or {}).get("results", [])])


def cmd_device(a):
    """FDA device records: 510(k) clearances, PMA approvals or MAUDE adverse events."""
    paths = {"510k": "device/510k", "pma": "device/pma", "maude": "device/event",
             "classification": "device/classification", "recall": "device/recall"}
    field = {"510k": "device_name", "pma": "trade_name", "maude": "device.brand_name",
             "classification": "device_name", "recall": "product_description"}[a.kind]
    res = _openfda(paths[a.kind], f'{field}:"{a.query}"', a.n)
    _out((res or {}).get("results", []))


def cmd_vaers(a):
    """Vaccine adverse event reports (openFDA mirror of VAERS-style data)."""
    res = _openfda("drug/event",
                   f'patient.drug.medicinalproduct:"{a.vaccine}" AND patient.drug.drugcharacterization:1',
                   a.n)
    _out({"vaccine": a.vaccine, "reports": len((res or {}).get("results", [])),
          "note": "Spontaneous reports; no causal inference. For VAERS proper use wonder.cdc.gov.",
          "results": (res or {}).get("results", [])})


def cmd_admet(a):
    """ChEMBL computed physicochemical / ADMET-relevant properties for a molecule."""
    res = _get("https://www.ebi.ac.uk/chembl/api/data/molecule/search.json",
               {"q": a.query, "limit": 1})
    mols = (res or {}).get("molecules", [])
    if not mols:
        print(f"not found in ChEMBL: {a.query}", file=sys.stderr)
        sys.exit(2)
    m = mols[0]
    _out({"chembl_id": m.get("molecule_chembl_id"), "name": m.get("pref_name"),
          "properties": m.get("molecule_properties"),
          "structures": {k: v for k, v in (m.get("molecule_structures") or {}).items()
                         if k in ("canonical_smiles", "standard_inchi_key")},
          "oral": m.get("oral"), "parenteral": m.get("parenteral"), "topical": m.get("topical"),
          "note": "Computed descriptors, not measured ADMET. Measured values: BindingDB, literature."})


# ==================================================================== main
def main(argv=None):
    p = argparse.ArgumentParser(prog="scitools", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"scitools {__version__}")
    p.add_argument("--log", default=os.environ.get("SCITOOLS_LOG") or None, metavar="FILE",
                   help="append a provenance record (JSON line) for this run; or set SCITOOLS_LOG")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def add(name, fn, **kw):
        s = sub.add_parser(name, help=(fn.__doc__ or "").split("\n")[0], **kw)
        s.set_defaults(f=fn)
        return s

    # literature
    s = add("search", cmd_search); s.add_argument("query")
    s.add_argument("-n", type=int, default=25); s.add_argument("--since"); s.add_argument("--until")
    s.add_argument("--sort", default=None, help="'CITED desc' | 'P_PDATE_D desc'")
    s.add_argument("--abstracts", action="store_true"); s.add_argument("--no-preprints", action="store_true")
    s.add_argument("--open-access", action="store_true"); s.add_argument("--reviews", action="store_true")
    s = add("paper", cmd_paper); s.add_argument("id")
    s = add("fulltext", cmd_fulltext); s.add_argument("id"); s.add_argument("--out")
    s.add_argument("--max-chars", type=int, default=20000)
    s = add("citations", cmd_citations); s.add_argument("id"); s.add_argument("-n", type=int, default=25)
    s = add("references", cmd_references); s.add_argument("id"); s.add_argument("-n", type=int, default=100)
    s = add("citecheck", cmd_citecheck); s.add_argument("file")
    s.add_argument("--strict", action="store_true", help="exit 3 if any reference is not OK")
    s = add("crossref", cmd_crossref); s.add_argument("query"); s.add_argument("--author")
    s.add_argument("--journal"); s.add_argument("--since", help="YYYY or YYYY-MM-DD")
    s.add_argument("--until"); s.add_argument("--type", help="e.g. journal-article")
    s.add_argument("-n", type=int, default=20)
    s = add("preprint", cmd_preprint); s.add_argument("--query"); s.add_argument("--doi")
    s.add_argument("--server", default="biorxiv", choices=["biorxiv", "medrxiv"])
    s.add_argument("--start", default="2024-01-01"); s.add_argument("--end", default="2024-12-31")
    s.add_argument("--category"); s.add_argument("-n", type=int, default=20)
    s = add("arxiv", cmd_arxiv); s.add_argument("query"); s.add_argument("-n", type=int, default=15)
    s.add_argument("--sort", default="relevance", choices=["relevance", "submittedDate", "lastUpdatedDate"])
    s = add("openalex", cmd_openalex); s.add_argument("query"); s.add_argument("--filter")
    s.add_argument("-n", type=int, default=20)

    # genes and proteins
    s = add("gene", cmd_gene); s.add_argument("query"); s.add_argument("--species", default="human")
    s.add_argument("-n", type=int, default=3)
    s = add("ensembl", cmd_ensembl); s.add_argument("symbol", nargs="?")
    s.add_argument("--species", default="homo_sapiens"); s.add_argument("--region")
    s.add_argument("--feature", default="gene"); s.add_argument("--transcripts", action="store_true")
    s.add_argument("--orthologues", action="store_true"); s.add_argument("--target")
    s = add("vep", cmd_vep); s.add_argument("--rsid"); s.add_argument("--region")
    s.add_argument("--allele"); s.add_argument("--species", default="homo_sapiens")
    s = add("seq", cmd_seq); s.add_argument("--id"); s.add_argument("--region")
    s.add_argument("--species", default="homo_sapiens")
    s.add_argument("--type", default="genomic", choices=["genomic", "cds", "cdna", "protein"])
    s.add_argument("--canonical", action="store_true", help="keep only the canonical transcript")
    s = add("protein", cmd_protein); s.add_argument("query"); s.add_argument("--taxon", default="9606")
    s.add_argument("-n", type=int, default=3); s.add_argument("--sequence", action="store_true")
    s.add_argument("--unreviewed", action="store_true")
    s = add("interpro", cmd_interpro); s.add_argument("accession"); s.add_argument("-n", type=int, default=20)
    s = add("go", cmd_go); s.add_argument("accession"); s.add_argument("-n", type=int, default=50)
    s.add_argument("--aspect", choices=["biological_process", "molecular_function", "cellular_component"])
    s = add("hpa", cmd_hpa); s.add_argument("gene"); s.add_argument("-n", type=int, default=3)
    s = add("ols", cmd_ols); s.add_argument("query"); s.add_argument("--ontology")
    s.add_argument("-n", type=int, default=10)
    s = add("antibody", cmd_antibody); s.add_argument("query"); s.add_argument("-n", type=int, default=10)

    # pathways
    s = add("pathways", cmd_pathways); s.add_argument("genes")
    s.add_argument("--species", default="Homo sapiens"); s.add_argument("-n", type=int, default=20)
    s = add("string", cmd_string); s.add_argument("genes"); s.add_argument("--taxon", default="9606")
    s.add_argument("--score", type=int, default=700)
    s = add("intact", cmd_intact); s.add_argument("query"); s.add_argument("-n", type=int, default=25)
    s = add("complex", cmd_complex); s.add_argument("query"); s.add_argument("-n", type=int, default=20)

    # datasets
    s = add("geo", cmd_geo); s.add_argument("query"); s.add_argument("-n", type=int, default=10)
    s = add("arrayexpress", cmd_arrayexpress); s.add_argument("query"); s.add_argument("-n", type=int, default=10)
    s = add("pride", cmd_pride); s.add_argument("query"); s.add_argument("-n", type=int, default=10)
    s = add("metabolights", cmd_metabolights); s.add_argument("--accession")
    s = add("mgnify", cmd_mgnify); s.add_argument("query"); s.add_argument("-n", type=int, default=10)
    s = add("gtex", cmd_gtex); s.add_argument("gene", nargs="?"); s.add_argument("--gencode-id")
    s.add_argument("-n", type=int, default=20)
    s = add("cellguide", cmd_cellguide); s.add_argument("query"); s.add_argument("-n", type=int, default=5)

    # human genetics
    s = add("gnomad", cmd_gnomad); s.add_argument("--gene"); s.add_argument("--variant")
    s.add_argument("--dataset", default="gnomad_r4")
    s = add("gwas", cmd_gwas); s.add_argument("--rsid"); s.add_argument("--gene")
    s.add_argument("-n", type=int, default=25)
    s = add("clingen", cmd_clingen); s.add_argument("gene", help="HGNC id, e.g. HGNC:11998")

    # cancer
    s = add("cbioportal", cmd_cbioportal); s.add_argument("--gene"); s.add_argument("--study", default="msk_impact_2017")
    s.add_argument("--list-studies", action="store_true"); s.add_argument("-n", type=int, default=50)
    s = add("civic", cmd_civic); s.add_argument("gene")

    # regulation
    s = add("jaspar", cmd_jaspar); s.add_argument("query", nargs="?"); s.add_argument("--matrix-id")
    s.add_argument("--collection", default="CORE"); s.add_argument("--tax-group")
    s.add_argument("-n", type=int, default=10)
    s = add("ucsc", cmd_ucsc); s.add_argument("--genome", default="hg38"); s.add_argument("--track")
    s.add_argument("--region"); s.add_argument("--list-tracks", action="store_true")
    s = add("rfam", cmd_rfam); s.add_argument("query", nargs="?"); s.add_argument("--accession")

    # structures
    s = add("pdb", cmd_pdb); s.add_argument("query"); s.add_argument("-n", type=int, default=5)
    s = add("alphafold", cmd_alphafold); s.add_argument("accession")
    s = add("emdb", cmd_emdb); s.add_argument("query"); s.add_argument("-n", type=int, default=10)

    # chemistry
    s = add("pubchem", cmd_pubchem); s.add_argument("query")
    s.add_argument("--namespace", default="name", choices=["name", "cid", "smiles", "inchikey"])
    s.add_argument("--synonyms", action="store_true")
    s = add("chebi", cmd_chebi); s.add_argument("query"); s.add_argument("-n", type=int, default=10)
    s = add("bindingdb", cmd_bindingdb); s.add_argument("accession")
    s = add("rhea", cmd_rhea); s.add_argument("query"); s.add_argument("-n", type=int, default=20)
    s = add("chembl", cmd_chembl); s.add_argument("query"); s.add_argument("-n", type=int, default=3)
    s = add("bioactivity", cmd_bioactivity); s.add_argument("--target"); s.add_argument("--molecule")
    s.add_argument("--type", help="IC50, Ki, Kd, EC50"); s.add_argument("-n", type=int, default=25)

    # drugs and clinical
    s = add("opentargets", cmd_opentargets); s.add_argument("--disease", help="EFO id, e.g. EFO_0000768")
    s.add_argument("--target", help="Ensembl gene id"); s.add_argument("--search")
    s.add_argument("-n", type=int, default=25)
    s = add("drugsatfda", cmd_drugsatfda); s.add_argument("drug"); s.add_argument("-n", type=int, default=5)
    s = add("druglabel", cmd_druglabel); s.add_argument("drug")
    s = add("trials", cmd_trials); s.add_argument("--condition"); s.add_argument("--intervention")
    s.add_argument("--term"); s.add_argument("--sponsor"); s.add_argument("--location")
    s.add_argument("--status"); s.add_argument("-n", type=int, default=20)
    s = add("trial", cmd_trial); s.add_argument("nct")

    # funding
    s = add("grants", cmd_grants); s.add_argument("query", nargs="?"); s.add_argument("--agency")
    s.add_argument("--number"); s.add_argument("--status", default="posted|forecasted")
    s.add_argument("-n", type=int, default=25)
    s = add("reporter", cmd_reporter); s.add_argument("query", nargs="?"); s.add_argument("--pi")
    s.add_argument("--year"); s.add_argument("-n", type=int, default=25)

    s = add("unibind", cmd_unibind); s.add_argument("tf"); s.add_argument("-n", type=int, default=20)
    s = add("gtex-eqtl", cmd_gtex_eqtl); s.add_argument("gene", nargs="?")
    s.add_argument("--gencode-id"); s.add_argument("--tissue")
    s.add_argument("--dataset", default="gtex_v8"); s.add_argument("-n", type=int, default=25)
    s = add("finngen", cmd_finngen); s.add_argument("query")
    s.add_argument("--release", default="12"); s.add_argument("-n", type=int, default=25)
    s = add("pubchem-similar", cmd_pubchem_similar); s.add_argument("query")
    s.add_argument("--threshold", type=int, default=90); s.add_argument("-n", type=int, default=20)
    s = add("drug", cmd_drug); s.add_argument("drug")

    # funding acknowledgements (NSFC and other agencies)
    s = add("nsfc", cmd_nsfc); s.add_argument("--query"); s.add_argument("--grant")
    s.add_argument("--agency", help="default: National Natural Science Foundation of China")
    s.add_argument("--since"); s.add_argument("--until"); s.add_argument("--sort")
    s.add_argument("--abstracts", action="store_true"); s.add_argument("-n", type=int, default=50)

    # identifiers and citation matching
    s = add("idconvert", cmd_idconvert); s.add_argument("ids", help="comma separated PMIDs/PMCIDs/DOIs")
    s = add("related", cmd_related); s.add_argument("id"); s.add_argument("-n", type=int, default=20)
    s = add("lookup", cmd_lookup); s.add_argument("citation"); s.add_argument("-n", type=int, default=5)
    s = add("published", cmd_published); s.add_argument("doi")
    s.add_argument("--server", default="biorxiv", choices=["biorxiv", "medrxiv"])

    # trial analysis
    s = add("endpoints", cmd_endpoints); s.add_argument("condition")
    s.add_argument("--intervention"); s.add_argument("--status"); s.add_argument("-n", type=int, default=50)
    s = add("investigators", cmd_investigators); s.add_argument("condition")
    s.add_argument("--location"); s.add_argument("--status"); s.add_argument("-n", type=int, default=30)
    s = add("eligibility", cmd_eligibility); s.add_argument("condition")
    s.add_argument("--location"); s.add_argument("--status"); s.add_argument("-n", type=int, default=20)

    # FDA safety
    s = add("faers", cmd_faers); s.add_argument("drug"); s.add_argument("--count", action="store_true")
    s.add_argument("-n", type=int, default=20)
    s = add("recalls", cmd_recalls); s.add_argument("query")
    s.add_argument("--kind", default="drug", choices=["drug", "device", "food"])
    s.add_argument("-n", type=int, default=20)
    s = add("device", cmd_device); s.add_argument("query")
    s.add_argument("--kind", default="510k", choices=["510k", "pma", "maude", "classification", "recall"])
    s.add_argument("-n", type=int, default=10)
    s = add("vaers", cmd_vaers); s.add_argument("vaccine"); s.add_argument("-n", type=int, default=10)
    s = add("admet", cmd_admet); s.add_argument("query")

    # util
    s = add("doctor", cmd_doctor); s.add_argument("--only", help="limit to a source or group")

    a = p.parse_args(argv)
    t0, code, err = time.time(), 0, None
    try:
        a.f(a)
    except BrokenPipeError:
        pass
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        raise
    except Exception as e:
        code, err = 1, f"{type(e).__name__}: {e}"[:300]
        print(f"error: {err}", file=sys.stderr)
        sys.exit(1)
    finally:
        if a.log:
            _write_log(a.log, argv if argv is not None else sys.argv[1:], a.cmd, code, err, t0)


def _write_log(path, argv, cmd, code, err, t0):
    """One JSON line per run: enough to say later exactly which query produced which output."""
    rec = {"time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)),
           "scitools": __version__, "python": sys.version.split()[0],
           "command": cmd, "argv": [x for x in argv if x != "--log" and x != path],
           "exit_code": code, "seconds": round(time.time() - t0, 2),
           "output_sha256": _RUN["sha256"], "output_bytes": _RUN["bytes"], "error": err}
    try:
        d = os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"warning: could not write log {path}: {e}", file=sys.stderr)


if __name__ == "__main__":
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except (AttributeError, ValueError):
        pass
    main()
