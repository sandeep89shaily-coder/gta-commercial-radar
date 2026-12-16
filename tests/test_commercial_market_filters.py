"""Verify region, research-depth and financial-range criteria."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "website"
sys.path.insert(0, str(ROOT))
import build_seo_pages as seo


class CommercialFiltersTests(unittest.TestCase):
    def test_conservative_geography(self):
        for city in ("Brampton", "Hamilton", "Oro-Medonte", "Peterborough", "Kitchener–Guelph"):
            self.assertEqual(seo.research_market(city), "ggh")
        for city in ("Ottawa", "Sault Ste. Marie", "London", "Ontario", "Southern Ontario", "Lake Simcoe watershed", "Unknown"):
            self.assertEqual(seo.research_market(city), "")

    def test_value_and_disclosure_classification(self):
        for basis in ("Total project cost reported by FedDev Ontario", "Combined potential investment in two proposed projects if sanctioned", "Board-approved February 2026 construction budget", "Issuer's planned 2027 Goldarm exploration budget; not an unawarded contract"):
            row = {"project_value_cad": 10000000, "project_value_basis": basis}
            self.assertEqual(seo.lifecycle_rank_value(row), 10000000, basis)
        for basis in ("FedNor repayable contribution, not total capital expenditure", "Federal contribution announced December 4; not total project capital cost.", "Total financing package, not project capital cost or unawarded purchasing value", "Fixed-price design-build-finance prime contract awarded; not open subcontract expenditure", "Reported combined federal/provincial funding; not total construction cost or outstanding procurement"):
            row = {"project_value_cad": 10000000, "project_value_basis": basis}
            self.assertIsNone(seo.lifecycle_rank_value(row), basis)
            markup = seo.lifecycle_financial_display(row)
            self.assertIn("10,000,000", markup)
            self.assertNotIn('class="lc-value"', markup)
        self.assertIsNone(seo.lifecycle_rank_value({"project_value_cad": 1, "project_value_basis": "Unclear"}))

    @unittest.skipUnless(shutil.which("node"), "Node.js required")
    def test_client_filters(self):
        script = """
const assert = require('node:assert/strict');
const {matchesCommercialFilters:m}=require(process.argv[1]);
const c={kind:'published',market:'ggh',value:'10000000',detailed:'true'};
assert.equal(m(c,'ggh','10to100','detailed'),true);
assert.equal(m(c,'ggh','1to10','detailed'),false);
assert.equal(m(c,'ggh','10to100','brief'),false);
assert.equal(m({...c,market:''},'ggh','',''),false);
assert.equal(m({...c,value:'-1'},'','unranked',''),true);
assert.equal(m({...c,value:''},'','under1',''),false);
assert.equal(m({kind:'tracking',value:'-1'},'','','tracking'),true);
assert.equal(m({kind:'tracking',value:'-1'},'','unranked','tracking'),false);
assert.equal(m({...c,value:'1000000000'},'','over1000',''),true);
"""
        subprocess.run(["node", "-e", script, str(ROOT / "lifecycle-dashboard.js")], check=True)


if __name__ == "__main__":
    unittest.main()
