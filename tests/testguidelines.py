"""Offline tests for guidelinecheck.py and the shipped checklists."""
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import PLUGIN, SCRIPTS  # noqa: E402

spec = importlib.util.spec_from_file_location("guidelinecheck", os.path.join(SCRIPTS, "guidelinecheck.py"))
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)

MS = """# Early mobilisation after hip fracture surgery: a randomised controlled trial

## Methods
This was a single-centre, parallel-group randomised trial with a 1:1 allocation ratio.
The trial was registered at ChiCTR (ChiCTR2400012345) on 3 March 2024.
"""

EXPECTED_COUNTS = {"consort-2025": 42, "strobe-2007": 34, "tripod-ai-2024": 52,
                   "prisma-2020": 42, "readus-pv-2024": 32}


def run(argv):
    out, code = io.StringIO(), 0
    with redirect_stdout(out):
        try:
            gc.main(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    return code, out.getvalue()


class Checklists(unittest.TestCase):
    def test_shipped_and_complete(self):
        gs = gc._guidelines()
        self.assertEqual({k: len(v["items"]) for k, v in gs.items()}, EXPECTED_COUNTS)
        for g in gs.values():
            ids = [it["id"] for it in g["items"]]
            self.assertEqual(len(ids), len(set(ids)), g["id"])
            for k in ("citation", "license", "official_checklist"):
                self.assertTrue(g.get(k), f"{g['id']}: {k}")
            for it in g["items"]:
                self.assertTrue(it["text"] and it["keywords"], f"{g['id']} {it['id']}")

    def test_tripod_stage_filter(self):
        g = gc._load_guideline("tripod-ai-2024")
        dev_only = [it for it in g["items"] if it.get("applies") == "D"]
        eval_only = [it for it in g["items"] if it.get("applies") == "E"]
        self.assertTrue(dev_only and eval_only)

    def test_alias(self):
        self.assertEqual(gc._load_guideline("consort")["id"], "consort-2025")
        self.assertEqual(gc._load_guideline("TRIPOD+AI")["id"], "tripod-ai-2024")
        self.assertEqual(gc._load_guideline("readus")["id"], "readus-pv-2024")

    def test_noncommercial_license_is_flagged(self):
        g = gc._load_guideline("readus-pv-2024")
        self.assertIn("CC BY-NC", g["license"])
        notice = open(os.path.join(PLUGIN, "assets", "guidelines", "README.md"), encoding="utf-8").read()
        self.assertIn("CC BY-NC", notice)


class Workflow(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.ms = os.path.join(self.d, "ms.md")
        with open(self.ms, "w", encoding="utf-8") as f:
            f.write(MS)
        self.ws = os.path.join(self.d, "ws.json")
        code, _ = run(["prepare", "consort", self.ms, "--out", self.ws])
        self.assertEqual(code, 0)

    def fill(self, quote):
        with open(self.ws, encoding="utf-8") as f:
            w = json.load(f)
        for it in w["items"]:
            it.update(status="missing", fix="add it")
        reg = next(it for it in w["items"] if it["id"] == "2")
        reg.update(status="reported", quote=quote, location="Methods", fix="")
        self.assertTrue(any("ChiCTR" in c["text"] for c in reg["candidates"]))
        p = os.path.join(self.d, "filled.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(w, f)
        return p

    def test_valid_quote(self):
        md = os.path.join(self.d, "c.md")
        code, out = run(["verify", self.fill("the trial was registered at ChiCTR (ChiCTR2400012345)"), self.ms, "--md", md])
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["counts"]["reported"], 1)
        self.assertIn("To fix before submission", open(md, encoding="utf-8").read())

    def test_invented_quote_refused(self):
        code, out = run(["verify", self.fill("registered at ClinicalTrials.gov NCT01234567"), self.ms])
        self.assertEqual(code, 1)
        self.assertIn("quote not found", out)

    def test_blank_status_refused(self):
        with open(self.ws, encoding="utf-8") as f:
            w = json.load(f)
        w["items"] = w["items"][:-1]
        with open(self.ws, "w", encoding="utf-8") as f:
            json.dump(w, f)
        code, out = run(["verify", self.ws, self.ms])
        self.assertEqual(code, 1)
        self.assertIn("missing from the worksheet", out)

    def test_docx_reading(self):
        p = os.path.join(self.d, "ms.docx")
        xml = ('<?xml version="1.0"?><w:document xmlns:w="w"><w:body>'
               '<w:p><w:r><w:t>Patients &amp; methods</w:t></w:r></w:p>'
               '<w:p><w:r><w:t xml:space="preserve">The trial was </w:t></w:r><w:r><w:t>registered.</w:t></w:r></w:p>'
               '</w:body></w:document>')
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("word/document.xml", xml)
        self.assertEqual(gc.read_manuscript(p), ["Patients & methods", "The trial was registered."])


if __name__ == "__main__":
    unittest.main()
