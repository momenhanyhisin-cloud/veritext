"""Audit a claimed attention-based explanation (V-A1–V-A5).

The checker does not inspect a model's attention tensor.  It checks that a
*claim* that attention supports a conclusion comes with the fields needed to
re-check it: layer/head/prompt, aggregation, normalisation denominator, a
behavioural intervention, and at least two baselines.

A record is a JSON object::

    {
      "claim": "the model used the date as evidence",
      "model": "checkpoint-or-name",
      "layers": [5, 6],
      "heads": [3, 7],
      "prompt": "full prompt or a stable hash",
      "aggregation": "rollout",          # single | mean | rollout
      "rollout_rule": "layer 5->6 mean", # required when aggregation=rollout
      "normalization": "softmax over 1..i, padding excluded, system prompt included",
      "intervention": {"method": "delete", "effect": 0.31, "metric": "logit gap"},
      "baselines": ["random span", "same-length function words"]
    }

`effect` must be a finite number.  Missing fields, an unsupported aggregation,
a non-finite effect, or fewer than two baselines produce exit code 1.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

AGGREGATIONS = ("single", "mean", "rollout")


def _blank(v) -> bool:
    if v is None:
        return True
    if isinstance(v, str):
        return not v.strip()
    if isinstance(v, (list, tuple, dict, set)):
        return len(v) == 0
    return False


def audit(record: dict) -> dict:
    if not isinstance(record, dict):
        raise ValueError("attention audit record must be a JSON object")
    issues = []

    for key in ("claim", "model"):
        if _blank(record.get(key)):
            issues.append({"field": key, "kind": "missing"})

    # V-A1 layer / head / prompt
    layers = record.get("layers", record.get("layer"))
    heads = record.get("heads", record.get("head"))
    if _blank(layers):
        issues.append({"field": "layers", "kind": "missing", "code": "V-A1"})
    elif not isinstance(layers, (list, tuple, int)):
        issues.append({"field": "layers", "kind": "bad_type", "code": "V-A1"})
    if _blank(heads):
        issues.append({"field": "heads", "kind": "missing", "code": "V-A1"})
    elif not isinstance(heads, (list, tuple, int, str)):
        issues.append({"field": "heads", "kind": "bad_type", "code": "V-A1"})
    if _blank(record.get("prompt")):
        issues.append({"field": "prompt", "kind": "missing", "code": "V-A1"})

    # V-A2 aggregation
    agg = record.get("aggregation")
    if _blank(agg):
        issues.append({"field": "aggregation", "kind": "missing", "code": "V-A2"})
    elif agg not in AGGREGATIONS:
        issues.append({"field": "aggregation", "kind": "unsupported", "code": "V-A2",
                       "allowed": list(AGGREGATIONS)})
    elif agg == "rollout" and _blank(record.get("rollout_rule")):
        issues.append({"field": "rollout_rule", "kind": "missing", "code": "V-A2"})

    # V-A3 normalisation denominator
    if _blank(record.get("normalization")):
        issues.append({"field": "normalization", "kind": "missing", "code": "V-A3"})

    # V-A4 behavioural intervention
    inter = record.get("intervention")
    if not isinstance(inter, dict) or _blank(inter.get("method")):
        issues.append({"field": "intervention", "kind": "missing", "code": "V-A4"})
    else:
        eff = inter.get("effect")
        if isinstance(eff, bool) or not isinstance(eff, (int, float)) or not math.isfinite(eff):
            issues.append({"field": "intervention.effect", "kind": "not_finite_number",
                           "code": "V-A4"})
        if _blank(inter.get("metric")):
            issues.append({"field": "intervention.metric", "kind": "missing", "code": "V-A4"})

    # V-A5 baselines (at least two distinct, non-empty)
    baselines = record.get("baselines")
    if not isinstance(baselines, list) or [b for b in baselines if isinstance(b, str) and b.strip()] != baselines:
        issues.append({"field": "baselines", "kind": "bad_type", "code": "V-A5"})
    elif len(set(b.strip() for b in baselines)) < 2:
        issues.append({"field": "baselines", "kind": "need_two_distinct", "code": "V-A5"})

    return {
        "ok": not issues,
        "claim": record.get("claim", ""),
        "fields_present": sorted(k for k, v in record.items() if not _blank(v)),
        "issues": issues,
    }


def audit_file(path: str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return audit(data)


def render(report: dict) -> str:
    lines = ["attention attribution audit", f"claim: {report['claim'] or '(none)'}"]
    if report["ok"]:
        lines.append("ATTENTION CLAIM COMPLETE (V-A1–V-A5)")
    else:
        for issue in report["issues"]:
            code = issue.get("code", "")
            lines.append(f"  [MISSING {code}] {issue['field']}: {issue['kind']}")
        lines.append("ATTENTION CLAIM INCOMPLETE — do not report it as an explanation")
    return "\n".join(lines)
