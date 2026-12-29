"""İki deneyin farklı API ve CSV yanıtlarını doğrular."""
import csv
import io
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

from app import Handler, REPORT, EXTRA
from engine import ROOT


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def get(self, path):
        with urlopen(f"http://127.0.0.1:{self.server.server_port}/{path}", timeout=5) as r:
            return r.read()

    def test_main_snapshot(self):
        data = self.get("results.csv").decode("utf-8-sig").splitlines()
        expected = (ROOT / "sonuclar.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(data, expected)
        self.assertEqual(len(REPORT["rows"]), 56)

    def test_extra_queries(self):
        data = json.loads(self.get("analysis?set=extra"))
        self.assertEqual(len(data["rows"]), 16)
        self.assertEqual(data, EXTRA)
        self.assertTrue({r["id"] for r in REPORT["rows"]}.isdisjoint(
            {r["id"] for r in EXTRA["rows"]}))

    def test_csv_matches_panel(self):
        raw = self.get("results.csv?set=extra").decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(raw)))
        self.assertEqual(rows, [{k: str(v) for k, v in row.items()} for row in EXTRA["rows"]])

    def test_invalid_set(self):
        for path in ("analysis", "results.csv"):
            with self.assertRaises(HTTPError) as error:
                self.get(path+"?set=other")
            self.assertEqual(error.exception.code, 400)

    def test_no_word_overlap(self):
        rows = [r for r in EXTRA["rows"] if r["id"] == "34"]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["ranking"], "")
            self.assertEqual(row["AP"], 0)
