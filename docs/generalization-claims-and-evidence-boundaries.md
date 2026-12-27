# Generalization claims and evidence boundaries

Source: Shai Shalev-Shwartz and Shai Ben-David, *Understanding Machine
Learning: From Theory to Algorithms* (Chinese translation, 2026-12-27),
ch. 2–6, 11, 30–31. PDF pages; knowledge units K995, K1004, K1017, K1019,
K1078, K1081. Supporting: K1000, K1069, K1085.

Status: design note only. It adds no checker to `verify`, no dependency, and
no change to any existing claim. It uses the B-DL / B-ML field names as an
analogue, not as extra tests.

## Why this belongs in veritext

VeriText already checks internal textual consistency: numeric conflict,
dangling reference, empty causal claim, unsupported universal, bare number.
Those checks are about what the text says relative to itself. A different
question is whether a sentence that says **"this generalizes"** or **"n = 30
is enough"** has the evidence it claims. The learning-theory vocabulary
separates four things that such a sentence often merges:

- **Sample description vs population claim.** "On these ten topics the flag
  rate rose from 0.50 to 0.90" is a sample statement. "Formal AI text is
  flagged at 0.50 and casual at 0.90 in general" is a population claim and
  needs a sampling model (K1004, K1017).
- **Confidence statement vs worst-case bound.** A paired bootstrap interval
  is a confidence interval under a resampling model. A PAC bound is a
  worst-case guarantee over a hypothesis class with fixed δ and ε (K999,
  K1004). They are not interchangeable.
- **Upper bound vs achieved value.** The Hoeffding/VC inequalities give upper
  bounds on a gap. They do not say the gap equals the bound, and they do not
  say the bound is tight (K1004, K1069).
- **Fixed hypothesis vs selected hypothesis.** The holdout bound
  `sqrt(log(2/delta)/(2 m_v))` applies to a *fixed* h. If the same validation
  set is used to choose among r candidates, the union bound pays
  `log(2r/delta)` (K1017, K1018). A sentence that ignores selection is
  overstating the evidence.

## What veritext can and cannot check

Existing C1–C5 can flag a conflict between two numbers or a universal with no
source. They cannot decide whether a sample is representative, whether the
sampling unit is independent, or whether a stated theorem's assumptions hold.
This note does not propose a new automatic rule; it proposes reporting fields
that a human or a future checker can use. The distinction matters: a rule that
flags the word "generalize" would have many false positives, and a rule that
accepts a number as "verified" because it has a citation would reproduce the
exact problem the repository already warns about.

## Proposed condition fields (V-GB1–V-GB4)

These are proposed fields for a future `check` report, not implemented keys.

| Field | What it records | Example |
|---|---|---|
| **V-GB1 claim scope** | Is the sentence about the observed sample, a declared population, or a worst-case class? | "observed 10 paired topics; no population claim" |
| **V-GB2 sampling and unit** | Sampling unit, dependence structure (paired/grouped/time), and whether i.i.d. is assumed | "topic pairs; paired bootstrap; not i.i.d. across rows" |
| **V-GB3 uncertainty type** | CI, standard error, power estimate, or bound; if bound, state ε, δ, class, and direction | "95% paired bootstrap CI; not a PAC bound" |
| **V-GB4 selection and source** | Which choices were selected on the same data; source theorem/assumption or "no theorem, heuristic only" | "detector tuned on audit; no theorem; heuristic" |

## A safe way to phrase a finding

Instead of "the result generalizes to AI detectors", write:

> On ten paired topics from one model and one human source, the formal
> register flag rate was 0.50 and the casual register flag rate 0.90; the
> paired bootstrap 95% interval for the gap was [-0.80, 0.00]. This is a
> within-sample contrast, not a population guarantee.

If a claim does use a bound, name the theorem, the class, the sampling model,
and the direction. For example: "Under i.i.d. sampling and a fixed hypothesis
class with VC dimension d, Theorem 6.8 gives an upper bound of order
`(d + log(1/delta))/epsilon^2`; the constant is unspecified." That is a
testable, source-bound sentence; a bare "theory guarantees" is not.

## What not to do

- Do not use "significant" for an interval that touches zero, and do not use
  "proves" for a bound that assumes a model the data violate.
- Do not attach a citation to a number and call it verified; a citation
  establishes source, not truth or scope (K1085 on translation notes).
- Do not treat a theorem about a fixed hypothesis class as a statement about
  a data-selected model, a prompt, or a decoding setting (K1017, K1019).
- Do not infer a lower bound ("n is insufficient") from a wide interval; a
  lower bound is a separate theorem about a class (K1004, K1075).

## Limit

Nothing here changes `verify` output or adds a checker. "Generalizes" is a
claim about a sampling model and a target population; no lexical rule can
settle it. The note only separates the levels so a report can say which level
it is asserting.
