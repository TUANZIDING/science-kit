#!/usr/bin/env python3
"""scitools — one stdlib-only CLI for public science databases.

Used by the science-kit skills in both Claude Code and Codex. No third-party
packages needed: only Python 3.8+ and network access.

    python3 scitools.py <command> [args]      # run with -h for each command

Every command prints JSON to stdout (one object, or a list). Errors go to
stderr with a non-zero exit code, so an agent can tell "no hits" from "failed".
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "science-kit/0.1 (+https://github.com/TUANZIDING/science-kit)"
TIMEOUT = 30


# --------------------------------------------------------------------------- http
def _get(url: str, params: dict | None = None, *, accept: str = "application/json",
         data: bytes | None = None, ctype: str | None = None, raw: bool = False,
         retries: int = 3):
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(
            {k: v for k, v in params.items() if v is not None}, doseq=True)
    headers = {"User-Agent": UA, "Accept": accept}
    if ctype:
        headers["Content-Type"] = ctype
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                body = r.read().decode("utf-8", "replace")
            return body if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"request failed: {url} ({last})")


def _out(obj):
    json.dump(obj, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


# ------------------------------------------------------------------ literature
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"


def _epmc_row(r: dict) -> dict:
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
        "pub_types": (r.get("pubTypeList") or {}).get("pubType"),
        "retracted": _is_retracted_epmc(r),
        "abstract": r.get("abstractText"),
    }


def _is_retracted_epmc(r: dict) -> bool:
    pts = (r.get("pubTypeList") or {}).get("pubType") or []
    if isinstance(pts, str):
        pts = [pts]
    return any("retract" in p.lower() for p in pts) or "retracted" in (r.get("title") or "").lower()[:20]


def cmd_search(a):
    """Search the literature (Europe PMC: PubMed + PMC + preprints)."""
    q = a.query
    if a.since:
        q += f" AND FIRST_PDATE:[{a.since}-01-01 TO 3000-12-31]"
    if a.no_preprints:
        q += " NOT SRC:PPR"
    res = _get(f"{EPMC}/search", {"query": q, "format": "json", "resultType": "core",
                                  "pageSize": a.n, "sort": a.sort})
    rows = [_epmc_row(r) for r in (res or {}).get("resultList", {}).get("result", [])]
    if not a.abstracts:
        for r in rows:
            r.pop("abstract", None)
    _out({"query": q, "hit_count": (res or {}).get("hitCount"), "results": rows})


def _resolve_id(ident: str) -> tuple[str, str]:
    s = ident.strip()
    s = re.sub(r"^https?://(dx\.)?doi\.org/", "", s, flags=re.I)
    s = re.sub(r"^doi:\s*", "", s, flags=re.I)
    if re.fullmatch(r"\d{1,9}", s):
        return "pmid", s
    if re.fullmatch(r"PMC\d+", s, re.I):
        return "pmcid", s.upper()
    if s.startswith("10."):
        return "doi", s
    return "title", s


def _epmc_lookup(kind: str, val: str) -> dict | None:
    q = {"pmid": f"EXT_ID:{val} AND SRC:MED", "pmcid": f"PMCID:{val}",
         "doi": f'DOI:"{val}"', "title": f'TITLE:"{val}"'}[kind]
    res = _get(f"{EPMC}/search", {"query": q, "format": "json", "resultType": "core", "pageSize": 3})
    hits = (res or {}).get("resultList", {}).get("result", [])
    return _epmc_row(hits[0]) if hits else None


def _crossref(doi: str) -> dict | None:
    res = _get(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}")
    if not res:
        return None
    m = res["message"]
    updates = []
    for u in m.get("updated-by", []) or []:
        updates.append({"type": u.get("type"), "doi": u.get("DOI"),
                        "date": (u.get("updated") or {}).get("date-time")})
    for rel_type, rels in (m.get("relation") or {}).items():
        if "retract" in rel_type or "correct" in rel_type or "concern" in rel_type:
            for r in rels:
                updates.append({"type": rel_type, "doi": r.get("id")})
    return {
        "doi": m.get("DOI"),
        "title": (m.get("title") or [None])[0],
        "journal": (m.get("container-title") or [None])[0],
        "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
        "authors": "; ".join(f"{x.get('family','')} {x.get('given','')}".strip()
                             for x in (m.get("author") or [])[:8]),
        "type": m.get("type"),
        "publisher": m.get("publisher"),
        "cited_by": m.get("is-referenced-by-count"),
        "updates": updates,
        "retracted": any("retract" in (u.get("type") or "") for u in updates)
                     or (m.get("title") or [""])[0].lower().startswith("retract"),
    }


def cmd_paper(a):
    """Resolve one paper by DOI / PMID / PMCID / exact title."""
    kind, val = _resolve_id(a.id)
    rec = _epmc_lookup(kind, val)
    cr = None
    doi = val if kind == "doi" else (rec or {}).get("doi")
    if doi:
        cr = _crossref(doi)
    if not rec and not cr:
        print(f"not found: {a.id}", file=sys.stderr)
        sys.exit(2)
    _out({"input": a.id, "europepmc": rec, "crossref": cr,
          "retracted": bool((rec or {}).get("retracted") or (cr or {}).get("retracted"))})


def cmd_fulltext(a):
    """Open-access full text (JATS XML → plain text) from Europe PMC, by PMCID."""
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
    xml = ("# " + (title.group(1) if title else val) + "\n\n"
           + (abstract.group(1) if abstract else "") + "\n" + (body.group(1) if body else xml))
    text = re.sub(r"<(title|sec-title)>", "\n\n## ", xml)
    text = re.sub(r"</p>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        _out({"pmcid": val, "saved": a.out, "chars": len(text)})
    else:
        sys.stdout.write(text[: a.max_chars])


def cmd_citecheck(a):
    """Check every reference in a file: one per line (DOI, PMID, PMCID or title)."""
    with open(a.file, encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    rows = []
    for line in lines:
        doi_m = re.search(r"10\.\d{4,9}/[^\s\"<>]+", line)
        pmid_m = re.search(r"PMID:?\s*(\d{5,9})", line, re.I)
        ident = (doi_m.group(0).rstrip(".,;)") if doi_m else
                 pmid_m.group(1) if pmid_m else line)
        kind, val = _resolve_id(ident)
        try:
            rec = _epmc_lookup(kind, val)
            cr = _crossref(val if kind == "doi" else (rec or {}).get("doi") or "") if (kind == "doi" or (rec or {}).get("doi")) else None
        except Exception as e:  # keep going; report the failure for this line
            rows.append({"input": line, "status": "ERROR", "detail": str(e)})
            continue
        best = rec or cr
        status = "NOT_FOUND" if not best else "OK"
        if best and ((rec or {}).get("retracted") or (cr or {}).get("retracted")):
            status = "RETRACTED"
        elif cr and cr.get("updates"):
            status = "HAS_UPDATES"
        rows.append({"input": line, "status": status,
                     "resolved_title": (best or {}).get("title"),
                     "year": (best or {}).get("year"),
                     "journal": (best or {}).get("journal"),
                     "doi": (cr or rec or {}).get("doi"),
                     "pmid": (rec or {}).get("pmid"),
                     "updates": (cr or {}).get("updates")})
        time.sleep(0.2)
    _out(rows)


def cmd_citations(a):
    """Papers that cite a given PMID (Europe PMC citation graph)."""
    kind, val = _resolve_id(a.id)
    if kind != "pmid":
        rec = _epmc_lookup(kind, val)
        val = (rec or {}).get("pmid")
        if not val:
            print("need a record with a PMID", file=sys.stderr)
            sys.exit(2)
    res = _get(f"{EPMC}/MED/{val}/citations", {"format": "json", "pageSize": a.n})
    _out(res)


# --------------------------------------------------------------- genes/proteins
def cmd_gene(a):
    """Gene symbol/alias/ID → identifiers, summary, location (MyGene.info)."""
    res = _get("https://mygene.info/v3/query", {
        "q": a.query, "species": a.species, "size": a.n,
        "fields": "symbol,name,alias,entrezgene,ensembl.gene,uniprot.Swiss-Prot,"
                  "genomic_pos,type_of_gene,summary,go.BP.term"})
    hits = (res or {}).get("hits", [])
    for h in hits:
        if "go" in h:
            bp = h["go"].get("BP", [])
            bp = bp if isinstance(bp, list) else [bp]
            h["go_bp"] = sorted({x.get("term") for x in bp if x.get("term")})[:15]
            del h["go"]
    _out(hits)


def cmd_protein(a):
    """UniProt entry or search: function, domains, location, sequence length."""
    q = a.query
    if re.fullmatch(r"[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9]([A-Z][A-Z0-9]{2}[0-9]){1,2}", q):
        hits = [_get(f"https://rest.uniprot.org/uniprotkb/{q}.json")]
    else:
        res = _get("https://rest.uniprot.org/uniprotkb/search", {
            "query": f"({q}) AND organism_id:{a.taxon} AND reviewed:true", "size": a.n,
            "format": "json"})
        hits = (res or {}).get("results", [])
    out = []
    for e in hits:
        if not e:
            continue
        comments = {c.get("commentType"): c for c in e.get("comments", [])}
        fn = comments.get("FUNCTION", {}).get("texts", [{}])
        loc = comments.get("SUBCELLULAR LOCATION", {}).get("subcellularLocations", [])
        out.append({
            "accession": e.get("primaryAccession"),
            "id": e.get("uniProtkbId"),
            "gene": ((e.get("genes") or [{}])[0].get("geneName") or {}).get("value"),
            "protein": ((e.get("proteinDescription") or {}).get("recommendedName") or {})
                       .get("fullName", {}).get("value"),
            "organism": (e.get("organism") or {}).get("scientificName"),
            "length": (e.get("sequence") or {}).get("length"),
            "function": fn[0].get("value") if fn else None,
            "subcellular": [l.get("location", {}).get("value") for l in loc][:8],
            "domains": sorted({f.get("description") for f in e.get("features", [])
                               if f.get("type") in ("Domain", "Region") and f.get("description")})[:15],
        })
    _out(out)


def cmd_pathways(a):
    """Reactome over-representation for a gene list (comma/space separated)."""
    genes = [g for g in re.split(r"[,\s]+", a.genes) if g]
    res = _get("https://reactome.org/AnalysisService/identifiers/projection",
               {"pageSize": a.n, "page": 1, "species": a.species},
               data="\n".join(genes).encode(), ctype="text/plain")
    rows = [{"stId": p["stId"], "name": p["name"],
             "found": p["entities"]["found"], "total": p["entities"]["total"],
             "p": p["entities"]["pValue"], "fdr": p["entities"]["fdr"]}
            for p in (res or {}).get("pathways", [])]
    _out({"genes": genes, "not_found": (res or {}).get("identifiersNotFound"), "pathways": rows})


def cmd_string(a):
    """STRING functional network edges for a gene list."""
    genes = [g for g in re.split(r"[,\s]+", a.genes) if g]
    res = _get("https://string-db.org/api/json/network", {
        "identifiers": "\r".join(genes), "species": a.taxon,
        "required_score": a.score, "caller_identity": "science-kit"})
    _out([{"a": r["preferredName_A"], "b": r["preferredName_B"], "score": r["score"]}
          for r in (res or [])])


# ------------------------------------------------------------ clinical / drugs
def cmd_trials(a):
    """ClinicalTrials.gov v2 search."""
    res = _get("https://clinicaltrials.gov/api/v2/studies", {
        "query.cond": a.condition, "query.intr": a.intervention, "query.term": a.term,
        "filter.overallStatus": a.status, "pageSize": a.n, "format": "json"})
    out = []
    for s in (res or {}).get("studies", []):
        p = s.get("protocolSection", {})
        idm, st, de = p.get("identificationModule", {}), p.get("statusModule", {}), p.get("designModule", {})
        out.append({"nct": idm.get("nctId"), "title": idm.get("briefTitle"),
                    "status": st.get("overallStatus"),
                    "start": (st.get("startDateStruct") or {}).get("date"),
                    "phase": de.get("phases"), "enrollment": (de.get("enrollmentInfo") or {}).get("count"),
                    "conditions": p.get("conditionsModule", {}).get("conditions"),
                    "interventions": [i.get("name") for i in p.get("armsInterventionsModule", {}).get("interventions", [])]})
    _out(out)


def cmd_druglabel(a):
    """openFDA drug label sections for a drug name."""
    res = _get("https://api.fda.gov/drug/label.json", {
        "search": f'openfda.generic_name:"{a.drug}" OR openfda.brand_name:"{a.drug}"', "limit": 1})
    if not res or not res.get("results"):
        print("no label found", file=sys.stderr)
        sys.exit(2)
    r = res["results"][0]
    keys = ["boxed_warning", "indications_and_usage", "dosage_and_administration",
            "contraindications", "warnings_and_cautions", "drug_interactions", "mechanism_of_action"]
    _out({"brand": r.get("openfda", {}).get("brand_name"), "generic": r.get("openfda", {}).get("generic_name"),
          "effective_time": r.get("effective_time"),
          **{k: (r.get(k) or [None])[0] for k in keys}})


def cmd_chembl(a):
    """ChEMBL: molecule search with mechanisms of action."""
    res = _get("https://www.ebi.ac.uk/chembl/api/data/molecule/search.json", {"q": a.query, "limit": a.n})
    out = []
    for m in (res or {}).get("molecules", []):
        cid = m.get("molecule_chembl_id")
        mech = _get("https://www.ebi.ac.uk/chembl/api/data/mechanism.json", {"molecule_chembl_id": cid}) or {}
        out.append({"chembl_id": cid, "name": m.get("pref_name"), "max_phase": m.get("max_phase"),
                    "type": m.get("molecule_type"),
                    "mechanisms": [{"action": x.get("action_type"), "moa": x.get("mechanism_of_action"),
                                    "target": x.get("target_chembl_id")} for x in mech.get("mechanisms", [])]})
    _out(out)


# ----------------------------------------------------------------- datasets
def cmd_geo(a):
    """GEO DataSets/Series search (NCBI E-utilities)."""
    eu = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    ids = (_get(f"{eu}/esearch.fcgi", {"db": "gds", "term": a.query, "retmax": a.n, "retmode": "json"})
           or {}).get("esearchresult", {}).get("idlist", [])
    if not ids:
        _out([])
        return
    summ = _get(f"{eu}/esummary.fcgi", {"db": "gds", "id": ",".join(ids), "retmode": "json"}) or {}
    res = summ.get("result", {})
    _out([{"accession": res[i].get("accession"), "title": res[i].get("title"),
           "type": res[i].get("gdstype"), "taxon": res[i].get("taxon"),
           "n_samples": res[i].get("n_samples"), "platform": res[i].get("gpl"),
           "pubmed": res[i].get("pubmedids"), "summary": (res[i].get("summary") or "")[:400]}
          for i in ids if i in res])


def cmd_pdb(a):
    """RCSB PDB full-text search → entry IDs with method/resolution."""
    body = json.dumps({"query": {"type": "terminal", "service": "full_text",
                                 "parameters": {"value": a.query}},
                       "return_type": "entry", "request_options": {"paginate": {"start": 0, "rows": a.n}}}).encode()
    res = _get("https://search.rcsb.org/rcsbsearch/v2/query", data=body, ctype="application/json") or {}
    out = []
    for hit in res.get("result_set", []):
        e = _get(f"https://data.rcsb.org/rest/v1/core/entry/{hit['identifier']}") or {}
        out.append({"pdb": hit["identifier"], "title": (e.get("struct") or {}).get("title"),
                    "method": (e.get("exptl") or [{}])[0].get("method"),
                    "resolution": ((e.get("rcsb_entry_info") or {}).get("resolution_combined") or [None])[0]})
    _out(out)


# ---------------------------------------------------------------------- main
def main(argv=None):
    p = argparse.ArgumentParser(prog="scitools", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help=cmd_search.__doc__); s.add_argument("query")
    s.add_argument("-n", type=int, default=20); s.add_argument("--since", help="year, e.g. 2020")
    s.add_argument("--sort", default=None, help="default relevance; or 'CITED desc' | 'P_PDATE_D desc'")
    s.add_argument("--abstracts", action="store_true"); s.add_argument("--no-preprints", action="store_true")
    s.set_defaults(f=cmd_search)

    s = sub.add_parser("paper", help=cmd_paper.__doc__); s.add_argument("id"); s.set_defaults(f=cmd_paper)
    s = sub.add_parser("fulltext", help=cmd_fulltext.__doc__); s.add_argument("id")
    s.add_argument("--out"); s.add_argument("--max-chars", type=int, default=20000); s.set_defaults(f=cmd_fulltext)
    s = sub.add_parser("citecheck", help=cmd_citecheck.__doc__); s.add_argument("file"); s.set_defaults(f=cmd_citecheck)
    s = sub.add_parser("citations", help=cmd_citations.__doc__); s.add_argument("id")
    s.add_argument("-n", type=int, default=25); s.set_defaults(f=cmd_citations)

    s = sub.add_parser("gene", help=cmd_gene.__doc__); s.add_argument("query")
    s.add_argument("--species", default="human"); s.add_argument("-n", type=int, default=3); s.set_defaults(f=cmd_gene)
    s = sub.add_parser("protein", help=cmd_protein.__doc__); s.add_argument("query")
    s.add_argument("--taxon", default="9606"); s.add_argument("-n", type=int, default=3); s.set_defaults(f=cmd_protein)
    s = sub.add_parser("pathways", help=cmd_pathways.__doc__); s.add_argument("genes")
    s.add_argument("--species", default="Homo sapiens"); s.add_argument("-n", type=int, default=20); s.set_defaults(f=cmd_pathways)
    s = sub.add_parser("string", help=cmd_string.__doc__); s.add_argument("genes")
    s.add_argument("--taxon", default="9606"); s.add_argument("--score", type=int, default=700); s.set_defaults(f=cmd_string)

    s = sub.add_parser("trials", help=cmd_trials.__doc__)
    s.add_argument("--condition"); s.add_argument("--intervention"); s.add_argument("--term")
    s.add_argument("--status", help="e.g. RECRUITING,COMPLETED"); s.add_argument("-n", type=int, default=20)
    s.set_defaults(f=cmd_trials)
    s = sub.add_parser("druglabel", help=cmd_druglabel.__doc__); s.add_argument("drug"); s.set_defaults(f=cmd_druglabel)
    s = sub.add_parser("chembl", help=cmd_chembl.__doc__); s.add_argument("query")
    s.add_argument("-n", type=int, default=3); s.set_defaults(f=cmd_chembl)

    s = sub.add_parser("geo", help=cmd_geo.__doc__); s.add_argument("query")
    s.add_argument("-n", type=int, default=10); s.set_defaults(f=cmd_geo)
    s = sub.add_parser("pdb", help=cmd_pdb.__doc__); s.add_argument("query")
    s.add_argument("-n", type=int, default=5); s.set_defaults(f=cmd_pdb)

    a = p.parse_args(argv)
    try:
        a.f(a)
    except Exception as e:  # noqa: BLE001
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # quiet when piped into head
    except (AttributeError, ValueError):
        pass  # Windows
    main()
