"""文本特征层：词汇丰富度、句法复杂度、语用风险词密度。

每个指标都对应语料库语言学里一个有名字的量，不发明指标：
- TTR / MTLD  → 词汇多样性（Type-Token Ratio / Measure of Textual Lexical Diversity）
- 句长与句长标准差 → 句法复杂度与节奏（Biber 的句法复杂度传统）
- hedge 密度 → 模糊限制语（Hyland 的 hedging 研究）
- 全称量词密度 → 过度概括（overgeneralization）
- 名词化密度 → 学术语体的"名词化"倾向（Halliday）

为什么不用模型：这些量在 1990 年代就被定义清楚，用规则算得出来，
而且每一步都能指回原文位置——这才是"可审计"。
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .segment import Sentence, split_sentences, tokenize, words_only

HEDGES = {
    "may", "might", "could", "possibly", "probably", "perhaps", "seem", "seems",
    "seemed", "appear", "appears", "appeared", "suggest", "suggests", "suggested",
    "likely", "unlikely", "somewhat", "relatively", "approximately", "roughly",
    "generally", "typically", "usually", "often", "sometimes", "presumably",
    "apparently", "arguably", "tend", "tends", "tended", "some", "many", "most",
    "可能", "也许", "大概", "或许", "似乎", "好像", "相对", "较为", "通常",
    "往往", "一般来说", "据称", "据说", "有望", "一定程度上", "某种程度上",
}

UNIVERSALS = {
    "all", "every", "each", "always", "never", "none", "everything", "everyone",
    "everybody", "any", "entire", "whole", "invariably", "universally",
    "所有", "每个", "一切", "总是", "从来不", "全都", "任何", "全部", "永远",
}

INTENSIFIERS = {
    "very", "extremely", "highly", "really", "absolutely", "completely",
    "totally", "utterly", "deeply", "strongly", "remarkably", "notably",
    "非常", "极其", "十分", "完全", "绝对", "尤其", "特别", "格外",
}

CONNECTIVES = {
    "therefore", "thus", "hence", "consequently", "because", "since",
    "however", "moreover", "furthermore", "nevertheless", "whereas",
    "因此", "所以", "因而", "但是", "然而", "而且", "此外", "不过",
}

CLAUSE_MARKERS = {
    "that", "which", "who", "whom", "whose", "because", "although", "though",
    "while", "if", "when", "unless", "whereas", "since",
}

NOMINAL_SUFFIX = ("tion", "sion", "ment", "ness", "ity", "ance", "ence", "ism")

_NUM = re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:%|percent|m|cm|mm|km|kg|g|s|ms|h|GiB|GB|MB|K|k)?\b",
                  re.IGNORECASE)


@dataclass
class FeatureSet:
    n_sentences: int = 0
    n_tokens: int = 0
    n_types: int = 0
    ttr: float = 0.0
    mtld: float = 0.0
    mean_sentence_len: float = 0.0
    sd_sentence_len: float = 0.0
    max_sentence_len: int = 0
    hedge_per_k: float = 0.0
    universal_per_k: float = 0.0
    intensifier_per_k: float = 0.0
    connective_per_k: float = 0.0
    nominalization_ratio: float = 0.0
    clause_marker_per_sentence: float = 0.0
    numeric_density_per_k: float = 0.0
    repetitions: list[tuple[str, int]] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {k: (round(v, 4) if isinstance(v, float) else v)
                for k, v in self.__dict__.items()}


def mtld(tokens: list[str], threshold: float = 0.72) -> float:
    """MTLD：按 TTR 阈值切段，算"平均段长"。前向与后向各一次取平均。

    实现照 McCarthy & Jarvis (2010) 的定义，末尾不满阈值的段按比例折算。
    """
    if len(tokens) < 10:
        return float(len(tokens))

    def one_pass(seq: list[str]) -> float:
        factors = 0.0
        types: set[str] = set()
        count = 0
        for tok in seq:
            count += 1
            types.add(tok)
            if len(types) / count <= threshold:
                factors += 1
                types, count = set(), 0
        if count > 0:
            # 残段折算：用剩余 TTR 反推它占了多长的"完整段"
            ttr_left = len(types) / count
            if ttr_left < 1.0:
                factors += (1 - ttr_left) / (1 - threshold)
        return len(seq) / factors if factors > 0 else float(len(seq))

    return 0.5 * (one_pass(tokens) + one_pass(tokens[::-1]))


def extract(text: str, sentences: list[Sentence] | None = None) -> FeatureSet:
    sentences = sentences if sentences is not None else split_sentences(text)
    toks = tokenize(text)
    words = words_only(text)
    n_tok = max(len(toks), 1)
    per_k = lambda c: round(1000.0 * c / n_tok, 3)  # noqa: E731

    lens = [len(tokenize(s.text)) for s in sentences]
    types = {w for w in words}

    hedge = sum(1 for t in toks if t in HEDGES)
    univ = sum(1 for t in toks if t in UNIVERSALS)
    inten = sum(1 for t in toks if t in INTENSIFIERS)
    conn = sum(1 for t in toks if t in CONNECTIVES)
    markers = sum(1 for t in toks if t in CLAUSE_MARKERS)
    nominal = sum(1 for w in words if len(w) > 5 and w.endswith(NOMINAL_SUFFIX))

    # 高频重复（同一实词出现 ≥3 次，长度≥4，排除停用词）
    from collections import Counter
    stop = {"this", "that", "with", "from", "have", "were", "been", "they",
            "their", "there", "which", "would", "could", "should", "these",
            "those", "such", "also", "than", "then", "into", "about"}
    cnt = Counter(w for w in words if len(w) >= 4 and w not in stop)
    reps = [(w, c) for w, c in cnt.most_common(5) if c >= 3]

    return FeatureSet(
        n_sentences=len(sentences),
        n_tokens=len(toks),
        n_types=len(types),
        ttr=round(len(types) / max(len(words), 1), 4),
        mtld=round(mtld(words), 2),
        mean_sentence_len=round(sum(lens) / max(len(lens), 1), 2),
        sd_sentence_len=round(_sd(lens), 2),
        max_sentence_len=max(lens) if lens else 0,
        hedge_per_k=per_k(hedge),
        universal_per_k=per_k(univ),
        intensifier_per_k=per_k(inten),
        connective_per_k=per_k(conn),
        nominalization_ratio=round(nominal / max(len(words), 1), 4),
        clause_marker_per_sentence=round(markers / max(len(sentences), 1), 2),
        numeric_density_per_k=per_k(len(_NUM.findall(text))),
        repetitions=reps,
    )


def _sd(xs: list[int]) -> float:
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
