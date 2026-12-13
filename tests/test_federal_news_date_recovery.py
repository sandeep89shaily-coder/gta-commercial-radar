import unittest
from gta_federal_commercial_news import recover_entries

def atom(body):
    return ('<feed xmlns="http://www.w3.org/2005/Atom">'+body+'</feed>').encode()

class FederalDateRecoveryTests(unittest.TestCase):
    def test_original_date_not_updated(self):
        raw=atom('<entry><title>Industrial plant expansion</title><updated>2026-12-13T09:00:00Z</updated><id>https://www.canada.ca/en/fednor/news/2026/12/test.html</id></entry>')
        html=b'<main><h1>Industrial plant expansion</h1><meta name="datePublished" content="2026-12-09"><p>Ontario plant expansion funding for equipment and processing facility.</p></main>'
        rows,stats=recover_entries(raw,lambda url:html)
        self.assertEqual(rows[0]["publisher_date"],"2026-12-09")
        self.assertEqual(stats["article_dates_recovered"],1)
    def test_updated_only_is_not_publication(self):
        raw=atom('<entry><title>Example</title><updated>2026-12-13</updated><link href="https://www.canada.ca/en/test.html"/></entry>')
        rows,stats=recover_entries(raw,lambda url:b'<main><h1>Example</h1><time datetime="2026-12-13">Modified</time></main>')
        self.assertFalse(rows)
        self.assertEqual(stats["article_date_failures"],1)
    def test_dated_entries_do_not_fetch_article(self):
        raw=atom('<entry><title>Industrial expansion</title><published>2026-12-09</published><link href="https://www.canada.ca/en/test.html"/></entry>')
        def fail(_):raise AssertionError("Unexpected fetch")
        rows,stats=recover_entries(raw,fail)
        self.assertEqual(len(rows),1)
        self.assertEqual(stats["undated_items"],0)
    def test_unsafe_link_rejected(self):
        raw=atom('<entry><title>Example</title><id>https://example.org/item</id></entry>')
        rows,stats=recover_entries(raw,lambda _:b'')
        self.assertFalse(rows)
        self.assertEqual(stats["rejected_links"],1)
if __name__=="__main__":unittest.main()
