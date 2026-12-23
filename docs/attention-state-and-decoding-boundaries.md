# Attention, state and decoding boundaries for text evidence

A design note for veritext, 2026-12-23. It is grounded in *Dive into Deep Learning* (2nd ed., 2026), units K860–K881, K846–K851, and adds **no checker, model call or measured result**. Existing fidelity checks, examples and tests are unchanged.

Veritext asks whether an AI output is faithful to its sources. Three mechanistic facts about Transformer language models limit what can be inferred from attention weights, context length and the model's internal state. This note separates what a log or probe can show from what it cannot.

## V-DL1 — Attention weights are routing, not an explanation

Attention weights are non-negative and sum to one, so the output is a convex combination of value vectors: a soft, differentiable lookup (D2L K860; p. 783). A high weight says information was mixed in; it does not say the output depended on that token, and a low weight does not say it was ignored. Induction heads — one head copies a previous token, a later head predicts the next — are evidence that a circuit exists for repeated sequences (K866; p. 847), not evidence that a generated claim is supported by a particular source sentence. To claim influence, use an intervention: ablate or replace the source span and check whether the output or score changes (see the existing causal-mask and probe notes).

## V-DL2 — "FlashAttention changes attention" is false; "attention is unchanged by sparsity" is also false

FlashAttention computes softmax attention exactly; it changes how the n×n matrix is tiled and recomputed in memory, not the mathematical result (D2L K864; p. 829). By contrast, sliding-window, sparse and linear attention alter which positions can interact or how the kernel is factorized (K865; p. 837). An audit must say which one it is measuring: an implementation detail with identical outputs, or a structural approximation with different outputs. For a sliding-window model, a token outside the window is not an available source even if the input file is long.

## V-DL3 — KV cache is not extra context

The KV cache stores past keys and values so that a decoder does not recompute the whole prefix at every step (D2L K868; p. 895). It changes memory and speed, not visibility: a causal mask already prevents tokens from seeing future positions, and cache does not widen the trained context window. Two models can share identical visible context and differ in what they can practically use because of cache size, truncation policy or positional encoding.

## V-DL4 — Position beyond the training length is extrapolation

RoPE rotates pairs of query and key dimensions by a position-dependent angle so that the dot product depends on relative displacement (D2L K863; p. 816). It does not guarantee that positions longer than those seen in training remain meaningful. Any audit of a long source should record the model's maximum trained context, the truncation or chunking policy, and whether a position-interpolation or sliding-window scheme was applied. A claim about "the whole document" is unsupported if only chunks were scored.

## V-DL5 — Recurrent state has a finite information budget

Recurrent and state-space models compress the prefix into a fixed-size state rather than keeping every token's key and value. If the state holds M numbers of b bits and the vocabulary has V tokens, storing k tokens without loss needs M b ≥ k log₂ V (D2L K876; p. 1043). This is a capacity statement, not a claim that every long-context task fails; it says that exact recall of arbitrary details cannot be assumed, and hybrid local/global memory is a deliberate trade. For evidence checking, a source detail omitted from the compressed state is not retrievable by simply pointing to it.

## V-DL6 — Decoding settings change the text and its scores

Temperature rescales logits, top-k keeps the k most probable tokens, top-p keeps the smallest set whose cumulative probability reaches p, and beam search keeps k prefixes; each changes the generated distribution (D2L K850–K851; pp. 651, 658). Perplexity is an average negative log-likelihood under a fixed tokenizer and preprocessing pipeline, so two models with different BPE vocabularies cannot be compared directly (K848; p. 615). Any faithfulness report that includes generated text should record decoding parameters, sampling seed and the number of outputs, otherwise another sample from the same model could reverse the result.

## Reporting fields

For each model under study, report: architecture family (attention, recurrent/SSM or hybrid), context window actually available, whether the implementation is exact or an approximation, position scheme, caching and truncation, decoding parameters, and the tokenizer used for any perplexity number. These fields do not by themselves show unfaithfulness; they say which evidence claim is licensed.