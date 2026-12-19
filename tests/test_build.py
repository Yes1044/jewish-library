# -*- coding: utf-8 -*-
"""Pruebas del constructor: licencias, limpieza HTML, etiquetas de folio y fusión del español libre."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build  # noqa: E402


class T(unittest.TestCase):
    def test_licencias(self):
        ok = ["Public Domain", "CC0", "CC-BY", "CC-BY-SA", "CC BY 4.0", "cc-by-sa 3.0"]
        no = ["CC-BY-NC", "CC-BY-NC-SA", "CC BY-NC 4.0", "CC-BY-ND", "Copyright: x", "unknown", "", None]
        for l in ok: self.assertTrue(build.license_ok(l), l)
        for l in no: self.assertFalse(build.license_ok(l), l)

    def test_limpieza(self):
        self.assertEqual(build.clean('a<sup class="footnote-marker">1</sup><i class="footnote">n</i> <b>b</b> &amp; <span>c</span><br/>d'),
                         "a <b>b</b> &amp; c<br>d")
        self.assertEqual(build.clean("x <script>alert(1)</script>"), "x alert(1)")

    def test_folios(self):
        self.assertEqual([build.unit_label("talmud", i) for i in range(5)], ["1a", "1b", "2a", "2b", "3a"])
        self.assertEqual(build.unit_label("int", 0), "1")

    def test_espanol(self):
        calls = []
        def fake(url, cache_file=None, tries=5):
            calls.append(url)
            if url.endswith("books.json"):
                return {"books": [{"id": "GEN", "numberOfChapters": 2}]}
            n = int(url.rsplit("/", 1)[1].split(".")[0])
            return {"chapter": {"content": [{"type": "heading", "content": ["t"]},
                {"type": "verse", "number": 1, "content": ["En el principio ", {"text": "Dios"}, {"noteId": 1}]},
                {"type": "verse", "number": 3, "content": ["tres %d" % n]}]}}
        build.http_json = fake
        build.HELLO_IDS = {"Genesis": "GEN"}
        r = build.fetch_spanish(Path("/tmp/x"))
        self.assertEqual(r["Genesis"][1][1], "En el principio Dios")
        self.assertEqual(r["Genesis"][2][3], "tres 2")


if __name__ == "__main__":
    unittest.main()
