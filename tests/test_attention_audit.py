import json
import tempfile
import unittest
from pathlib import Path

from veritext.attention_audit import audit
from veritext.__main__ import main


def good():
    return {
        "claim": "the model used the date as evidence",
        "model": "checkpoint-7b",
        "layers": [5, 6],
        "heads": [3, 7],
        "prompt": "When was the treaty signed?",
        "aggregation": "rollout",
        "rollout_rule": "mean over layers 5->6",
        "normalization": "softmax over positions 1..i; padding excluded; system prompt included",
        "intervention": {"method": "delete", "effect": 0.31, "metric": "logit gap"},
        "baselines": ["random span", "same-length function words"],
    }


class AttentionAuditTests(unittest.TestCase):
    def test_complete_record_passes(self):
        rep = audit(good())
        self.assertTrue(rep["ok"], rep)

    def test_missing_intervention_fails(self):
        rec = good()
        rec.pop("intervention")
        rep = audit(rec)
        self.assertFalse(rep["ok"])
        self.assertEqual(rep["issues"][0]["code"], "V-A4")

    def test_intervention_effect_must_be_finite(self):
        rec = good()
        rec["intervention"]["effect"] = float("nan")
        rep = audit(rec)
        self.assertIn("not_finite_number", [i["kind"] for i in rep["issues"]])

    def test_one_baseline_is_not_enough(self):
        rec = good()
        rec["baselines"] = ["random span"]
        rep = audit(rec)
        self.assertEqual(rep["issues"][0]["kind"], "need_two_distinct")

    def test_rollout_requires_rule(self):
        rec = good()
        rec.pop("rollout_rule")
        rep = audit(rec)
        self.assertEqual(rep["issues"][0]["field"], "rollout_rule")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "record.json"
            p.write_text(json.dumps(good()), encoding="utf-8")
            self.assertEqual(main(["attention-audit", str(p)]), 0)
            bad = good()
            bad["normalization"] = ""
            p.write_text(json.dumps(bad), encoding="utf-8")
            self.assertEqual(main(["attention-audit", str(p)]), 1)
            p.write_text("{nope", encoding="utf-8")
            self.assertEqual(main(["attention-audit", str(p)]), 2)


if __name__ == "__main__":
    unittest.main()
