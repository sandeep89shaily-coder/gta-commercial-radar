"""Source-reviewed dossier amounts must retain their financial meaning."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "website"))
import detailed_dossiers as dd


class TestDossierFinancials(unittest.TestCase):
    def test_exact_existing_dossiers_and_rankable_values(self):
        dossiers = {r["id"]: r for r in dd.load_dossiers()}
        self.assertEqual(len(dd.DOSSIER_FINANCIALS), 14)
        for key, entry in dd.DOSSIER_FINANCIALS.items():
            path, label, basis, source, amount = entry
            row = dossiers[key]
            markup, rank = dd.dossier_financials(row)
            self.assertIn(dd.html.escape(label), markup)
            self.assertIn(dd.html.escape(source, quote=True), markup)
            self.assertEqual(rank, amount if amount is not None else -1)
            self.assertIn(f'data-value="{rank}"', dd.render_card(row))
        for key in ("C033", "C003", "C027", "C014", "C037", "C038", "C034", "C035"):
            self.assertEqual(dd.dossier_financials(dossiers[key])[1], -1)

    def test_reject_wrong_identity_or_missing_evidence(self):
        row = {"id": "C028", "path": "wrong.html", "markdown": ""}
        with self.assertRaises(ValueError):
            dd.dossier_financials(row)
        self.assertEqual(dd.dossier_financials({"id": "C999"}), ("", -1))


if __name__ == "__main__":
    unittest.main()
