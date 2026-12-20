"""Read-only sent-edition publishing invariants. No signups or poll votes."""
import json
import re
import subprocess
import unittest
from pathlib import Path
from bs4 import BeautifulSoup

R = Path(__file__).resolve().parents[1]
E = json.loads((R / "tests/dec15_sent_expected.json").read_text())

def soup(path):
    return BeautifulSoup((R / path).read_text(), "html.parser")

class Dec15Sent(unittest.TestCase):
    def test_confirmed_sent_only(self):
        self.assertEqual(E["status"], "sent")
        self.assertEqual(E["campaign_id"], "206918753679574663")
        self.assertEqual(E["sent"], 6053)
        self.assertTrue(E["finished_at_utc"].startswith("2026-12-15"))

    def test_primary_source_links_and_copy(self):
        doc = soup("email/2026-12-15.html")
        links = [a["href"] for a in doc.select("a[href]") if a["href"].startswith("https://") and "mailerlite.com" not in a["href"]]
        self.assertEqual(links, E["source_links"])
        self.assertNotIn("{$", str(doc))
        self.assertEqual(len(doc.select("h2")), 4)
        for h in doc.select("h2"):
            self.assertIn(h.get_text(), E["source_text"])
        for p in doc.select("p"):
            if p.get_text(" ", strip=True):
                self.assertIn(p.get_text(" ", strip=True), E["source_text"])

    def test_wrapper_cover_and_navigation(self):
        doc = soup("editions/2026-12-15.html")
        self.assertEqual(doc.select_one("iframe")["src"], "/email/2026-12-15.html")
        self.assertEqual(doc.select_one("figure img")["src"], E["cover_url"])
        self.assertEqual(doc.select_one('meta[property="og:image"]')["content"], E["cover_url"])
        self.assertEqual(doc.select_one("figcaption a")["href"], E["cover_source"])
        self.assertIn("not the India rescue", doc.get_text())
        self.assertIsNotNone(soup("editions/2026-12-14.html").select_one('a[href="/editions/2026-12-15.html"]'))
        self.assertEqual(len(doc.select('nav[aria-label="Edition navigation"] a')), 4)

    def test_home_and_archive_latest_and_syntax(self):
        for rel in ["index.html", "editions/index.html"]:
            raw = (R / rel).read_text()
            config = re.search(r"const SITE_CONFIG\s*=\s*(\{.*?\});", raw, re.S)
            cfg = json.loads(subprocess.check_output(["node", "-e", "process.stdout.write(JSON.stringify((" + config[1] + ")))"], text=True))
            self.assertEqual(cfg["editions"][0]["date"], max(x["date"] for x in cfg["editions"]))
            self.assertEqual(next(x for x in cfg["editions"] if x["date"] == "2026-12-15")["image"], E["cover_url"])
            self.assertEqual(len([c for c in cfg["editions"] if c["date"] == "2026-12-15"]), 1)
            self.assertEqual(soup(rel).select_one('meta[property="og:image"]')["content"], cfg["editions"][0]["image"])
            for script in soup(rel).select("script:not([src])"):
                check = subprocess.run(["node", "--check"], input=script.get_text(), capture_output=True, text=True)
                self.assertEqual(check.returncode, 0, check.stderr)

if __name__ == "__main__":
    unittest.main()
