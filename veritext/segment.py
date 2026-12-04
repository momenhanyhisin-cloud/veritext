"""分段与切词：不依赖 nltk/spacy，规则自己写。

为什么自己写：这个工具要能在任何环境跑（没有模型权重、没有词典下载），
而且切分规则本身就是可审计的一部分——你能看到它为什么把这里切开。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# 常见缩写：后面即使接大写也不断句
ABBREV = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "etc",
    "e.g", "i.e", "eg", "ie", "fig", "figs", "eq", "eqs", "sec", "secs",
    "tab", "cf", "al", "approx", "no", "vol", "pp", "ref", "refs", "resp",
    "inc", "ltd", "co", "dept", "univ", "jan", "feb", "mar", "apr",
    "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
}

_SENT_END = {".", "!", "?", "。", "！", "？"}
_CLOSERS = set(".!?。！？\"'”’)）")
_WORD = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*|\d+(?:[.,]\d+)*|[\u4e00-\u9fff]")
_CJK = re.compile(r"[\u4e00-\u9fff]")
_TAIL_WORD = re.compile(r"([A-Za-z][A-Za-z.]*)\s*$")


@dataclass
class Sentence:
    text: str
    start: int          # 在原文中的字符起点
    end: int
    index: int          # 第几句（从 0 开始）


def split_sentences(text: str) -> list[Sentence]:
    """切句。英文按 .!?，中文按 。！？，对小数点和缩写做保护。"""
    out: list[Sentence] = []
    start = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in _SENT_END:
            # 小数点：两侧都是数字
            if ch == "." and 0 < i < n - 1 and text[i - 1].isdigit() and text[i + 1].isdigit():
                i += 1
                continue
            # 缩写：前一个词在缩写表里，或单字母首字母（如 "J. Smith"）
            if ch == ".":
                prev = _last_word(text, i).lower().rstrip(".")
                if prev in ABBREV or (len(prev) == 1 and prev.isalpha()):
                    i += 1
                    continue
            # 收句：吞掉连续收尾标点与右引号
            j = i + 1
            while j < n and text[j] in _CLOSERS:
                j += 1
            seg = text[start:j].strip()
            if seg:
                lead = len(text[start:j]) - len(text[start:j].lstrip())
                out.append(Sentence(seg, start + lead, j, len(out)))
            start = j
            i = j
            continue
        i += 1
    tail = text[start:].strip()
    if tail:
        lead = len(text[start:]) - len(text[start:].lstrip())
        out.append(Sentence(tail, start + lead, n, len(out)))
    return out


def _last_word(text: str, pos: int) -> str:
    m = _TAIL_WORD.search(text[:pos])
    return m.group(1) if m else ""


def tokenize(text: str) -> list[str]:
    """切词：英文按词、数字按数、中文按字。全部小写。"""
    return [t.lower() for t in _WORD.findall(text)]


def words_only(text: str) -> list[str]:
    """只保留英文词（去数字与标点），用于词汇多样性。"""
    return [t.lower() for t in _WORD.findall(text) if t.isalpha()]


def has_cjk(text: str) -> bool:
    return bool(_CJK.search(text))


def split_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
