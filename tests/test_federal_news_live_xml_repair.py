import unittest
import xml.etree.ElementTree as ET
from gta_federal_commercial_news import parse_feed,recover_entries
class ObservedFeedRepair(unittest.TestCase):
    def test_nbsp(self):
        xml=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Investment</title><summary>$8.7&nbsp;billion</summary><published>2026-12-09</published><link href="https://www.canada.ca/en/test.html"/></entry></feed>'
        rows,stats=recover_entries(xml,lambda _:None)
        self.assertEqual(stats["nbsp_entity_repairs"],1)
        self.assertEqual(len(rows),1)
        self.assertEqual(stats["feed_items"],1)
    def test_other_invalid_entity_fails(self):
        with self.assertRaises(ET.ParseError):
            parse_feed(b'<feed>&nbsp;&unknown;</feed>')
    def test_valid_xml_unchanged(self):
        _,count=parse_feed(b'<feed><title>A &amp; B</title></feed>')
        self.assertEqual(count,0)
if __name__=="__main__":unittest.main()
