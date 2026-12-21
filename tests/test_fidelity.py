"""跨文本保真度的回归测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veritext.fidelity import compare, to_markdown


class TestFidelity(unittest.TestCase):
    def test_hedge_loss_and_causal_upgrade_detected_as_density(self):
        source = ("The treatment may be associated with an increase in employment. "
                  "The sample is small and the design is cross-sectional.")
        summary = ("The treatment increases employment.")
        r = compare(source, summary)
        self.assertGreater(r.source_hedge_per_k, 0)
        self.assertEqual(r.summary_hedges, 0)
        self.assertGreater(r.summary_causal_per_k, r.source_causal_per_k)

    def test_identical_text_has_ratio_one(self):
        t = "The treatment may affect employment in this sample."
        r = compare(t, t)
        self.assertAlmostEqual(r.hedge_ratio, 1.0, places=3)
        self.assertAlmostEqual(r.causal_ratio, 1.0, places=3)

    def test_no_hedge_in_source_returns_none_not_zero(self):
        r = compare("Employment rose in the sample.", "Employment increased.")
        self.assertIsNone(r.hedge_ratio)
        self.assertEqual(r.source_causal_per_k, 0.0)

    def test_chinese_hedge_and_causal_terms(self):
        source = "该措施可能有助于就业，但证据有限。"
        summary = "该措施导致就业增加。"
        r = compare(source, summary)
        self.assertGreater(r.source_hedges, 0)
        self.assertGreater(r.summary_causal, 0)
        self.assertEqual(r.summary_hedges, 0)

    def test_unit_units_declared_for_monolingual_text(self):
        r = compare("The treatment may affect employment.", "The treatment increases employment.")
        self.assertEqual(r.source_unit, "word")
        self.assertEqual(r.summary_unit, "word")
        self.assertTrue(r.units_comparable)

    def test_cross_language_density_is_marked_incomparable(self):
        r = compare("该措施可能有助于就业，但证据有限。", "The treatment increases employment.")
        self.assertFalse(r.units_comparable)
        self.assertEqual((r.source_unit, r.summary_unit), ("char", "word"))
        self.assertIn("单位警告", to_markdown(r))
        self.assertFalse(r.as_dict()["units_comparable"])


if __name__ == "__main__":
    unittest.main()
