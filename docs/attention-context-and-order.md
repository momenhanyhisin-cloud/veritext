# Attention, word order, and context boundaries for veritext audits

Source: Robert Ghrist, *The Mathematics of Machine Intelligence* (Chinese translation, 2026-12-22), ch. 39–40. PDF page numbers.

## What self-attention exchanges

For a sequence of token column vectors `X`, self-attention computes

`Q = W_Q X, K = W_K X, V = W_V X`, and `Attn(Q,K,V) = V softmax(K^T Q / sqrt(d))`.

With one query/key head, `Attn` is equivariant to token renumbering: replacing `X` by `X P` for a permutation matrix `P` gives `Attn(QP,KP,VP) = Attn(Q,K,V) P`. Every token attends to every other token unless masked (pp. 294–296, 301). The book draws the consequence: without position information, "hunter chases stag" and "stag chases hunter" are the same multiset of tokens and the attention layer cannot distinguish them.

## Where order comes from

- **Rotary position encoding** rotates query/key pairs by position. With rotation `R^i` at position `i`, the score becomes `k_j^T R^{i-j} q_i`, depending only on relative offset `i - j` (pp. 301–302).
- **Causal masking** sets future scores to `-inf` before softmax, so position `i` only sees tokens `1..i` (p. 304). This is what makes next-token training parallel and prevents copying the answer.
- **KV cache** stores keys/values already computed, so generating one more token costs O(n) per layer rather than recomputing the O(n^2 d) table (pp. 304–305).

## Audit implications for veritext

1. **Order rewrite is not a semantic-preserving edit.** If the audit compares source and model output, permutations that change actor/patient order are content changes. Token multiset comparison is not enough; sequence diagnostics must look at order and syntactic roles.
2. **A missing antecedent may be outside the window.** The model only sees the context actually passed to it. For each flagged coreference or discourse relation, record whether the antecedent is inside the window, truncated, or absent. Do not treat "model ignored it" as "model judged it irrelevant".
3. **Attention weights are not explanations.** The book notes attention weights are recomputed per input and discarded after the pass (p. 296); high weight does not by itself prove causal use. veritext should not use raw attention as a faithfulness score.
4. **Temperature and sqrt(d) scaling.** Attention logits are divided by `sqrt(d)` to keep them O(1); otherwise softmax saturates and gradients vanish (p. 295). This is an architectural detail, not evidence about discourse importance.

## What this document is not

This is a boundary note for audit terminology. veritext does not implement attention or train models; it audits text-level discourse properties. No code change is proposed.
