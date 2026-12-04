"""输入清洗：PDF 直出的文本必须先洗，否则行号会被当成数值。

这是工程上最容易被忽略、又最致命的一步。CVPR 模板每行都带三位行号，
直接检测会得到"loss 有 7 个不同取值"这种荒谬结论——那些数字是 192、216、240，
其实是图里的帧号。

清洗分四步，每一步都可关闭，但默认全开：
1. 去掉行首行号（001 / 012 这种三位的）
2. 去掉页眉页脚与版权行
3. 把被硬换行截断的句子接回去
4. 压缩多余空白
"""

from __future__ import annotations

import re

_HEADER = re.compile(
    r"(?im)^\s*(CVPR\s+20\d\d\s+Submission.*|CONFIDENTIAL\s+REVIEW\s+COPY.*|"
    r"Proceedings\s+of\s+the\s+IEEE.*|Preprint.*|Under\s+review.*)\s*$"
)
_LINENO = re.compile(r"(?m)^\s*(\d{1,3})\s{2,}")
_LINENO_INLINE = re.compile(r"\s{2,}\d{1,3}\s{2,}")
_SOFTBREAK = re.compile(r"(?<=[a-z,;:])\n\s*(?=[a-z(])")
_MULTISPACE = re.compile(r"[ \t]{2,}")


def clean(text: str, strip_lineno: bool = True, strip_header: bool = True,
          join_breaks: bool = True) -> str:
    if strip_header:
        text = _HEADER.sub("", text)
    if strip_lineno:
        text = _LINENO.sub("\n", text)
        text = _LINENO_INLINE.sub(" ", text)
    if join_breaks:
        text = _SOFTBREAK.sub(" ", text)
    text = _MULTISPACE.sub(" ", text)
    return text.strip()


def strip_references(text: str) -> str:
    """砍掉参考文献之后的部分——那里的数字和年份全是噪声。"""
    m = re.search(r"(?im)^\s*(References|REFERENCES|参考文献)\s*$", text)
    return text[:m.start()] if m else text
