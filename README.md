# VeriText

[![ci](https://github.com/momenhanyhisin-cloud/veritext/actions/workflows/ci.yml/badge.svg)](https://github.com/momenhanyhisin-cloud/veritext/actions/workflows/ci.yml)

**可审计的文本一致性诊断工具**：给它一段英文或中文，它找出文本内部自相矛盾、指代悬空、因果落空、无据全称的地方，并给出原文位置作为证据。

不依赖任何模型权重、分词器或词典下载。`numpy` 都不用，纯标准库，clone 下来就能跑。

```bash
python -m veritext check your_text.txt          # 出 Markdown 报告
python -m veritext check your_text.txt --json   # 出机器可读结果
python -m veritext fidelity source.txt summary.txt  # 比较源文本与摘要的 hedge/因果动词密度
python -m veritext eval                         # 跑受控注入评测
python -m veritext attention-audit examples/attention_record.json  # 校验 V-A1–V-A5
python -m unittest discover -s tests            # 26 个回归测试
```

## 它查什么

| 检查 | 抓的是什么 | 置信度来源 |
|---|---|---|
| C1 数值冲突 | 同一属性在同一语境里出现两个不同数值 | 高。按数据划分（test/dev/train）分组，跨划分的多值不报 |
| C2 悬空指称 | 文章开头就以 It / This / 它 起句，前文没有可指代的名词 | 高。只看前 3 句，且要求前文无名词候选 |
| C3 空因果 | 用了 because / therefore / 因此，但前后句没有共享实词 | 中。启发式，会有误报 |
| C4 无据全称 | all / always / never / 所有 / 一切 + 同句无数值、无来源、无范围限定 | 中高。只看强全称，each/every 这类限定用法不算 |
| C5 裸数值 | 精确数值但全文没有来源标记 | 低。只作提示，不计入风险分 |

每条发现都带两样东西：**原文片段**和**它在第几句**。没有证据的判断一律不出。

## 它不查什么

- **事实真假**。把"巴黎在欧洲"写成"巴黎在亚洲"，它看不出来——那需要外部知识库。
- **引用是否存在**。它只能看出"这里有个数字没标来源"，看不出那个来源是不是编的。
- **语义层面的逻辑**。它比的是词面共享，不是真正的语义蕴含。

把"没有高危发现"理解为**"这段文字没有明显自相矛盾"**，不是"这段文字是对的"。报告末尾也会印这段话。

## 跨文本保真度

`fidelity` 比较源文本与派生文本（摘要、改写、模型总结），报告 hedge 密度、因果动词密度及其比值。它是词面红旗，不做语义判断。报告会声明分母单位（`word` / `char` / `mixed`）；跨语言或混合文本会打印单位警告，提示密度不可直接比较。指标定义、读法与边界见 [`docs/hedge-fidelity.md`](docs/hedge-fidelity.md)。

C2/C3/C4 的话语层修正建议——指代类型、隐式因果、主张/前提区分，以及验证方案——见 [`docs/discourse-diagnostics.md`](docs/discourse-diagnostics.md)。它是设计注记，不是新功能。

解释忠实度的边界——思维链可能只是事后合理化、定义—应用分离，以及规则引擎能查与不能查的三层区分——见 [`docs/explanation-faithfulness.md`](docs/explanation-faithfulness.md)。它同样是设计注记，不是新功能。

反义三型（渐进／互补／相对，据《语言学纲要》第五版核对）与三处可比性缺口：C1 只抓数值、漏掉互补反义的极性冲突；`fidelity` 的报告已声明分母单位（word/char/mixed）并对跨语言或混合文本打印单位警告，但密度本身仍不可直接相减；TTR/MTLD 缺类型口径声明。见 [`docs/antonymy-and-unit-granularity.md`](docs/antonymy-and-unit-granularity.md)。这是设计注记与两处缺陷报告，不是新功能。

一篇关于**注意力权重与保真度**的设计注记——为什么 softmax 权重是分配不是证据、因果掩码是模型定义不是解释、KV Cache 与 FlashAttention 不改变数学结果，并给出 V-A1–V-A5 的干预检验字段——见 [`docs/attention-weights-and-fidelity.md`](docs/attention-weights-and-fidelity.md)。字段已实现为 `python -m veritext attention-audit`；仍不引入模型依赖。

把文档当序列：逐句指标的 ACF、趋势强度与滑动窗口 KL 突变，以及密度的基准刻度（V1、V2 两条提案）见 [`docs/sequence-diagnostics-and-scaled-density.md`](docs/sequence-diagnostics-and-scaled-density.md)。这是设计注记与报告口径提案，不是新功能。

困惑度、下一词概率与校准——为什么平均负对数似然取指数是困惑度、困惑度横比的四个硬条件、以及为什么概率高不等于有把握——见 [`docs/perplexity-probability-calibration.md`](docs/perplexity-probability-calibration.md)。这是口径提案，不是新功能。

词向量、注意力与 SVD——余弦只量方向、注意力权重不是置信概率、低秩截断有损与条件数——见 [`docs/embedding-geometry-and-svd.md`](docs/embedding-geometry-and-svd.md)。这是设计注记，不是新功能。

概率论口径——四种收敛的强弱关系、弱/强大数定律、中心极限定理的条件、特征函数与 Berry–Esseen，以及 p 值、置信区间、相关系数、困惑度的常见误读——见 [`docs/probability-convergence-and-limit-theorems.md`](docs/probability-convergence-and-limit-theorems.md)。这是报告口径提案，不是新功能。

多模态内容互补与测量边界——QCC-DML 的图文互补、帖子质量、来源可信度、购买唤起得分与 PEF，以及“互补不是两模态都有”“质量是二维的”“聚合层要重验”三条可迁移经验——见 [`docs/multimodal-content-complementarity-and-measurement.md`](docs/multimodal-content-complementarity-and-measurement.md)。这是设计注记，不是新功能。

分类指标、重抽样与潜结构解释边界——为什么 9:1 不平衡下准确率失真、交叉验证要按文档分组、混合模型与 PCA 轴不能直接命名为错误类型，以及 V-C1–V-C5 评测清单——见 [`docs/classification-and-latent-structure-boundaries.md`](docs/classification-and-latent-structure-boundaries.md)。这是设计注记，不是新功能。

## 评测（可复现）

方法：**受控注入**。准备 6 段不同体裁的干净文本（学术摘要、方法说明、结果报告、项目描述、科普、中文），把已知缺陷埋进去，看能不能抓到。真相是已知的，所以 precision 和 recall 都算得干净。

| 检查项 | 注入 | 命中 | 召回 | 精确 | F1 |
|---|---|---|---|---|---|
| C1 数值冲突 | 6 | 6 | 1.00 | 1.00 | 1.00 |
| C2 悬空指称 | 6 | 6 | 1.00 | 1.00 | 1.00 |
| C3 空因果 | 6 | 6 | 1.00 | 0.86 | 0.92 |
| C4 无据全称 | 6 | 6 | 1.00 | 1.00 | 1.00 |

- 24 个注入用例，干净文本上的基线误报（非 info）**2 条**
- **6 条对抗负例**（读起来像缺陷、其实是正常写作），误报 **0 条**

对抗负例是这张表里最重要的部分。它包含：

1. "accuracy 0.91 on the test set, 0.83 on the development set"——跨划分对比，不该报
2. "All models in this study were trained on one corpus"——有范围限定，不该报
3. "The parser runs fast. It handles long input."——正常指代，不该报
4. "Each sentence is tagged"——限定用法，不该报
5. "As reported in Table 3, the accuracy is 0.87"——有来源，不该报
6. "As reported in Table 3, all models were trained on one corpus."——有来源的全称，不该报（修复 C4 原先要求“数值且有来源”才豁免的逻辑错误）

**必须说清的局限**：注入的是"人工构造的典型形态"，真实 LLM 的错误更隐蔽。所以上面 1.00 的召回是**上界**，不是真实场景的期望值。C3 的 0.86 精确率也说明这类语义判断本身就是弱项。

## 三个设计取舍

**为什么全用规则，不用模型。**
因为这个工具的价值是"可审计"——每一步能指回原文、能被人复核。规则做得到，黑箱分类器做不到。而且规则版可以在任何机器上跑，不必等 GPU。

**为什么数值要一对一匹配。**
一句里常有好几个数和好几个属性词："Across 17 sequences, 13 events cover 3.1 % of the frames"。如果窗口内全认领，就会得出"sequences 有 17 和 3.1 两个值"这种荒唐结论。改成按距离排序贪心一对一之后，这类假冲突消失（见 `tests/test_basic.py::test_one_to_one_matching_avoids_false_conflict`）。

**为什么要分数据划分。**
论文里"test 0.91 / dev 0.83"是标准写法。不做 scope 区分，正常论文会被判成高危——这个 bug 在本项目里真实发生过，后来靠给 claim 打 scope 标签修掉。

## PDF 输入要先洗

PDF 直出的文本带行号、页眉、图表碎片。不洗就检测，会得到"loss 有 7 个不同取值"这种结论——那些数字其实是图里的帧号 192、216、240。

`preprocess.clean()` 做四件事：去三位行号、去页眉、接回被硬换行截断的句子、压缩空白。默认开启，`--no-clean` 可关。

另外，超过 80 词的"句子"几乎都是图表碎片，其中的数值一律不抽，报告里会提示有几个这样的片段。

## 目录

```
veritext/
  segment.py      切句（缩写表 + 小数点保护）、切词（中文按字）
  features.py     TTR / MTLD / 句长分布 / hedge 与全称量词密度 / 名词化比例
  claims.py       数值声称抽取：一对一贪心匹配 + scope 标注
  consistency.py  五条检查
  fidelity.py     跨文本 hedge 与因果动词密度比较
  risk.py         风险分（info 不计入）与分档
  report.py       Markdown / JSON 报告
  preprocess.py   PDF 文本清洗
  evaluate.py     受控注入 + 对抗负例
docs/
  hedge-fidelity.md  跨文本保真度的指标、读法与边界
  discourse-diagnostics.md  C2/C3/C4 的话语层修正建议
  explanation-faithfulness.md  解释忠实度的边界与提案
  antonymy-and-unit-granularity.md  反义三型、单位口径与可比性缺口
  sequence-diagnostics-and-scaled-density.md  文本当序列：自相关、突变与密度刻度
  perplexity-probability-calibration.md  困惑度、下一词概率与校准的口径
  embedding-geometry-and-svd.md  词向量几何、注意力与低秩截断
  probability-convergence-and-limit-theorems.md  概率论口径、收敛与极限定理的常见误读
  multimodal-content-complementarity-and-measurement.md  多模态互补、帖子质量与聚合边界
  attention-weights-and-fidelity.md  注意力权重、保真度与证据边界
  classification-and-latent-structure-boundaries.md  分类指标、重抽样与潜结构边界
  attention-state-and-decoding-boundaries.md  注意力、状态与解码边界
  generalization-claims-and-evidence-boundaries.md  泛化声明、样本量与证据边界
tests/
  test_basic.py   16 个检查回归
  test_fidelity.py 4 个保真度测试
examples/         样例输入（下面每份报告都由它们重生成）
results/          样例报告 + 评测结果
```

## 样例报告（输入随仓库提供）

- `results/abstract_sample.md` ← `examples/abstract.txt`：一段正常学术摘要 → 风险分 0，无发现（"nDCG from 0.412 to 0.487"的对比写法被正确豁免）
- `results/zh_sample.md` ← `examples/zh_sample.txt`：一段中文研究说明 → 抓到"所有学生都认为"（无据全称）和"因此……可以推广"（空因果）

任何一份都可以一键重生成：

```bash
python -m veritext check examples/zh_sample.txt --no-clean
```

A note on **representations, weights and coordinate boundaries** — why characters and weight multisets are invariant under basis change and relabeling, why per-head and per-neuron values are coordinate reports, and what a representation-level claim must state — is in [`docs/representations-weights-and-coordinate-boundaries.md`](docs/representations-weights-and-coordinate-boundaries.md). It proposes V-RP1–V-RP4 and adds no checker.

A note on **generalization claims and evidence boundaries** — why a sample description, a confidence interval, a worst-case bound and a population claim are not interchangeable, why selection on the same validation set changes the warrant, and what a sentence using "generalizes" must state — is in [`docs/generalization-claims-and-evidence-boundaries.md`](docs/generalization-claims-and-evidence-boundaries.md). It proposes V-GB1–V-GB4 and adds no checker.

A note on **metrics, sampling and claim scope** — why discrimination (AUC), calibration, ranking, perplexity and robustness answer different questions, why the independent unit may be the topic pair rather than the row, and how aggregation and selection change what a score can claim — is in [`docs/metrics-sampling-and-claim-scope.md`](docs/metrics-sampling-and-claim-scope.md). It proposes V-GM1–V-GM4 and adds no checker.

## 下一步

按收益排序：

1. **补 C3 的语义判断**。现在是词面共享，改用 embedding 相似度能明显降误报，但会引入模型依赖，要权衡。
2. **加"引用-论断对齐"**。把 [12] 这类引用标记与论断配对，看引用是否真的支撑它。动机来自 Matthew Lease 在 PSO 2024 AI Conference 主旨演讲（Understanding Responsible AI）中的论点：RAG 能引入新信息、便于检查证据，但被检索材料必须真正支撑主张——仅有来源链接不等于回答可靠。牛津—联合国 AI 法治课程材料把这表述为一条义务：核验不可委托给 AI，准确性始终是提交者的责任（课程材料口径）。
3. **把 fidelity 从密度升级到主张级**。需要句对齐与四类标注；四分类人工一致性低于二分，先做二分会更稳。
4. **做成浏览器插件或 API**。

A design note on **attention, state and decoding boundaries** — why attention weights are routing rather than explanation, why FlashAttention is exact while sliding-window attention is not, why KV cache adds no context, why a fixed recurrent state has a bit-capacity limit, and why decoding parameters must be reported with any generated sample — is in [`docs/attention-state-and-decoding-boundaries.md`](docs/attention-state-and-decoding-boundaries.md). It adds no checker and changes no existing result.

## 相关项目

[bias-lens](https://github.com/momenhanyhisin-cloud/bias-lens)——AI 文本检测器的反事实风格审计。同一套理念：审计检查器本身、给出证据、写明局限。

English version: [README.en.md](README.en.md)

## License

MIT。`examples/` 中的样例文本为原创，随仓库一同发布。
