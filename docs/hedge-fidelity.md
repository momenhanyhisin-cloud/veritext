# 跨文本保真度：hedge 保留与因果升级

`veritext check` 检查一段文本内部的矛盾。`veritext fidelity` 比较两段文本：源文本与摘要、改写或模型总结。它只做词面统计，不做句对齐，也不判断语义真假。

## 为什么加这个

Isch 等（2026）给出两组数字。第一，在 100 篇横断面文章中，摘要只含描述性表述时，仍有 44% 的文章在正文出现无 hedge 的匹配因果句；摘要为条件或隐含因果时是 72%，摘要为直接因果时是 100%。第二，五个模型对 100 篇文章各生成 100 条摘要（四种提示共 2,000 条），基础提示下 GPT-4.1 的摘要 99.3% 含因果主张；即便是“谨慎”提示，也没有把因果语言降到零。

这说明一个文本可以写得很小心，而它的摘要或二次总结更强。`check` 看不到这种跨文本漂移，所以新增 `fidelity`。

## 两个指标

- **hedge 密度**：每千词中模糊限制语的数量。词表沿用 `features.HEDGES`，并补充多词英文短语与多字中文词的子串计数。
- **因果动词密度**：每千词中因果动词的数量。词表是 `fidelity.CAUSAL_VERBS` 与 `CAUSAL_ZH`，只收常见及物因果动词（cause、increase、reduce、lead、affect、导致、提高、降低等）。

由两者得到两个比值：

- **hedge 比** = 派生文本 hedge 密度 ÷ 源文本 hedge 密度。小于 1 表示派生文本的 hedge 变稀。
- **因果比** = 派生文本因果动词密度 ÷ 源文本因果动词密度。大于 1 表示派生文本的因果动词变密。

源文本没有 hedge 或没有因果动词时，比值返回 `null`，不强行算成 0 或无穷大。

## 怎么读

- hedge 比明显小于 1、同时因果比明显大于 1：提示“模糊限制语丢失”或“关联升级为因果”，需要人工看句子。
- 两个比值接近 1：只说明词面密度相近，不证明保真；改写可以换词而不换强度。
- 因果比高但 hedge 比不低：可能是源文本本来就多因果动词，也可能摘要保留了 hedge；不要只看一个比值。

**边界**：这是词面红旗，不是主张级判断。它不比较句子是否一一对应，不识别被动句、名词化因果（如“the effect of X on Y”）以及中文里的“使得”“让”等使役结构。要得到主张级指标，需要先做句对齐与四类标注（描述、关联、条件因果、直接因果）；Isch 等（2026）报告四分类人工一致性 α=.67，二分“有无因果”α=.86，所以二分类比四分类稳。

## 命令

```bash
python -m veritext fidelity source.txt summary.txt
python -m veritext fidelity source.txt summary.txt --json
```

## 来源

- Isch, C., Dörr, T., Fasching, N., Jennings, G., & Watts, D. J. (2026). *Quantifying the prevalence and impact of overreaching causal claims in social science*. Nature Human Behaviour. DOI: 10.1038/s41562-026-02553-x.（P5）
- Choi, J., Li, D., & Macciocchi, D. (2026). *Human Capital Disclosure and Labor Market Outcomes: Evidence from Regulation S-K*. Journal of Accounting Research, 64(4), 1685–1725. DOI: 10.1111/1475-679x.70036.（P6）
