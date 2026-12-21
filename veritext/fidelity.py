"""跨文本保真度：比较源文本与摘要/改写文本里的 hedge 与因果动词密度。

这不是语义蕴含判断，也不做句对齐。它只回答一个可审计的粗问题：
派生文本是否比源文本更少用模糊限制语、更多用因果动词。
每个数都能指回原文词表与句子位置，所以适合当"红旗"而不是结论。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .features import HEDGES
from .segment import Sentence, has_cjk, split_sentences, tokenize

CAUSAL_VERBS = {
    "cause", "causes", "caused", "causing",
    "increase", "increases", "increased", "increasing",
    "decrease", "decreases", "decreased", "decreasing",
    "reduce", "reduces", "reduced", "reducing",
    "lead", "leads", "led", "leading",
    "drive", "drives", "drove", "driven", "driving",
    "influence", "influences", "influenced", "influencing",
    "affect", "affects", "affected", "affecting",
    "impact", "impacts", "impacted", "impacting",
    "improve", "improves", "improved", "improving",
    "lower", "lowers", "lowered", "lowering",
    "raise", "raises", "raised", "raising",
    "determine", "determines", "determined", "determining",
    "promote", "promotes", "promoted", "promoting",
}
CAUSAL_ZH = ("导致", "引起", "提高", "降低", "增加", "减少", "促进", "抑制")

_HEDGE_PHRASES = tuple(sorted(
    (h for h in HEDGES if " " in h or any("\u4e00" <= c <= "\u9fff" for c in h)),
    key=len, reverse=True))


@dataclass
class FidelityReport:
    source_tokens: int
    summary_tokens: int
    source_hedges: int
    summary_hedges: int
    source_causal: int
    summary_causal: int
    source_hedge_per_k: float
    summary_hedge_per_k: float
    source_causal_per_k: float
    summary_causal_per_k: float
    hedge_ratio: float | None
    causal_ratio: float | None
    flagged_sentences: list[dict] = field(default_factory=list)
    source_unit: str = "word"
    summary_unit: str = "word"
    units_comparable: bool = True

    def as_dict(self) -> dict:
        return {
            "source_tokens": self.source_tokens,
            "summary_tokens": self.summary_tokens,
            "source_hedges": self.source_hedges,
            "summary_hedges": self.summary_hedges,
            "source_causal": self.source_causal,
            "summary_causal": self.summary_causal,
            "source_hedge_per_k": round(self.source_hedge_per_k, 3),
            "summary_hedge_per_k": round(self.summary_hedge_per_k, 3),
            "source_causal_per_k": round(self.source_causal_per_k, 3),
            "summary_causal_per_k": round(self.summary_causal_per_k, 3),
            "hedge_ratio": None if self.hedge_ratio is None else round(self.hedge_ratio, 3),
            "causal_ratio": None if self.causal_ratio is None else round(self.causal_ratio, 3),
            "flagged_sentences": self.flagged_sentences,
            "source_unit": self.source_unit,
            "summary_unit": self.summary_unit,
            "units_comparable": self.units_comparable,
        }


def _denominator_unit(text: str) -> str:
    """What one token in the denominator means: a word, a CJK character, or mixed.

    ``tokenize`` emits Latin words/numbers as tokens and CJK characters as
    single tokens. A density per 1,000 tokens is therefore per 1,000 words in
    English but per 1,000 characters in Chinese; crossing languages or mixing
    them inside one text is not a like-for-like comparison.
    """
    cjk = has_cjk(text)
    latin = any(("a" <= c.lower() <= "z") for c in text)
    if cjk and latin:
        return "mixed"
    if cjk:
        return "char"
    return "word"


def _count_terms(text: str, vocab: set[str], zh_terms: tuple[str, ...] = ()) -> int:
    toks = tokenize(text)
    n = sum(1 for t in toks if t in vocab)
    n += sum(text.count(p) for p in zh_terms)
    return n


def _hedge_count(text: str) -> int:
    toks = tokenize(text)
    n = sum(1 for t in toks if t in HEDGES)
    # HEDGES 里含多词英文短语与多字中文词，token 层匹配不到，补一层子串计数
    for p in _HEDGE_PHRASES:
        n += text.lower().count(p)
    return n


def _flagged(sentences: list[Sentence], vocab: set[str], kind: str) -> list[dict]:
    out = []
    for s in sentences:
        if _count_terms(s.text, vocab) or (
                kind == "causal" and any(z in s.text for z in CAUSAL_ZH)):
            out.append({"index": s.index, "kind": kind, "text": s.text.strip()[:160]})
    return out


def compare(source: str, summary: str) -> FidelityReport:
    """比较源文本与派生文本的 hedge / 因果动词密度（词面启发式）。"""
    src_sents = split_sentences(source)
    sum_sents = split_sentences(summary)
    src_toks = max(len(tokenize(source)), 1)
    sum_toks = max(len(tokenize(summary)), 1)

    sh = _hedge_count(source)
    dh = _hedge_count(summary)
    sc = _count_terms(source, CAUSAL_VERBS, CAUSAL_ZH)
    dc = _count_terms(summary, CAUSAL_VERBS, CAUSAL_ZH)

    s_hpk, d_hpk = sh * 1000.0 / src_toks, dh * 1000.0 / sum_toks
    s_cpk, d_cpk = sc * 1000.0 / src_toks, dc * 1000.0 / sum_toks

    flagged = _flagged(sum_sents, CAUSAL_VERBS, "causal")
    su, du = _denominator_unit(source), _denominator_unit(summary)
    return FidelityReport(
        source_tokens=src_toks,
        summary_tokens=sum_toks,
        source_hedges=sh,
        summary_hedges=dh,
        source_causal=sc,
        summary_causal=dc,
        source_hedge_per_k=s_hpk,
        summary_hedge_per_k=d_hpk,
        source_causal_per_k=s_cpk,
        summary_causal_per_k=d_cpk,
        hedge_ratio=(d_hpk / s_hpk) if s_hpk > 0 else None,
        causal_ratio=(d_cpk / s_cpk) if s_cpk > 0 else None,
        flagged_sentences=flagged,
        source_unit=su,
        summary_unit=du,
        units_comparable=(su == du and su != "mixed"),
    )


def _unit_label(unit: str) -> str:
    return {"word": "千词", "char": "千字", "mixed": "千单位"}.get(unit, "千单位")


def to_markdown(rep: FidelityReport, source_name: str = "source", summary_name: str = "summary") -> str:
    def ratio(x):
        return "n/a" if x is None else f"{x:.2f}"
    label = _unit_label(rep.source_unit if rep.units_comparable else "mixed")
    lines = [
        "# 跨文本保真度（词面启发式）",
        "",
        f"源文本：`{source_name}`｜派生文本：`{summary_name}`",
        "",
        "| 指标 | 源文本 | 派生文本 | 派生/源 |",
        "|---|---:|---:|---:|",
        f"| hedge / {label} | {rep.source_hedge_per_k:.2f} | {rep.summary_hedge_per_k:.2f} | {ratio(rep.hedge_ratio)} |",
        f"| 因果动词 / {label} | {rep.source_causal_per_k:.2f} | {rep.summary_causal_per_k:.2f} | {ratio(rep.causal_ratio)} |",
        "",
    ]
    if not rep.units_comparable:
        lines += [
            f"**单位警告：** 源文本分母单位为 `{rep.source_unit}`，派生文本为 "
            f"`{rep.summary_unit}`；两者的密度不可直接比较（英文按词、中文按字，混合文本同时计）。",
            "",
        ]
    lines += [
        "读法：若派生文本的 hedge 密度明显下降、因果动词密度明显上升，提示可能存在"
        "“模糊限制语丢失”或“关联升级为因果”。这是词面红旗，不是语义判断；"
        "它不比较句子是否一一对应，也不判断结论真假。",
        "",
    ]
    if rep.flagged_sentences:
        lines += ["## 派生文本中的因果动词句", ""]
        for item in rep.flagged_sentences[:10]:
            lines.append(f"- 第 {item['index'] + 1} 句：{item['text']}")
        if len(rep.flagged_sentences) > 10:
            lines.append(f"- … 另有 {len(rep.flagged_sentences) - 10} 句")
        lines.append("")
    return "\n".join(lines)
