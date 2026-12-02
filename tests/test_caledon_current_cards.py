import unittest
from gta_approved_alternative_feeds import caledon_rows, CALEDON

class CaledonCardTest(unittest.TestCase):
    def test_new_card_layout(self):
        self.assertEqual(CALEDON,"https://www.caledon.ca/current-development-applications")
        html="""<h3>SPA-2024-0087 - 12155 Coleraine Drive</h3>
        <p>Site Plan Application</p><a href="/en/business-development/12155-coleraine-drive">View application</a>
        <h3>RZ 2025-0023 - 55 Simpson Road</h3><p>Zoning</p><a href="/55-simpson-road">View application</a>
        <h3>RZ 2025-0024 - 56 Simpson Road</h3><h3>Unrelated</h3><a href="/wrong">View application</a>"""
        rows=caledon_rows(html)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["application_id"],"SPA-2024-0087")
        self.assertTrue(rows[0]["source_url"].endswith("12155-coleraine-drive"))
        self.assertEqual(rows[0]["publication_verified"],"False")
        self.assertEqual(rows[0]["source_permission"],"PUBLIC_INDEX_RESEARCH_REUSE_NOT_VERIFIED")
