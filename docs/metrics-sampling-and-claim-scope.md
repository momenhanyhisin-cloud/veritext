# Metrics, sampling and claim scope

Source: Mehryar Mohri, Afshin Rostamizadeh and Ameet Talwalkar,
*Foundations of Machine Learning* (2nd ed., Chinese translation), ch. 2–10,
14–16; Philipp Petersen and Jakob Zech, *Mathematical Theory of Deep
Learning* (Chinese translation), ch. 14–16. PDF pages; knowledge units
K1087, K1091, K1101, K1107, K1129, K1143, K1150, K1160, K1230–K1233,
K1238. Supporting: K1097, K1099, K1225.

Status: design note only. It adds no checker and changes no existing result.

## One number, several questions

Text-consistency and language-quality work often reports one number as if it
answered all of these:

- **Discrimination**: can the score separate positives from negatives? AUC and
  ranking metrics answer this (K1143).
- **Calibration**: when the score says 0.8, is the frequency about 0.8?
  AUC is invariant to monotone rescaling, so it cannot answer calibration.
- **Ordering quality**: does the system rank relevant items above irrelevant
  ones? Ranking bounds depend on pair design and on the number of independent
  objects (K1140, K1143).
- **Robustness**: does a small semantic-preserving edit change the output?
  Lipschitz certificates are about a norm ball in input space (K1235–K1238),
  not about paraphrase or negation.

A high score on one axis does not imply a high score on another (V-GM1).

## Sampling units and dependence

- In a paired audit, the independent unit is the topic pair, not each
  generated text. Thirty texts from ten topics are repeated measures; a
  binomial interval over 30 rows understates uncertainty (K1087, K1101).
- In ranking, the unit is a preference pair `(x, x')`; pairs sharing an object
  are dependent. A bound that counts all pairs as independent is optimistic
  (K1140).
- In a probe suite, the unit is the item family (or minimal pair), not the
  token. A probe set of 60 tokens can be 60 rows and far fewer independent
  contrasts. Report both counts.
- A test set used for threshold selection is no longer a test set. If the same
  validation split is reused to choose the model, report it as selection data
  (K1101, K1233).

## Proposed reporting fields (V-GM1–V-GM4)

| Field | Question | Example answer |
|---|---|---|
| **V-GM1 metric family** | Is this discrimination, calibration, ranking, perplexity, or robustness? What loss/threshold? | “AUC (ranking); threshold-free; no calibration claim” |
| **V-GM2 sampling unit and effective n** | What is independent: topic pair, document, sentence, minimal pair? Are rows repeated measures? | “10 topic pairs; 30 texts are nested; effective n for topic contrast is 10” |
| **V-GM3 aggregation and weighting** | How are per-topic/per-class scores combined? Macro or micro? Are pairs weighted by object frequency? | “macro over 10 topics; no token weighting; pairs not independent” |
| **V-GM4 claim scope** | Does the sentence describe this sample, a resampling interval, a power calculation, or a population/bound claim? | “paired bootstrap 95% interval; not a PAC bound; scope = these ten topics” |

## Worked readings

- “AUC 0.93 means the detector is 93% accurate” is false on two counts: AUC is
  a ranking probability, not accuracy, and it is threshold-free (V-GM1,
  K1143).
- “Paired bootstrap is significant” must be read as a statement under the
  paired resampling model. It is not a distribution-free guarantee; the
  exchangeability unit is the topic pair (V-GM2, K1087).
- “Perplexity improved” is a likelihood statement about a token model, not a
  claim about factual consistency or calibration. The tokenization and
  averaging unit must be fixed (V-GM1).
- “The model is robust because its Lipschitz constant is bounded” only covers
  the declared norm ball. Paraphrase, word order and scope changes are not L∞
  pixel perturbations; a text-specific equivalence class is needed (V-GM3,
  K1238).
- “More parameters gave a better score” can be the descending side of double
  descent, not evidence that capacity is always good. Record model size,
  weight norm and selection rule (V-GM4, K1230–K1232).

## What not to do

- Do not report a ranking AUC as calibration or as a probability of correctness.
- Do not treat `n` rows as `n` independent units when texts share topics,
  queries or source documents.
- Do not call a paired bootstrap interval a “PAC guarantee”; a PAC bound is
  uniform over a fixed hypothesis class and has explicit ε, δ (K1091).
- Do not generalize a robustness certificate beyond the norm and perturbation
  model it was proved for (K1238).

No checker, metric, or existing result changes because of this note.