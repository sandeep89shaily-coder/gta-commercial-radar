"""Conversion pages and inquiry details, with no false submission claim."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
import build_seo_pages as seo


class CustomerConversionTests(unittest.TestCase):
    def test_credibility_and_services(self):
        for body in (seo.credibility_body(), seo.services_body()):
            self.assertEqual(body.count("<h1>"), 1)
            self.assertIn("request-sample.html", body)
            self.assertIn("profile-inquiry", body)
            self.assertNotIn("Subscribe now", body)
        self.assertIn("info@comintel.ca", seo.credibility_body())
        self.assertIn("not necessarily a buyer", seo.credibility_body())
        self.assertIn("organizations.html", seo.services_body())

    def test_inquiry_type_and_honest_delivery(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        generator = (ROOT / "build_seo_pages.py").read_text(encoding="utf-8")
        app = (ROOT / "app.js").read_text(encoding="utf-8")
        for source in (home, generator):
            self.assertIn('id="lead-intelligence"', source)
            self.assertIn("Equipment procurement research", source)
            self.assertIn("No automatic mailing-list signup", source)
        self.assertIn("Intelligence required:", app)
        self.assertIn("nothing has been submitted automatically", app)


if __name__ == "__main__":
    unittest.main()
