"""Compact the search index without discarding any searchable dossier words."""
import sys
import re
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "website"))
from detailed_dossiers import compact_search_text, load_dossiers


def old_index(value):
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"[\u0300-\u036f]", "", unicodedata.normalize("NFKD", value)).lower()).strip()


class CompactSearchIndexTests(unittest.TestCase):
    def test_repeated_terms_accents_and_punctuation(self):
        text = "Électricité — Pumps, pumps! CNC-123; ABB 123. https://example.org/pumps"
        old = old_index(text)
        new = compact_search_text(text)
        self.assertEqual(set(old.split()), set(new.split()))
        self.assertLess(len(new), len(old))
        for query in ("elec", "pump", "CNC-123", "example.org", "not-present"):
            tokens = old_index(query).split()
            self.assertEqual(all(t in old for t in tokens), all(t in new for t in tokens))

    def test_all_public_dossiers_preserve_every_search_word(self):
        dossiers = load_dossiers(linked_root=ROOT / "website")
        self.assertGreater(len(dossiers), 0)
        before = after = 0
        for row in dossiers:
            text = " ".join((row["id"], row["title"], row["sector"], row["markdown"]))
            old, new = old_index(text), compact_search_text(text)
            self.assertEqual(set(old.split()), set(new.split()), row["id"])
            before += len(text.encode("utf-8"))
            after += len(new.encode("utf-8"))
        self.assertLess(after, before)
        print(f"Public dossier search data: {before:,} original UTF-8 bytes -> {after:,} compact bytes; all normalized tokens preserved.")


if __name__ == "__main__":
    unittest.main()
