import unittest
from gta_northern_major_cities import _nb_links,_nb_detail,NORTH_BAY

class NorthBayCanonicalNoticeTest(unittest.TestCase):
    def test_both_detail_routes_and_index_exclusions(self):
        legacy="https://northbay.ca/public-notices/zoning-test/"
        canonical=NORTH_BAY+"zoning-test-new/"
        markup=f'<main><a href="{legacy}">Zoning application</a><a href="{canonical}">Zoning application</a><a href="{NORTH_BAY}?page=1">Zoning application</a><a href="https://example.org/public-notices/zoning/">Zoning application</a></main>'
        self.assertEqual([u for u,_ in _nb_links(markup)],[legacy,canonical])
        html='<main><h1>Zoning application</h1><p>File D14-2026-1234. The property at 123 Main Street, North Bay.</p></main>'
        for url in (legacy,canonical):
            row=_nb_detail(html,url)
            self.assertEqual(row["application_id"],"D14-2026-1234")
            self.assertEqual(row["buyer_verified"],"False")
            self.assertEqual(row["original_record_url"],url)
