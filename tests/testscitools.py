"""Offline unit tests for scitools.py: no network is touched."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import load_scitools  # noqa: E402

st = load_scitools()


def run(argv):
    """Run scitools.main(argv); return (exit_code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with redirect_stdout(out), redirect_stderr(err):
        try:
            st.main(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    return code, out.getvalue(), err.getvalue()


class Identifiers(unittest.TestCase):
    def test_doi_with_parentheses(self):
        self.assertEqual(st._find_dois("see doi:10.1016/S0140-6736(97)11096-0."),
                         ["10.1016/S0140-6736(97)11096-0"])

    def test_doi_in_parenthetical(self):
        self.assertEqual(st._find_dois("(doi 10.1038/nature12373)"), ["10.1038/nature12373"])

    def test_resolve_id(self):
        self.assertEqual(st._resolve_id("https://doi.org/10.1038/nature12373"), ("doi", "10.1038/nature12373"))
        self.assertEqual(st._resolve_id("PMID: 9500320"), ("pmid", "9500320"))
        self.assertEqual(st._resolve_id("pmc123456"), ("pmcid", "PMC123456"))
        self.assertEqual(st._resolve_id("Some title"), ("title", "Some title"))


class ProxyRedaction(unittest.TestCase):
    def test_credentials_hidden(self):
        r = st._redact_proxy("http://alice:s3cret-token@proxy.example.org:8080")
        self.assertNotIn("alice", r)
        self.assertNotIn("s3cret", r)
        self.assertIn("proxy.example.org:8080", r)
        self.assertIn("credentials hidden", r)

    def test_plain_and_empty(self):
        self.assertEqual(st._redact_proxy("http://proxy:3128"), "http://proxy:3128")
        self.assertIsNone(st._redact_proxy(None))
        self.assertIsNone(st._redact_proxy(""))

    def test_doctor_never_prints_secret(self):
        old = os.environ.get("HTTPS_PROXY")
        os.environ["HTTPS_PROXY"] = "http://bob:topsecret@10.0.0.1:9000"
        try:
            code, out, _ = run(["doctor", "--only", "no-such-source"])
        finally:
            if old is None:
                os.environ.pop("HTTPS_PROXY", None)
            else:
                os.environ["HTTPS_PROXY"] = old
        self.assertEqual(code, 0)
        self.assertNotIn("topsecret", out)
        self.assertNotIn("bob", out)


class ClaimParsing(unittest.TestCase):
    def test_vancouver(self):
        c = st._claimed("Zhou P, Yang XL, et al. A pneumonia outbreak. Nature. 2020;579:270. doi:10.1038/s41586-020-2012-7")
        self.assertEqual((c["surname"], c["year"]), ("Zhou", 2020))

    def test_numbered_and_comma_initials(self):
        c = st._claimed("[12] Mann, C. J., Perdiguero, E. (2011). Aberrant repair. Skelet Muscle 1:21")
        self.assertEqual((c["surname"], c["year"]), ("Mann", 2011))

    def test_doi_digits_not_a_year(self):
        c = st._claimed("Smith J. Title. doi:10.1016/S0140-6736(97)11096-0")
        self.assertIsNone(c["year"])

    def test_accented_surname(self):
        c = st._claimed("Muñoz-Cánoves P, Serrano AL. Macrophages. 2015")
        self.assertEqual(c["surname"], "Muñoz-Cánoves")


REC = {"title": "A pneumonia outbreak associated with a new coronavirus of probable bat origin.",
       "authors": "Zhou P, Yang XL, Wang XG, Shi ZL.", "year": "2020", "journal": "Nature"}


class Compare(unittest.TestCase):
    def test_match(self):
        hard, soft = st._compare(st._claimed("Zhou P et al. Nature 2020"), REC)
        self.assertEqual(hard, [])

    def test_wrong_first_author(self):
        hard, _ = st._compare(st._claimed("Smith J. Nature 2020"), REC)
        self.assertTrue(any("first author" in h and "not among" in h for h in hard))

    def test_coauthor_cited_as_first(self):
        hard, _ = st._compare(st._claimed("Wang XG, et al. Nature 2020"), REC)
        self.assertTrue(any("co-author" in h for h in hard))

    def test_year_tolerance(self):
        self.assertEqual(st._compare(st._claimed("Zhou P. 2021"), REC)[0], [])
        self.assertTrue(st._compare(st._claimed("Zhou P. 2016"), REC)[0])

    def test_accent_insensitive(self):
        rec = dict(REC, authors="Muñoz-Cánoves P, Serrano AL")
        self.assertEqual(st._compare(st._claimed("Munoz-Canoves P. 2020"), rec)[0], [])


class UpdateSeverity(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(st._update_level("retraction"), "retraction")
        self.assertEqual(st._update_level("expression_of_concern"), "expression_of_concern")
        self.assertEqual(st._update_level("erratum"), "correction")
        self.assertEqual(st._update_level("correction"), "correction")
        self.assertEqual(st._update_level("addendum"), "minor")

    def test_worst(self):
        ups = [{"type": "addendum"}, {"type": "correction"}, {"type": "retraction"}]
        self.assertEqual(st._worst_update(ups), "retraction")
        self.assertIsNone(st._worst_update([]))


class CitecheckOffline(unittest.TestCase):
    """citecheck end to end with the network calls replaced by fixtures."""

    def setUp(self):
        self._saved = (st._epmc_lookup, st._crossref, st._fuzzy_match, st.time.sleep)
        db = {
            "10.1234/ok": (dict(REC, doi="10.1234/ok", pmid="1"), []),
            "10.1234/retracted": (dict(REC, doi="10.1234/retracted", retracted=True), []),
            "10.1234/concern": (dict(REC, doi="10.1234/concern"), [{"type": "expression_of_concern"}]),
            "10.1234/erratum": (dict(REC, doi="10.1234/erratum"), [{"type": "erratum"}]),
            "10.1234/addendum": (dict(REC, doi="10.1234/addendum"), [{"type": "addendum"}]),
        }
        st._epmc_lookup = lambda kind, val: dict(db[val][0]) if val in db else None
        st._crossref = lambda doi: ({"doi": doi, "updates": db[doi][1]} if doi in db else None)
        st._fuzzy_match = lambda line: (None, None, None)
        st.time.sleep = lambda s: None

    def tearDown(self):
        st._epmc_lookup, st._crossref, st._fuzzy_match, st.time.sleep = self._saved

    def check(self, lines, strict=False):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("\n".join(lines))
        try:
            code, out, _ = run(["citecheck", f.name] + (["--strict"] if strict else []))
        finally:
            os.unlink(f.name)
        return code, json.loads(out)

    def test_statuses(self):
        code, res = self.check([
            "Zhou P. Nature 2020. doi:10.1234/ok",
            "Smith J. Nature 2020. doi:10.1234/ok",
            "Zhou P. Nature 2020. doi:10.1234/retracted",
            "Zhou P. Nature 2020. doi:10.1234/concern",
            "Zhou P. Nature 2020. doi:10.1234/erratum",
            "Zhou P. Nature 2020. doi:10.1234/addendum",
            "Nobody N. Invented. 2019. doi:10.1234/missing",
        ])
        got = [r["status"] for r in res["references"]]
        self.assertEqual(got, ["OK", "MISMATCH", "RETRACTED", "EXPRESSION_OF_CONCERN",
                               "HAS_UPDATES", "OK", "NOT_FOUND"])
        self.assertEqual(code, 0)

    def test_strict_exit(self):
        code, _ = self.check(["Smith J. Nature 2020. doi:10.1234/ok"], strict=True)
        self.assertEqual(code, 3)
        code, _ = self.check(["Zhou P. Nature 2020. doi:10.1234/ok"], strict=True)
        self.assertEqual(code, 0)


class ProvenanceLog(unittest.TestCase):
    def test_log_record(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sub", "runs.jsonl")
            code, out, _ = run(["--log", path, "doctor", "--only", "no-such-source"])
            self.assertEqual(code, 0)
            with open(path, encoding="utf-8") as f:
                rec = json.loads(f.readline())
        self.assertEqual(rec["command"], "doctor")
        self.assertEqual(rec["scitools"], st.__version__)
        self.assertEqual(rec["exit_code"], 0)
        self.assertEqual(len(rec["output_sha256"]), 64)
        self.assertNotIn(path, rec["argv"])

    def test_version_flag(self):
        code, out, _ = run(["--version"])
        self.assertEqual(code, 0)
        self.assertIn(st.__version__, out)


if __name__ == "__main__":
    unittest.main()
