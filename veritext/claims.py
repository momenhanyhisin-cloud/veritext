"""声称抽取：把"某属性 = 某个数"从句子里抠出来，供一致性检查用。

关键设计：**一对一贪心匹配**。
一句里常有好几个数和好几个属性词（"Across 17 sequences, 13 events cover 3.1 % of
the frames"），如果窗口内全认领，就会得到"sequences 有 17 和 3.1 两个值"这种假冲突。
所以这里按距离排序，一个属性词只配一个数，一个数只配一个属性词。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .segment import Sentence, tokenize

ATTRIBUTES = {
    "accuracy": "accuracy", "acc": "accuracy", "precision": "precision",
    "recall": "recall", "f1": "f1", "iou": "iou", "auc": "auc",
    "bleu": "bleu", "rouge": "rouge", "wer": "wer",
    "perplexity": "perplexity", "ppl": "perplexity",
    "error": "error", "ate": "ate", "rmse": "rmse", "mae": "mae",
    "mse": "mse", "drift": "drift", "loss": "loss", "ndcg": "ndcg",
    "parameters": "parameters", "params": "parameters", "layers": "layers",
    "heads": "heads", "dimension": "dimension", "dim": "dimension",
    "tokens": "tokens", "samples": "samples", "sequences": "sequences",
    "frames": "frames", "images": "images", "epochs": "epochs",
    "batch": "batch", "steps": "steps", "examples": "examples",
    "subjects": "subjects", "participants": "participants",
    "memory": "memory", "gpu": "gpu", "vram": "memory",
    "hours": "hours", "minutes": "minutes", "seconds": "seconds",
    "ms": "seconds", "fps": "fps", "kappa": "kappa",
    "准确率": "accuracy", "精度": "precision", "召回率": "recall",
    "误差": "error", "参数量": "parameters", "样本": "samples",
    "帧": "frames", "内存": "memory", "耗时": "hours", "速度": "fps",
    "一致性": "kappa", "系数": "kappa",
}

RANGE_MARKERS = {
    "vs", "versus", "than", "from", "to", "respectively", "compare",
    "compared", "between", "range", "whereas",
    "相比", "分别", "从", "到", "之间", "对比", "高于", "低于",
}
SOURCE_MARKERS = {
    "et al", "arxiv", "fig", "figure", "table", "tab", "sec", "section",
    "appendix", "supp", "reported", "measured", "according", "来源",
    "图", "表", "据", "报告",
}

_UNIT_AFTER = re.compile(
    r"^\s*(%|percent|GiB|GB|MB|KB|ms|fps|m\b|cm\b|mm\b|km\b|hours|minutes|seconds)",
    re.IGNORECASE)
_NUM_TOKEN = re.compile(r"^\d+(?:[.,]\d+)*$")

SCOPE_TAGS = {
    "test": {"test", "test set", "testing", "held-out", "heldout", "测试集", "测试"},
    "dev": {"development", "dev", "dev set", "validation", "val", "开发集", "验证集"},
    "train": {"training", "train", "train set", "训练集"},
    "corpus": {"corpus", "corpora", "dataset", "data set", "collection", "语料", "数据集"},
    "split": {"split", "fold", "subset", "划分", "子集"},
}


def detect_scope(sent: str) -> frozenset[str]:
    low = sent.lower()
    tags = set()
    for tag, forms in SCOPE_TAGS.items():
        if any(f in low for f in forms):
            tags.add(tag)
    return frozenset(tags)


@dataclass
class Claim:
    attr: str
    value: float
    unit: str
    sentence_index: int
    span: tuple[int, int]
    text: str
    has_source: bool
    scope: frozenset = frozenset()

    def key(self):
        return (self.attr, self.scope, round(self.value, 6), self.unit)


def _is_number(tok: str) -> bool:
    return bool(_NUM_TOKEN.match(tok))


def extract_claims(sentences: list[Sentence], max_gap: int = 6) -> list[Claim]:
    out: list[Claim] = []
    for s in sentences:
        toks = tokenize(s.text)
        if not toks or len(toks) > 80:
            # 超长"句子"几乎都是图表碎片，没有句法结构，抽了也是噪声
            continue
        nums = [(i, t) for i, t in enumerate(toks) if _is_number(t)]
        attrs = [(i, ATTRIBUTES[t]) for i, t in enumerate(toks) if t in ATTRIBUTES]
        if not nums or not attrs:
            continue

        attr_name = dict(attrs)
        pairs = sorted((abs(ni - ai), ni, ai) for ni, _ in nums for ai, _ in attrs)
        used_n, used_a = set(), set()
        low = s.text.lower()
        has_source = any(m in low for m in SOURCE_MARKERS)
        scope = detect_scope(s.text)

        for gap, ni, ai in pairs:
            if gap > max_gap:
                break
            if ni in used_n or ai in used_a:
                continue
            used_n.add(ni)
            used_a.add(ai)
            raw = toks[ni]
            try:
                val = float(raw.replace(",", ""))
            except ValueError:
                continue
            unit = ""
            m = re.search(re.escape(raw), s.text)
            if m:
                mu = _UNIT_AFTER.match(s.text[m.end():])
                if mu:
                    unit = mu.group(1).lower()
            out.append(Claim(attr_name[ai], val, unit, s.index,
                             (s.start, s.end), s.text.strip(), has_source, scope))
    return out


def in_comparison_context(sent: str) -> bool:
    low = sent.lower()
    return any(m in low for m in RANGE_MARKERS)
