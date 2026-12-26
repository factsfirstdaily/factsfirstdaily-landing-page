"""Dec24 exact sent content, source images, and visitor navigation regressions."""
import json
import re
import subprocess
import unittest
from pathlib import Path
from bs4 import BeautifulSoup

R = Path(__file__).resolve().parents[1]
E = json.loads((R / "tests/dec24_sent_expected.json").read_text())

def soup(rel):
    return BeautifulSoup((R / rel).read_text(), "html.parser")

class Dec24Sent(unittest.TestCase):
    def test_exact_sent_editorial(self):
        self.assertEqual(E["campaign_id"], "207733944361157926")
        self.assertEqual(E["status"], "sent")
        self.assertEqual(E["sent"], 6712)
        self.assertEqual(E["finished_at"], "2026-12-24 15:07:00")
        d = soup("email/2026-12-24.html")
        for selector, field in [("p", "paragraphs"), ("h1,h2,h3", "headings")]:
            self.assertEqual([x.get_text(" ", strip=True) for x in d.select(selector)], E[field])
        self.assertEqual(d.body.get_text(" ", strip=True), E["body_text"])
        self.assertEqual([x["href"] for x in d.select("a[href]")], E["links"])
        self.assertEqual([x["src"] for x in d.select("img")], E["images"])
        self.assertNotIn("{$", str(d))
        self.assertEqual(d.select_one('meta[property="og:image"]')["content"], E["cover_url"])

    def test_wrapper_navigation(self):
        d = soup("editions/2026-12-24.html")
        self.assertEqual(d.iframe["src"], "/email/2026-12-24.html")
        self.assertEqual(d.h1.get_text(), E["subject"])
        self.assertEqual(d.select_one(".date").get_text(), "Thursday, December 24, 2026")
        self.assertEqual(d.select_one("figure img")["src"], E["cover_url"])
        self.assertEqual(d.select_one('meta[property="og:image"]')["content"], E["cover_url"])
        self.assertEqual(d.select_one("figcaption a")["href"], E["cover_source"])
        self.assertIn("not documentation of the farm bill signing", d.figcaption.get_text())
        self.assertEqual(d.select_one("nav a")["href"], "/editions/2026-12-23.html")
        prior = soup("editions/2026-12-23.html")
        self.assertEqual(prior.select_one("nav a")["href"], "/editions/2026-12-22.html")
        self.assertEqual(len(prior.find_all("a", string="Next edition: December 24, 2026")), 1)
        for day in ["15", "17", "18", "19", "20", "21", "22", "23"]:
            self.assertEqual(soup(f"editions/2026-12-{day}.html").find("a", string="Latest edition")["href"], soup("editions/2026-12-26.html").find("a", string="Latest edition")["href"])

    def test_home_archive_and_js(self):
        for rel in ["index.html", "editions/index.html"]:
            raw = (R / rel).read_text()
            cfg_text = re.search(r"const SITE_CONFIG\s*=\s*(\{.*?\});", raw, re.S)[1]
            cfg = json.loads(subprocess.check_output(["node", "-e", "process.stdout.write(JSON.stringify((" + cfg_text + ")))"], text=True))
            self.assertEqual([x["date"] for x in [x for x in cfg["editions"] if x["date"] <= "2026-12-24"][:9]], ["2026-12-24", "2026-12-23", "2026-12-22", "2026-12-21", "2026-12-20", "2026-12-19", "2026-12-18", "2026-12-17", "2026-12-15"])
            self.assertEqual(sum(x["date"] == "2026-12-24" for x in cfg["editions"]), 1)
            self.assertEqual(next(x for x in cfg["editions"] if x["date"] == "2026-12-24")["image"], E["cover_url"])
            self.assertEqual(next(x for x in cfg["editions"] if x["date"] == "2026-12-24")["readingTime"], "9 min read")
            self.assertEqual(soup(rel).select_one('meta[property="og:image"]')["content"], cfg["editions"][0]["image"])
            for script in soup(rel).select("script:not([src])"):
                result = subprocess.run(["node", "--check"], input=script.get_text(), capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
