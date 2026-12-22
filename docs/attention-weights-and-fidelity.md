# 注意力权重、保真度与“文本证据”的边界

本篇是设计注记，不改规则、不改任何评测数字。资料来源：jshn9515《Deep Learning Notes》第 9–11、18 章（K745–K753、K759–K761）；A. Jentzen 等《Mathematical Introduction to Deep Learning》第 10–11 章（K713–K715）。页码均为 PDF 页。

## 一、四个容易混为一谈的对象

| 对象 | 它是什么 | 它不是什么 |
|---|---|---|
| Softmax 权重 | 对一组分数做归一化，权重非负且和为 1 | 不是校准后的概率，也不是“重要性” |
| 缩放点积里的 √d_k | 控制点积方差、避免 softmax 饱和 | 不是置信度校准 |
| 因果掩码 | 定义位置 i 只能看 1…i | 不是解释；去掉它就是标签泄漏 |
| KV Cache / FlashAttention | 前者省重复计算，后者省显存 IO | 不改变模型可见范围，也不改变数学结果 |

《Deep Learning Notes》明确写出：Attention(Q,K,V)=softmax(QKᵀ/√d_k)V，d_k 大时点积方差变大，不缩放会让 softmax 饱和、梯度变小（K747）；没有位置编码时 Self-Attention 对输入置换等变，打乱顺序只会打乱输出（K748）；KV Cache 只缓存历史 K、V，Q 每一步新算（K749）；FlashAttention 用分块与 online softmax 省 HBM 读写，前向输出与标准注意力一致，反向重算中间量（K750–K751）。

## 二、为什么“看注意力权重”不能直接当“看证据”

1. **权重是路由，不是证据。** 权重回答“这一步把多少比例的信息从位置 j 取回”，不回答“位置 j 的内容是否真实、是否支持结论”。高权重可以落在虚词、冗余词或错误前提上。
2. **权重是输入相关的动态量。** 同一段文本换一个提示、换一层、换一个头，分布就变；把一次前向的权重当作文本的固定属性，等于把测量条件藏起来。
3. **归一化制造“总量守恒”的错觉。** 权重和恒为 1，所以减少一个位置的权重必然增加别的位置；这不是两个主张之间的证据强弱比较。
4. **注意力不是因果解释。** 即使某头强烈关注某词，也不能推出“去掉它会改变输出”。要作解释，需要做干预（替换/删除候选证据、比较输出变化），并报告基线与选择规则。
5. **实现细节不等于数学对象。** FlashAttention 的“等价”指前向数学结果一致；反向重算、分块顺序会改变浮点误差和速度，不应把速度差异写成“模型更关注某些词”。

## 三、对 veritext 的接口

veritext 的检查对象是文本内部的数值冲突、悬空指代、空因果与无依据全称。它不读取注意力权重，也不应把“模型注意力高”当作外部来源。若未来接入模型生成的解释，至少需要以下字段：

- **V-A1 层/头/提示**：权重来自哪一层、哪个头、什么输入前缀；
- **V-A2 聚合方式**：单头、多头平均还是 rollout；rollout 的层间混合规则；
- **V-A3 归一化分母**：是否包含 padding、系统提示、特殊 token；
- **V-A4 干预检验**：删除/替换该片段后输出是否改变，改变了多少；
- **V-A5 反例基线**：随机片段、高频虚词、同长度无关片段的权重对照。

没有 V-A4 的“注意力归因”只能算描述性观察，不能写成“模型依据该证据判断”。

## 四、与已有文档的关系

- `docs/antonymy-and-unit-granularity.md` 讨论的是文本内部的单位与可比性；本篇讨论的是模型侧权重的解释边界，两者互补。
- `docs/embedding-geometry-and-svd.md` 讨论向量几何；注意力权重是 query–key 的相似度经 softmax 后的分配，不是嵌入空间的固定距离，不能直接把余弦相似度结论搬过来。
- 本仓库当前仍是纯标准库规则检查器，没有引入任何模型依赖。

## 五、落地：`python -m veritext attention-audit`

V-A1–V-A5 现在是一个可执行的门（`veritext/attention_audit.py`）：

```bash
python -m veritext attention-audit examples/attention_record.json
```

记录必须带 `claim`、`model`、`layers`/`heads`、`prompt`、`aggregation`（single / mean / rollout；rollout 还须 `rollout_rule`）、`normalization`、`intervention`（`method`、有限数值的 `effect`、`metric`）以及至少两条不同的 `baselines`。缺任何一项退出码 1；坏 JSON 退出码 2；全齐退出码 0。它只检查“这条注意力归因是否具备可复核条件”，不检查归因是否正确。
