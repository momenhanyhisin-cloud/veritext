"""命令行入口：python -m veritext <command>"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .attention_audit import audit_file as audit_attention, render as attention_render
from .evaluate import evaluate
from .fidelity import compare as compare_fidelity, to_markdown as fidelity_markdown
from .preprocess import clean, strip_references
from .report import analyze, to_json, to_markdown


def cmd_check(args) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"找不到文件：{path}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not args.no_clean:
        text = strip_references(text)
        text = clean(text)
    result = analyze(text)
    if args.json:
        out = to_json(result)
    else:
        out = to_markdown(result, source_name=path.name)
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"已写入 {args.out}")
    else:
        print(out)
    return 0


def cmd_eval(args) -> int:
    res = evaluate(verbose=args.verbose)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print("受控注入评测（每类缺陷注入到 6 段不同体裁的干净文本）\n")
    print(f"{'检查项':32s} {'注入':>4s} {'命中':>4s} {'召回':>6s} {'精确':>6s} {'F1':>6s}")
    print("-" * 66)
    for code, s in res["scores"].items():
        print(f"{code:32s} {s['injected']:>4d} {s['hit']:>4d} "
              f"{s['recall']:>6.2f} {s['precision']:>6.2f} {s['f1']:>6.2f}")
    print("-" * 66)
    print(f"用例总数 {res['n_cases']}｜干净文本上的基线误报（非 info）"
          f"{res['baseline_false_positives_on_clean']} 条")
    return 0


def cmd_fidelity(args) -> int:
    src = Path(args.source)
    summary = Path(args.summary)
    for p in (src, summary):
        if not p.exists():
            print(f"找不到文件：{p}", file=sys.stderr)
            return 2
    rep = compare_fidelity(src.read_text(encoding="utf-8", errors="ignore"),
                           summary.read_text(encoding="utf-8", errors="ignore"))
    if args.json:
        print(json.dumps(rep.as_dict(), ensure_ascii=False, indent=2))
    else:
        out = fidelity_markdown(rep, source_name=src.name, summary_name=summary.name)
        if args.out:
            Path(args.out).write_text(out, encoding="utf-8")
            print(f"已写入 {args.out}")
        else:
            print(out)
    return 0


def cmd_attention_audit(args) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"找不到文件：{path}", file=sys.stderr)
        return 2
    try:
        rep = audit_attention(str(path))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(attention_render(rep))
    return 0 if rep["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="veritext", description="可审计的文本一致性诊断")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="检查一个文本文件")
    c.add_argument("file")
    c.add_argument("--json", action="store_true")
    c.add_argument("--out", help="写到文件而不是打印")
    c.add_argument("--no-clean", action="store_true",
                   help="不做 PDF 行号/页眉清洗（输入本身已是干净文本时用）")
    c.set_defaults(func=cmd_check)

    e = sub.add_parser("eval", help="跑受控注入评测")
    e.add_argument("--json", action="store_true")
    e.add_argument("--verbose", action="store_true")
    e.set_defaults(func=cmd_eval)

    f = sub.add_parser("fidelity", help="比较源文本与摘要的 hedge/因果动词密度（词面启发式）")
    f.add_argument("source")
    f.add_argument("summary")
    f.add_argument("--json", action="store_true")
    f.add_argument("--out", help="写到文件而不是打印")
    f.set_defaults(func=cmd_fidelity)

    aa = sub.add_parser("attention-audit", help="校验注意力归因记录是否包含 V-A1–V-A5")
    aa.add_argument("file")
    aa.add_argument("--json", action="store_true")
    aa.set_defaults(func=cmd_attention_audit)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
