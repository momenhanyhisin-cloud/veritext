"""一致性层：五条可解释的检查，每条都给出证据位置。

设计原则：宁可漏，不可乱报。误报多的检测器没人会用，所以每条检查都带了
"对比语境""来源标记"这类豁免条件——它们的作用是把噪声压下去。

能查的（文本内部）：
  C1 数值冲突      同一属性出现两个不同数值，且不在对比语境
  C2 悬空指称      句首代词/指示词，前句找不到可能的先行词
  C3 空因果        because/therefore 前后句没有共享实词
  C4 无据全称      全称量词 + 同句没有数值或来源标记
  C5 裸数值        精确数值但全文没有来源标记

不能查的（必须有外部知识）：
  - 事实是否真实（"巴黎在德国"这种，工具看不出来）
  - 引用是否存在
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .claims import Claim, extract_claims, in_comparison_context
from .segment import Sentence, tokenize, words_only

OPENING_PRONOUNS = {"it", "they", "this", "these", "those", "such", "both",
                    "它", "他们", "这", "这些", "那些"}

CAUSAL = {"because", "therefore", "thus", "hence", "consequently",
          "since", "as a result", "因此", "所以", "因而", "从而导致", "由此"}

STOP = {
    "the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "been", "being", "that", "this",
    "it", "its", "as", "at", "by", "from", "we", "our", "they", "their",
    "which", "who", "than", "then", "also", "such", "can", "may", "not",
}


@dataclass
class Finding:
    code: str
    severity: str          # high / medium / info
    sentence_index: int
    span: tuple[int, int]
    message: str
    evidence: str
    extra: dict = field(default_factory=dict)


def check_numeric_conflict(sentences: list[Sentence], claims: list[Claim]) -> list[Finding]:
    """C1：同属性不同值。对比语境里出现多个值属正常，豁免。"""
    by_attr: dict = {}
    for c in claims:
        by_attr.setdefault((c.attr, c.scope), []).append(c)

    out = []
    for (attr, scope), cs in by_attr.items():
        vals = {c.key() for c in cs}
        if len(vals) < 2:
            continue
        # 所有出现该属性的句子都在对比语境里 → 豁免
        sents = {c.sentence_index for c in cs}
        if all(in_comparison_context(sentences[i].text) for i in sents):
            continue
        uniq = sorted({c.value for c in cs})
        if len(uniq) < 2:
            continue
        seen = set()
        for c in cs:
            if c.value in seen:
                continue
            seen.add(c.value)
            out.append(Finding(
                code="C1_numeric_conflict",
                severity="high",
                sentence_index=c.sentence_index,
                span=c.span,
                message=f"属性 {attr} 在文中出现 {len(uniq)} 个不同数值：{uniq[:5]}",
                evidence=f"「{c.text[:160]}」",
                extra={"attr": attr, "values": uniq[:5]},
            ))
    return out


def check_opening_pronoun(sentences: list[Sentence]) -> list[Finding]:
    """C2：开篇代词无先行语。

    只查前 3 句，且只在前文没有任何名词候选时报。
    这条检查刻意做得很窄——宽版本（检查任意代词）误报率高到没法用，
    而"文章一开头就是 It is widely known that..." 是真实存在的续写缺陷。
    """
    out = []
    for i, s in enumerate(sentences[:3]):
        toks = tokenize(s.text)
        if not toks:
            continue
        head = toks[0]
        if head not in OPENING_PRONOUNS:
            continue
        prev_nouns = [] if i == 0 else _nouns(sentences[i - 1].text)
        if prev_nouns:
            continue
        out.append(Finding(
            code="C2_dangling_reference",
            severity="high" if i == 0 else "medium",
            sentence_index=i,
            span=(s.start, s.end),
            message=f"第 {i + 1} 句以「{head}」开头，但前文没有可指代的名词",
            evidence=f"「{s.text.strip()[:140]}」",
        ))
    return out


def check_empty_causality(sentences: list[Sentence]) -> list[Finding]:
    """C3：因果连接词所在句与前句无共享实词。"""
    out = []
    for i in range(1, len(sentences)):
        low = sentences[i].text.lower()
        hit = next((c for c in CAUSAL if c in low), None)
        if not hit:
            continue
        a = set(_content_words(sentences[i - 1].text))
        b = set(_content_words(sentences[i].text))
        if a & b:
            continue
        out.append(Finding(
            code="C3_empty_causality",
            severity="medium",
            sentence_index=i,
            span=(sentences[i].start, sentences[i].end),
            message=f"用了「{hit}」但前后句没有共享实词，因果可能悬空",
            evidence=f"「{sentences[i].text.strip()[:150]}」",
        ))
    return out


# 只取"强全称"：限定词用法（each/every/any/whole）不算过度概括
STRONG_UNIVERSALS = {
    "all", "everything", "everyone", "everybody", "always", "never", "none",
    "invariably", "universally", "所有", "一切", "总是", "从来不", "全都", "任何",
}
# 中文按字切分，"所有"这类双字词在 token 层匹配不到，改用原文子串
STRONG_ZH = ["所有", "一切", "总是", "从来不", "全都", "任何", "无一例外"]

SCOPE_LIMITERS = {"this study", "our data", "our corpus", "in this paper",
                  "among", "within", "本研究", "本次", "本文", "在本"}


def check_unhedged_universal(sentences: list[Sentence], claims: list[Claim]) -> list[Finding]:
    """C4：强全称量词 + 同句无数值/来源/范围限定 → 过度概括。"""
    out = []
    claim_sents = {c.sentence_index: c.has_source for c in claims}
    for s in sentences:
        toks = tokenize(s.text)
        hits = [t for t in toks if t in STRONG_UNIVERSALS]
        hits += [w for w in STRONG_ZH if w in s.text]
        if not hits:
            continue
        has_num = s.index in claim_sents
        has_src = claim_sents.get(s.index, False) or any(
            m in s.text.lower() for m in ("et al", "fig", "table", "来源", "据"))
        # A single support is enough to exempt the sentence: a number, an
        # explicit source, or a scope limiter. The earlier `and` required both
        # number and source and therefore flagged sourced universals with no
        # numeric claim in the same sentence.
        if has_num or has_src:
            continue
        if any(m in s.text.lower() for m in SCOPE_LIMITERS):
            continue
        out.append(Finding(
            code="C4_unhedged_universal",
            severity="medium" if not has_num else "info",
            sentence_index=s.index,
            span=(s.start, s.end),
            message=f"全称表达「{hits[0]}」没有数值或来源支撑",
            evidence=f"「{s.text.strip()[:150]}」",
        ))
    return out


def check_bare_numbers(sentences: list[Sentence], claims: list[Claim]) -> list[Finding]:
    """C5：精确数值但无来源标记——不是错，是"需要核"。"""
    out = []
    for c in claims:
        if c.has_source:
            continue
        if c.unit == "":
            continue
        out.append(Finding(
            code="C5_bare_number",
            severity="info",
            sentence_index=c.sentence_index,
            span=c.span,
            message=f"{c.attr} = {c.value}{c.unit}，未标注来源",
            evidence=f"「{c.text[:120]}」",
            extra={"attr": c.attr, "value": c.value, "unit": c.unit},
        ))
    return out


def _nouns(text: str) -> list[str]:
    """粗糙的名词候选：非停用词、非副词/分词结尾、长度>2。"""
    out = []
    for w in words_only(text):
        if w in STOP or len(w) <= 2:
            continue
        if w.endswith(("ly", "ing", "ed")):
            continue
        out.append(w)
    return out


def _content_words(text: str) -> list[str]:
    return [w for w in words_only(text) if w not in STOP and len(w) > 2]


def run_checks(text_or_sents) -> tuple[list[Finding], list[Claim]]:
    sentences = text_or_sents
    claims = extract_claims(sentences)
    findings: list[Finding] = []
    findings += check_numeric_conflict(sentences, claims)
    findings += check_opening_pronoun(sentences)
    findings += check_empty_causality(sentences)
    findings += check_unhedged_universal(sentences, claims)
    findings += check_bare_numbers(sentences, claims)
    findings.sort(key=lambda f: ({"high": 0, "medium": 1, "info": 2}[f.severity],
                                 f.sentence_index))
    return findings, claims
