"""报告输出：同一份结果，既能给机器读（JSON），也能给人读（Markdown）。

报告里必须有三样东西，缺一不可：
1. 每个发现对应的原文片段（证据）
2. 该发现是"确定"还是"启发式"（置信度来源）
3. 工具查不了什么（边界），否则用户会把"没报"当成"没问题"
"""

from __future__ import annotations

import json
from dataclasses import asdict

from .consistency import Finding, run_checks
from .features import extract
from .risk import CODE_LABEL, grade
from .segment import split_sentences

BOUNDARY = """\
本工具只做**文本内部**的一致性检查，不查事实真假。
"巴黎在欧洲"里如果把欧洲写成亚洲，它查不出来——那需要外部知识库。
同理，它无法判断引用是否存在、数据是否被篡改。
把"没有高危发现"理解为"这段文字没有明显自相矛盾"，而不是"这段文字是真的"。\
"""


def analyze(text: str) -> dict:
    sents = split_sentences(text)
    feats = extract(text, sents)
    findings, claims = run_checks(sents)
    risk = grade(findings, feats)
    long_frags = sum(1 for s in sents if len(s.text.split()) > 80)
    return {
        "warnings": ([f"检测到 {long_frags} 个超长片段（>80 词），可能是图表文本，"
                      f"已跳过其中的数值抽取；建议改用正文纯文本"]
                     if long_frags else []),
        "features": feats.as_dict(),
        "risk": risk.as_dict(),
        "claims": [
            {"attr": c.attr, "value": c.value, "unit": c.unit,
             "sentence": c.sentence_index, "has_source": c.has_source}
            for c in claims
        ],
        "findings": [
            {"code": f.code, "label": CODE_LABEL.get(f.code, f.code),
             "severity": f.severity, "sentence": f.sentence_index,
             "message": f.message, "evidence": f.evidence}
            for f in findings
        ],
        "_objects": {"findings": findings, "sentences": sents, "features": feats},
    }


def to_json(result: dict, indent: int = 2) -> str:
    clean = {k: v for k, v in result.items() if not k.startswith("_")}
    return json.dumps(clean, ensure_ascii=False, indent=indent)


def to_markdown(result: dict, source_name: str = "input") -> str:
    feats = result["features"]
    risk = result["risk"]
    findings = result["findings"]
    sents = result["_objects"]["sentences"]

    lines = [f"# 文本诊断报告：`{source_name}`", ""]
    band_cn = {"low": "低", "moderate": "中", "high": "高"}[risk["band"]]
    lines += [
        f"**风险分 {risk['score']} / 千词（{band_cn}风险）**　"
        f"句 {feats['n_sentences']}　词 {feats['n_tokens']}　"
        f"高危 {risk['counts'].get('C1_numeric_conflict', 0)} 条", ""
    ]

    lines += ["## 一、发现", ""]
    if not findings:
        lines += ["未发现明显问题。注意：这不等于文本正确，见文末边界说明。", ""]
    else:
        for i, f in enumerate(findings, 1):
            s = sents[f["sentence"]] if f["sentence"] < len(sents) else None
            loc = f"第 {f['sentence'] + 1} 句" if s else "—"
            lines += [
                f"**{i}. [{f['severity']}] {f['label']}**（{loc}）",
                "",
                f"- 判断：{f['message']}",
                f"- 证据：{f['evidence']}",
                "",
            ]

    lines += ["## 二、文本画像", ""]
    lines += ["| 指标 | 值 | 说明 |", "|---|---|---|"]
    rows = [
        ("TTR", feats["ttr"], "类/形符比，越低越重复"),
        ("MTLD", feats["mtld"], "长度无关的词汇多样性"),
        ("平均句长", feats["mean_sentence_len"], "词/句"),
        ("句长标准差", feats["sd_sentence_len"], "越低越单调"),
        ("模糊限定语/千词", feats["hedge_per_k"], "话语留后路的密度"),
        ("全称量词/千词", feats["universal_per_k"], "过度概括倾向"),
        ("名词化比例", feats["nominalization_ratio"], "学术语体强度"),
        ("数值密度/千词", feats["numeric_density_per_k"], "可核查点密度"),
    ]
    for name, val, note in rows:
        lines.append(f"| {name} | {val} | {note} |")
    lines.append("")

    if feats["repetitions"]:
        rep = "、".join(f"{w}×{c}" for w, c in feats["repetitions"])
        lines += [f"高频重复词：{rep}", ""]

    claims = result["claims"]
    if claims:
        lines += ["## 三、抽取到的数值声称", "",
                  "| 属性 | 值 | 是否标注来源 | 句号 |", "|---|---|---|---|"]
        for c in claims[:20]:
            lines.append(f"| {c['attr']} | {c['value']} {c['unit']} | "
                         f"{'是' if c['has_source'] else '否'} | {c['sentence'] + 1} |")
        lines.append("")

    lines += ["## 四、边界", "", BOUNDARY, ""]
    return "\n".join(lines)
