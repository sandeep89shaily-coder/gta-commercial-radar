"""Public company research uses approved brief labels, not internal candidates."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "website"))
import build_seo_pages as seo


class OrganizationDirectoryTests(unittest.TestCase):
    def record(self, rid, company, stage="Planning"):
        return {"id": rid, "company": company, "title": "Pump station " + rid,
                "city": "Brampton", "source_date": "2026-12-15", "stage": stage,
                "source_url": "https://example.org/project", "scope": "Pumps"}

    def test_group_labels_and_current_board_counts(self):
        a = self.record("a", "Example Inc.")
        b = self.record("b", "Example Inc.")
        c = self.record("c", "Example Ltd.")
        d = self.record("d", "Unknown")
        markup = seo.organization_directory([a, b, c, d, a], {"a"}, set())
        self.assertEqual(markup.count('class="org-group"'), 2)
        self.assertEqual(markup.count('class="org-record"'), 3)
        self.assertIn("2 dated brief(s) · 1 in current board selection", markup)
        self.assertIn("not reconciled legal identities", markup)
        self.assertIn(seo.project_path(a), markup)
        self.assertNotIn(seo.project_path(d), markup)
        self.assertIn("Historical / lifecycle research", markup)

    def test_release_gate_and_contact_role(self):
        row = self.record("a", "Example")
        row["public_contact"] = "Township procurement: example public office"
        row["contact_source_url"] = "https://example.org/approved-contact"
        row["supplier_follow_up"] = "Check the procurement portal"
        allowed = seo.organization_directory([row], set(), {"a"})
        blocked = seo.organization_directory([row], set(), set())
        self.assertIn("Procurement channel", allowed)
        self.assertIn("approved-contact", allowed)
        self.assertIn("Check the procurement portal", allowed)
        self.assertNotIn("approved-contact", blocked)
        self.assertNotIn("Check the procurement portal", blocked)


if __name__ == "__main__":
    unittest.main()
