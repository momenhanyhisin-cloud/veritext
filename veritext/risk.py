"""风险打分：把一堆发现压成一个可比较的数，但保留全部证据。

打分不是目的，排序才是。用户真正需要的是"先看哪三条"，
所以分数要能解释：风险分 = Σ(严重度权重) / 千词。
"""

from __future__ import annotations

from dataclasses import dataclass

from .consistency import Finding
from .features import FeatureSet

WEIGHT = {"high": 3.0, "medium": 1.5, "info": 0.3}

CODE_LABEL = {
    "C1_numeric_conflict": "数值冲突",
    "C2_dangling_reference": "悬空指称",
    "C3_empty_causality": "空因果",
    "C4_unhedged_universal": "无据全称",
    "C5_bare_number": "裸数值",
}


@dataclass
class RiskReport:
    score: float
    band: str            # low / moderate / high
    counts: dict
    weighted: float
    per_k: float

    def as_dict(self):
        return {
            "score": round(self.score, 3),
            "band": self.band,
            "counts": self.counts,
            "weighted_sum": round(self.weighted, 2),
        }


def grade(findings: list[Finding], feats: FeatureSet) -> RiskReport:
    counts = {}
    weighted = 0.0
    for f in findings:
        counts[f.code] = counts.get(f.code, 0) + 1
        # info 只作提示，不进风险分——否则一篇数字密集的正常论文会被判成高风险
        if f.severity != "info":
            weighted += WEIGHT[f.severity]
    k = max(feats.n_tokens, 1) / 1000.0
    per_k = weighted / k
    # 分档阈值来自经验：1 以下基本是正常文本，3 以上需要逐条看
    band = "low" if per_k < 1.0 else ("moderate" if per_k < 3.0 else "high")
    return RiskReport(score=per_k, band=band, counts=counts,
                      weighted=weighted, per_k=per_k)


def top_findings(findings: list[Finding], k: int = 5) -> list[Finding]:
    order = {"high": 0, "medium": 1, "info": 2}
    return sorted(findings, key=lambda f: order[f.severity])[:k]
