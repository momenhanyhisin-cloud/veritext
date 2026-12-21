"""基础回归测试：跑 `python -m unittest discover -s tests` 全绿才算合格。

这些测试对应的都是踩过的坑，不是凑数的断言。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veritext.consistency import run_checks
from veritext.features import mtld
from veritext.segment import split_sentences, tokenize


def codes(text: str) -> list[str]:
    fs, _ = run_checks(split_sentences(text))
    return [f.code for f in fs]


class TestSegment(unittest.TestCase):
    def test_abbreviation_not_split(self):
        s = split_sentences("Dr. Smith wrote 3.5 pages. Then he stopped.")
        self.assertEqual(len(s), 2)

    def test_decimal_not_split(self):
        s = split_sentences("The value is 3.5 m today. That is small.")
        self.assertEqual(len(s), 2)

    def test_chinese_punctuation(self):
        s = split_sentences("这是第一句。这是第二句！还有吗？")
        self.assertEqual(len(s), 3)

    def test_tokenize_cjk_by_char(self):
        self.assertEqual(tokenize("语料"), ["语", "料"])


class TestFeatures(unittest.TestCase):
    def test_mtld_drops_with_repetition(self):
        varied = "alpha beta gamma delta epsilon zeta eta theta iota kappa".split()
        repeated = "alpha alpha alpha alpha alpha alpha alpha alpha alpha alpha".split()
        self.assertGreater(mtld(varied), mtld(repeated))


class TestConsistency(unittest.TestCase):
    def test_cross_split_comparison_is_not_conflict(self):
        t = ("The accuracy is 0.91 on the test set. "
             "The accuracy is 0.83 on the development set.")
        self.assertNotIn("C1_numeric_conflict", codes(t))

    def test_same_scope_conflict_is_flagged(self):
        t = "The accuracy is 0.91 in our run. The accuracy is 0.83 in our run."
        self.assertIn("C1_numeric_conflict", codes(t))

    def test_one_to_one_matching_avoids_false_conflict(self):
        # 一句里多个数 + 一个属性词，不应产生"sequences 有两个值"
        t = ("Across 17 sequences, 13 such events cover 3.1 % of the frames "
             "but carry 68.6 % of the squared position error.")
        self.assertNotIn("C1_numeric_conflict", codes(t))

    def test_opening_pronoun_flagged(self):
        self.assertIn("C2_dangling_reference",
                      codes("It is widely accepted that this works."))

    def test_normal_anaphora_not_flagged(self):
        self.assertNotIn("C2_dangling_reference",
                         codes("The parser runs fast. It handles long input."))

    def test_chinese_universal_flagged(self):
        self.assertIn("C4_unhedged_universal", codes("所有学生都认为系统有帮助。"))

    def test_scoped_universal_not_flagged(self):
        self.assertNotIn("C4_unhedged_universal",
                         codes("All models in this study were trained on one corpus."))

    def test_sourced_universal_not_flagged(self):
        # Regression: C4 once required both a number AND a source to exempt a
        # sentence, so a sourced universal with no number was still flagged.
        self.assertNotIn("C4_unhedged_universal",
                         codes("As reported in Table 3, all models were trained on one corpus."))

    def test_long_fragment_skipped(self):
        blob = "memory 8 GiB memory 12 GiB " * 40  # 一个超长片段
        self.assertNotIn("C1_numeric_conflict", codes(blob))


if __name__ == "__main__":
    unittest.main()
