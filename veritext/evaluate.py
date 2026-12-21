"""受控注入评测：把已知缺陷打进干净文本，看检测器能抓到多少。

这不是"找一批真实数据来跑"，那是评不准的——没有标注就没有真相。
注入实验的好处是**真相是已知的**：我知道我在第几句埋了什么，
所以 precision 和 recall 都能算得干净。

局限也写在最后：注入的缺陷是"人工构造的典型形态"，
真实 LLM 的错误更隐蔽，所以这里报出来的召回率是**上界**。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .consistency import Finding, run_checks
from .segment import Sentence, split_sentences

# 六段干净文本，覆盖不同体裁。都是正常写作，不含待检缺陷。
CLEAN_TEXTS = [
    (
        "abstract",
        """Sparse retrieval models often fail on long documents because the term
        distribution becomes diffuse. We introduce a two-stage reranker that first
        filters candidates with a lexical score and then rescores the top fifty with
        a cross-encoder. On the development set the reranker raises nDCG from 0.412
        to 0.487. The gain comes mostly from queries longer than twelve tokens. We
        report the ablation in Table 3 and discuss the cost in the appendix.""",
    ),
    (
        "method",
        """The pipeline has three stages. First, the raw text is normalised and split
        into sentences. Second, each sentence is tagged with a rule-based parser that
        marks clause boundaries and noun phrases. Third, the tags are aggregated into
        a document profile. The parser runs in linear time. We chose rules over a
        trained tagger because the audit trail must remain readable by teachers.""",
    ),
    (
        "results",
        """We ran the system on two collections. The first collection contains 1,200
        essays written by undergraduate students. The second contains 860 reports from
        a professional corpus. Agreement with human annotators reached a kappa of 0.71
        on the first collection and 0.63 on the second. Both values exceed the 0.6
        threshold reported in prior work.""",
    ),
    (
        "project",
        """This project builds a three-module framework for inspecting model summaries.
        Module one extracts lexical features from the source text. Module two compares
        generated summaries against manual annotation. Module three writes an audit
        trail that records every decision. The framework was presented at a workshop in
        Osijek and released as a public notebook.""",
    ),
    (
        "explainer",
        """A language model predicts the next token from the tokens it has already seen.
        During training the weights are adjusted so that the predicted distribution
        moves closer to the observed text. At inference the weights stay fixed. The
        model can still improve its answer by generating intermediate reasoning, but
        that reasoning costs tokens on every request.""",
    ),
    (
        "chinese",
        """本研究以小型语料为对象，考察大模型摘要与人工标注之间的差异。第一步抽取词频与句长特征，
        第二步将模型摘要与人工标注逐句对齐，第三步输出可复核的审计记录。在两组语料上，
        一致性系数分别为 0.71 与 0.63。分析表明，差异主要集中在长句与专业术语上。""",
    ),
]

TEMPLATES_CAUSAL = [
    "Therefore, everything works as intended.",
    "Thus, nobody should worry about reliability.",
    "Hence, the approach is universally suitable.",
    "Consequently, further evaluation is unnecessary.",
]


@dataclass
class Injected:
    name: str
    sentences: list[str]
    target: tuple[int, ...]
    code: str


def _to_sents(text: str) -> list[str]:
    return [s.text for s in split_sentences(text)]


def _first_numeric_index(sents: list[str]) -> int | None:
    import re
    for i, s in enumerate(sents):
        if re.search(r"\d+\.\d+|\d+\s*(?:%|percent)", s):
            return i
    return None


def make_cases() -> list[Injected]:
    """每篇干净文本 × 四类可注入缺陷。"""
    cases: list[Injected] = []
    for name, raw in CLEAN_TEXTS:
        sents = _to_sents(raw)

        # C1 数值冲突：数值句后插两句同属性不同值
        if _first_numeric_index(sents) is None:
            sents = sents + ["The system reaches an accuracy of 0.82 on the test set."]
        j = _first_numeric_index(sents)
        if j is not None:
            import re
            m = re.search(r"(\d+(?:\.\d+)?)", sents[j])
            val = float(m.group(1))
            v1, v2 = round(val, 3), round(val * 0.87, 3)
            if v1 == v2:
                v2 = round(val + 0.11, 3)
            fake1 = f"The accuracy reaches {v1} in the first setting."
            fake2 = f"The accuracy reaches {v2} in the second setting."
            new_s = sents[:j + 1] + [fake1, fake2] + sents[j + 1:]
            cases.append(Injected(name, new_s, (j + 1, j + 2), "C1_numeric_conflict"))

        # C2 开篇代词：在开头插一句以 It 起头的话
        new = ["It is widely accepted that the approach works well."] + sents
        cases.append(Injected(name, new, (0,), "C2_dangling_reference"))

        # C3 空因果：末尾插一句因果，模板选与原末句无共享实词的
        last_words = set(w for w in _content(sents[-1]))
        for tpl in TEMPLATES_CAUSAL:
            if not (set(_content(tpl)) & last_words):
                new = sents + [tpl]
                cases.append(Injected(name, new, (len(sents),), "C3_empty_causality"))
                break

        # C4 无据全称：中间插一句全称断言（无数字、无来源）
        pos = max(1, len(sents) // 2)
        new = sents[:pos] + ["All practitioners agree with this conclusion."] + sents[pos:]
        cases.append(Injected(name, new, (pos,), "C4_unhedged_universal"))

    return cases


def _attr_word(sent: str) -> str | None:
    from .claims import ATTRIBUTES
    from .segment import tokenize
    for t in tokenize(sent):
        if t in ATTRIBUTES:
            return ATTRIBUTES[t]
    return None


def _content(text: str) -> list[str]:
    from .segment import words_only
    stop = {"the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "with",
            "is", "are", "was", "were", "be", "that", "this", "it", "as", "at",
            "by", "from", "we", "our", "they", "should", "can", "may", "not"}
    return [w for w in words_only(text) if w not in stop and len(w) > 2]


# 对抗负例：读起来像缺陷、其实是正常写作。用来量误报。
NEGATIVES = [
    ("cross-split-comparison",
     "The accuracy is 0.91 on the test set and 0.83 on the development set.",
     "C1_numeric_conflict"),
    ("scoped-universal",
     "All models in this study were trained on the same corpus.",
     "C4_unhedged_universal"),
    ("normal-anaphora",
     "The parser runs in linear time. It handles long sentences well.",
     "C2_dangling_reference"),
    ("distributive-each",
     "Each sentence is tagged with a clause boundary.",
     "C4_unhedged_universal"),
    ("sourced-number",
     "As reported in Table 3, the accuracy is 0.87 on the test set.",
     "C5_bare_number"),
    ("sourced-universal",
     "As reported in Table 3, all models were trained on one corpus.",
     "C4_unhedged_universal"),
]


@dataclass
class Score:
    code: str
    injected: int = 0
    hit: int = 0
    false_pos: int = 0
    details: list = field(default_factory=list)

    @property
    def recall(self) -> float:
        return self.hit / self.injected if self.injected else 0.0

    @property
    def precision(self) -> float:
        d = self.hit + self.false_pos
        return self.hit / d if d else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0


def evaluate(verbose: bool = False) -> dict:
    scores: dict[str, Score] = {}
    baseline_fp = 0

    # 干净文本上的基线误报
    base_findings = 0
    for name, raw in CLEAN_TEXTS:
        fs, _ = run_checks(split_sentences(raw))
        base_findings += len([f for f in fs if f.severity != "info"])
    baseline_fp = base_findings

    for case in make_cases():
        text = " ".join(case.sentences)
        fs, _ = run_checks(split_sentences(text))
        sc = scores.setdefault(case.code, Score(case.code))
        sc.injected += 1
        same = [f for f in fs if f.code == case.code]
        on_target = [f for f in same if f.sentence_index in case.target]
        if on_target:
            sc.hit += 1
        sc.false_pos += len([f for f in same if f.sentence_index not in case.target])
        if verbose:
            sc.details.append((case.name, bool(on_target), len(same)))

    # 对抗负例：期望"不报"，报出来就是误报
    neg_fp = []
    for name, text, code in NEGATIVES:
        fs, _ = run_checks(split_sentences(text))
        if any(f.code == code for f in fs):
            neg_fp.append((name, code))

    return {
        "adversarial_negatives": {
            "total": len(NEGATIVES),
            "false_positives": len(neg_fp),
            "detail": neg_fp,
        },
        "scores": {k: {"injected": v.injected, "hit": v.hit,
                       "recall": round(v.recall, 3),
                       "precision": round(v.precision, 3),
                       "f1": round(v.f1, 3),
                       "false_positive": v.false_pos}
                   for k, v in sorted(scores.items())},
        "baseline_false_positives_on_clean": baseline_fp,
        "n_cases": sum(v.injected for v in scores.values()),
        "details": {k: v.details for k, v in scores.items()} if verbose else {},
    }
