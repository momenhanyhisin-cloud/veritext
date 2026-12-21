# VeriText

**An auditable consistency checker for English and Chinese text.** Give it a paragraph; it finds internal contradictions, dangling references, empty causality, and unsupported universals — and every finding points back to the exact sentence in the source.

No model weights, no tokenizer downloads, no dictionaries. Pure Python standard library — not even numpy. Clone and run.

```bash
python -m veritext check your_text.txt          # Markdown report
python -m veritext check your_text.txt --json   # machine-readable output
python -m veritext fidelity source.txt summary.txt  # hedge/causal density comparison
python -m veritext eval                         # controlled-injection evaluation
python -m unittest discover -s tests            # 20 regression tests
```

中文说明见 [README.md](README.md)。

## What it checks

| Check | What it catches | Confidence |
|---|---|---|
| C1 numeric conflict | Same attribute reported with two different values in the same scope | High. Claims are grouped by data split (test/dev/train); cross-split values are not flagged |
| C2 dangling reference | Text opens with It / This / 它 with no possible antecedent | High. Only the first 3 sentences, and only when no noun candidate exists |
| C3 empty causality | because / therefore / 因此 used, but the two clauses share no content word | Medium. Heuristic; false positives exist |
| C4 unsupported universal | all / always / never / 所有 / 一切 with no number, source, or scope limiter in the sentence | Medium-high. Only strong universals; distributive each/every is exempt |
| C5 bare number | Precise number with no source marker anywhere | Low. Informational only; excluded from the risk score |

Every finding carries two things: **the source fragment** and **the sentence index**. No evidence, no finding.

## What it does NOT check

- **Factual truth.** Write "Paris is in Asia" and it will not notice — that needs an external knowledge base.
- **Whether a citation exists.** It can see "this number has no source", not whether the source is fabricated.
- **Semantic logic.** It compares surface word overlap, not true entailment.

Read "no high-severity findings" as **"this text has no obvious internal contradiction"**, not "this text is correct". Every report prints this boundary statement at the end.

## Evaluation (reproducible)

Method: **controlled injection**. Six clean texts of different genres (abstract, method, results, project description, explainer, Chinese) get known defects injected at known positions. Ground truth is known by construction, so precision and recall are computed cleanly.

| Check | Injected | Hit | Recall | Precision | F1 |
|---|---|---|---|---|---|
| C1 numeric conflict | 6 | 6 | 1.00 | 1.00 | 1.00 |
| C2 dangling reference | 6 | 6 | 1.00 | 1.00 | 1.00 |
| C3 empty causality | 6 | 6 | 1.00 | 0.86 | 0.92 |
| C4 unsupported universal | 6 | 6 | 1.00 | 1.00 | 1.00 |

- 24 injected cases; baseline false positives on clean texts (non-info): **2**
- **6 adversarial negatives** (look like defects, are normal writing): **0 false positives**

The adversarial negatives are the most important part of this table:

1. "accuracy 0.91 on the test set, 0.83 on the development set" — cross-split comparison, must not flag
2. "All models in this study were trained on one corpus" — scope-limited, must not flag
3. "The parser runs fast. It handles long input." — normal anaphora, must not flag
4. "Each sentence is tagged" — distributive use, must not flag
5. "As reported in Table 3, the accuracy is 0.87" — sourced, must not flag
6. "As reported in Table 3, all models were trained on one corpus." — a sourced universal, must not flag (fixes the C4 logic bug that required both a number and a source)

**Honest limitation**: injected defects are hand-constructed typical shapes. Real LLM errors are subtler, so the 1.00 recall above is an **upper bound**, not an expectation on real-world text. C3's 0.86 precision also shows that this kind of semantic judgement is inherently the weak spot.

## Three design decisions

**Why rules, not a model.**
The value of this tool is *auditability* — every step points back to the source and can be re-checked by a human. Rules can do that; a black-box classifier cannot. Rules also run on any machine, no GPU required.

**Why one-to-one numeric matching.**
A sentence often holds several numbers and several attribute words: "Across 17 sequences, 13 events cover 3.1 % of the frames". Claiming every number for every attribute in a window produces absurd "conflicts" like *sequences has values 17 and 3.1*. Greedy one-to-one matching by distance removes them (see `tests/test_basic.py::test_one_to_one_matching_avoids_false_conflict`).

**Why data-split scoping.**
"test 0.91 / dev 0.83" is standard scientific writing. Without scope tags, normal papers get flagged as high-risk — this bug actually happened in this project, and was fixed by tagging each claim with its scope.

## PDF input needs cleaning first

Raw PDF text carries line numbers, headers, and figure fragments. Checking it uncleaned yields conclusions like "loss has 7 different values" — those numbers were frame indices 192, 216, 240 from a figure.

`preprocess.clean()` does four things: strip 3-digit line numbers, strip headers, rejoin hard-wrapped sentences, collapse whitespace. On by default; `--no-clean` disables it.

Also, "sentences" longer than 80 words are almost always figure fragments; no numbers are extracted from them, and the report states how many such fragments were skipped.

## Layout

```
veritext/
  segment.py      sentence splitting (abbreviation table + decimal protection), tokenization (CJK by character)
  features.py     TTR / MTLD / sentence-length distribution / hedge & universal density / nominalization
  claims.py       numeric claim extraction: greedy one-to-one matching + scope tags
  consistency.py  the five checks
  risk.py         risk score (info excluded) and bands
  report.py       Markdown / JSON reports
  preprocess.py   PDF text cleaning
  evaluate.py     controlled injection + adversarial negatives
tests/test_basic.py
examples/         sample inputs (every report below regenerates from these)
results/          sample reports + evaluation output
```

## Sample reports (inputs included)

- `results/abstract_sample.md` ← `examples/abstract.txt`: a normal academic abstract → risk 0, no findings (the "nDCG from 0.412 to 0.487" comparison is correctly exempted)
- `results/zh_sample.md` ← `examples/zh_sample.txt`: a Chinese research blurb → catches "所有学生都认为" (unsupported universal) and "因此……可以推广" (empty causality)

Regenerate either one with:

```bash
python -m veritext check examples/zh_sample.txt --no-clean
```

## Next steps

In order of expected payoff:

1. **Semantic judgement for C3.** Currently surface word overlap; embedding similarity would cut false positives but introduces a model dependency — a trade-off to weigh.
2. **Citation–claim alignment.** Pair markers like [12] with the claims they are supposed to support. Motivation: Matthew Lease's keynote at the PSO 2024 AI Conference (Understanding Responsible AI) — RAG makes evidence checkable, but retrieved material must actually support the claim; a source link alone does not make an answer reliable. The Oxford–UN AI & Law course materials frame the same point as a duty: verification cannot be delegated to the AI; accuracy remains the submitter's responsibility (course-material framing).
3. **Browser extension or API.**

## Related

[bias-lens](https://github.com/momenhanyhisin-cloud/bias-lens) — a counterfactual style audit of AI-text detectors. Same philosophy: audit the checker, show the evidence, state the limits.

## License

MIT. Sample texts in `examples/` are original writing released with the repo.