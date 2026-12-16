"""Acceptance checks for the grouped, crawlable research navigation."""
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
import build_seo_pages as seo


class MarketLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("class") == "market-nav-card":
            self.links.append(a["href"])


class ResearchHubTests(unittest.TestCase):
    def test_all_destinations_preserved_exactly_once(self):
        markup = seo.market_hub([], [])
        parser = MarketLinks()
        parser.feed(markup)
        expected = {f"/industries/{k}.html" for k in seo.SECTORS} | {f"/cities/{k}.html" for k in seo.CITIES}
        self.assertEqual(set(parser.links), expected)
        self.assertEqual(len(parser.links), len(expected))
        self.assertIn("not unique projects or open orders", markup)
        self.assertIn("0 current board briefs · 0 archived briefs", markup)

    def test_city_counts_follow_recorded_municipality(self):
        current = [{"id": "a", "title": "Pump station", "scope": "Pumping station work",
                    "company": "Example", "city": "Brampton", "stage": "Planning"}]
        archived = [{"id": "b", "title": "Pump station rehabilitation", "scope": "Pumping station work",
                     "company": "Example", "city": "Brampton", "stage": "Awarded"}]
        markup = seo.market_hub(current, archived)
        for href in ("/cities/brampton.html", "/industries/pumping-stations.html"):
            card = markup.split('href="' + href + '"', 1)[1].split("</a>", 1)[0]
            self.assertIn("1 current board briefs · 1 archived briefs", card)


if __name__ == "__main__":
    unittest.main()
