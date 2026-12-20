"""Exact sent-content and navigation regressions. Read-only tests."""
import json
import re
import subprocess
import unittest
from pathlib import Path
from bs4 import BeautifulSoup

R = Path(__file__).resolve().parents[1]
E = json.loads((R / "tests/dec19_sent_expected.json").read_text())

def soup(rel):
    return BeautifulSoup((R / rel).read_text(), "html.parser")

class Dec19Sent(unittest.TestCase):
    def test_sent_and_full_editorial_preserved(self):
        self.assertEqual(E["campaign_id"], "207282485719991883")
        self.assertEqual(E["status"], "sent")
        self.assertEqual(E["sent"], 7064)
        self.assertEqual(E["finished_at"], "2026-12-19 14:05:11")
        d = soup("email/2026-12-19.html")
        self.assertEqual([p.get_text(" ", strip=True) for p in d.select("p")], E["paragraphs"])
        self.assertEqual([h.get_text(" ", strip=True) for h in d.select("h1,h2,h3")], E["headings"])
        self.assertEqual(d.body.get_text(" ", strip=True), E["body_text"])
        self.assertEqual([a["href"] for a in d.select("a[href]")], E["links"])
        self.assertEqual([i["src"] for i in d.select("img")], E["images"])
        self.assertNotIn("{$", str(d))
        self.assertEqual(d.select_one('meta[property="og:image"]')["content"], E["cover_url"])

    def test_wrapper_and_confirmed_date_navigation(self):
        d = soup("editions/2026-12-19.html")
        self.assertEqual(d.iframe["src"], "/email/2026-12-19.html")
        self.assertEqual(d.h1.get_text(), E["subject"])
        self.assertEqual(d.select_one(".date").get_text(), "Saturday, December 19, 2026")
        self.assertEqual(d.select_one("figure img")["src"], E["cover_url"])
        self.assertEqual(d.select_one('meta[property="og:image"]')["content"], E["cover_url"])
        self.assertEqual(d.select_one("figcaption a")["href"], E["cover_source"])
        self.assertIn("not the court that issued the detention ruling", d.select_one("figcaption").get_text())
        self.assertIsNotNone(d.select_one('nav a[href="/editions/2026-12-18.html"]'))
        prior = soup("editions/2026-12-18.html")
        self.assertEqual(prior.select_one("nav a")["href"], "/editions/2026-12-17.html")
        self.assertIsNotNone(prior.select_one('nav a[href="/editions/2026-12-19.html"]'))
        for day in ["15", "17", "18"]:
            self.assertEqual(soup(f"editions/2026-12-{day}.html").find("a", string="Latest edition")["href"], soup("editions/2026-12-19.html").find("a", string="Latest edition")["href"])

    def test_home_archive_card_and_script_syntax(self):
        for rel in ["index.html", "editions/index.html"]:
            raw = (R / rel).read_text()
            config = re.search(r"const SITE_CONFIG\s*=\s*(\{.*?\});", raw, re.S)
            cfg = json.loads(subprocess.check_output(["node", "-e", "process.stdout.write(JSON.stringify((" + config[1] + ")))"], text=True))
            self.assertEqual([x["date"] for x in cfg["editions"] if x["date"] <= "2026-12-19"][:4], ["2026-12-19", "2026-12-18", "2026-12-17", "2026-12-15"])
            self.assertEqual(sum(x["date"] == "2026-12-19" for x in cfg["editions"]), 1)
            self.assertEqual(next(x for x in cfg["editions"] if x["date"] == "2026-12-19")["image"], E["cover_url"])
            self.assertEqual(soup(rel).select_one('meta[property="og:image"]')["content"], cfg["editions"][0]["image"])
            for script in soup(rel).select("script:not([src])"):
                c = subprocess.run(["node", "--check"], input=script.get_text(), capture_output=True, text=True)
                self.assertEqual(c.returncode, 0, c.stderr)
