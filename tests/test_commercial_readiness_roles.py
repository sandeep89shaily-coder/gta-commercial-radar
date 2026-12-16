"""Conservative, source-gated commercial topic and contact classification."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "website"))
import build_seo_pages as seo


class CommercialReadinessTests(unittest.TestCase):
    def record(self, stage, contact=""):
        return {"id":"test","stage":stage,"public_contact":contact,
                "contact_source_url":"https://example.org/contact","title":"Example project",
                "company":"Example owner","city":"Brampton","scope":"Pump station work",
                "source_date":"2026-12-15","source_url":"https://example.org/source"}

    def test_contact_role_gating_and_negation(self):
        row = self.record("Planning", "Algoma supplier registration and procurement portal; no named project purchasing officer verified.")
        self.assertIn("Supplier registration portal", seo.contact_roles(row, {"test"}))
        self.assertIn("Supplier qualification route", seo.commercial_topics(row, {"test"}))
        self.assertEqual(seo.contact_roles(row, set()), [])
        self.assertNotIn("Supplier qualification route", seo.commercial_topics(row, set()))
        row = self.record("Permit issued", "Ministry permit enquiries; regulator, not procurement contact.")
        self.assertEqual(seo.contact_roles(row, {"test"}), ["Planning / regulatory information"])
        row = self.record("Funding announced", "Program information only, not recipient procurement authority.")
        self.assertEqual(seo.contact_roles(row, {"test"}), ["Program / funding information"])

    def test_research_topics_are_not_live_tender_assertions(self):
        for stage, topic in (("Prime contractor appointed", "Subcontracting research"),
                             ("Maintenance program planned", "Maintenance prospect"),
                             ("Contract awarded", "Closed / awarded package research")):
            self.assertIn(topic, seo.commercial_topics(self.record(stage), set()))
        row = self.record("Prime contractor appointed; contractor status unverified")
        self.assertNotIn("Subcontracting research", seo.commercial_topics(row, set()))
        self.assertNotIn("Maintenance prospect", seo.commercial_topics(self.record("Maintenance completed"), set()))

    def test_rendered_contact_role_and_visible_follow_up(self):
        row = self.record("Planning", "Township procurement: public office; not a verified buyer.")
        row["supplier_follow_up"] = "Check the official procurement portal."
        markup = seo.lifecycle_dossiers([row], {"test"})
        self.assertIn('id="lc-contact-role"', markup)
        self.assertIn('data-contact-roles="Procurement channel"', markup)
        self.assertIn('class="lc-next-action"', markup)
        self.assertIn("Check the official procurement portal.", markup)
        self.assertIn("Contact role:", seo.lifecycle_profile(row, {"test"}))
        self.assertNotIn("Township procurement: public office", seo.lifecycle_profile(row, set()))


if __name__ == "__main__":
    unittest.main()
