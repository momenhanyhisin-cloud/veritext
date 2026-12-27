# Representations, weights, and coordinate boundaries

Source: Ramji Lal, *Algebra 4: Lie Algebras, Chevalley Groups, and their
Representations* (Chinese translation, 2026-12-27), ch. 2, 3, 4, 5. PDF
pages; knowledge units K957, K959, K962, K984, K989. Supporting: K980, K991.

Status: design note only. It adds no checker to `verify`, no dependency, and no
change to any existing claim. It uses the B-DL / B-ML field names as an
analogue, not as extra tests.

## Why this belongs in veritext

The repository's attention-state condition asks when a scalar is a legitimate
summary of a set of pairs. Representation theory adds a second boundary: when
is a collection of per-unit numbers a **coordinate report**, and when is it a
basis-independent statement about a representation?

- **A representation lives on a vector space.** A representation rho of an
  associative algebra A or a Lie algebra g is a Lie homomorphism
g -> gl(V); it is not a list of neuron scores (K958).
- **A weight is basis-dependent.** A weight lambda is a linear functional on
  the Cartan subalgebra H, defined by H · v = lambda(H) v for a maximal
  vector v (K959). Change H or the root basis and the tuple of coefficients
  changes. Per-head values are like weight coordinates: they are meaningful
  only after the decomposition and basis are declared.
- **Characters are the invariant summary.** The formal character
  Ch_V = sum_mu dim(V_mu) e^mu depends on the representation, not on the
  choice of Cartan basis, and the Weyl group permutes its terms while
  preserving multiplicities (K962). The character is the right analogue of a
  basis-independent spectral summary, not a vector of raw coordinates (K984).
- **Semisimplicity is a hypothesis, not a fact of every module.** Over a
  field of characteristic zero, every finite-dimensional module over a
  semisimple Lie algebra is completely reducible (K959). In modular
  characteristic, Maschke's condition can fail and a finite-dimensional
  module need not be completely reducible (K983/K989 supporting context). Do
  not infer a clean direct-sum decomposition of attention structure from
  finite dimensionality alone.

## What is invariant under changing coordinates

1. Equality of characters: two finite-dimensional representations over a
   semisimple Lie algebra are isomorphic if and only if they have the same
   character (K984). This is a theorem about representations, not a licence to
   say two models are equivalent because two histograms match.
2. Weyl invariance: the character is invariant under the Weyl group because
   multiplicities are preserved (K962).
3. Relabeling inside a representation: permuting the weights within a
   character does not change the character. In contrast, permuting attention
   heads changes the head-indexed table, even if the multiset is unchanged.

## Proposed condition fields (V-RP1–V-RP4)

These are proposed fields for a future `check` report, not implemented keys.
They generalize the existing B-DL / B-ML discipline without adding tests.

| Field | What it records | Example |
|---|---|---|
| **V-RP1 object and field** | The object whose representation is being discussed: algebra, group, vector space, and base field (including characteristic) | "g = sl_3(C); V = natural 3-dimensional module" |
| **V-RP2 basis and order** | Choice of Cartan subalgebra, root basis, head/neuron order; what was held fixed | "Chevalley basis ordered (alpha1, alpha2); heads ordered as in checkpoint" |
| **V-RP3 symmetry check** | What is invariant under the declared relabeling (e.g. weight multiset, character, macro average) and what is not | "head permutation changes head table, not mean over heads" |
| **V-RP4 semantic boundary** | Whether the representation-level claim is being made about weights, characters, or only a single coordinate slice | "per-head attention entropy is a coordinate report; no representation-level claim" |

## A safe way to phrase an attention finding

Instead of "head 3 has a large feature score, so the model represents
syntax in head 3", write:

> Under the fixed head order of this checkpoint, head 3 has the largest
> batch-mean score. Heads are not aligned across checkpoints; the rank is a
> coordinate report. No basis-independent decomposition is claimed.

If one does want a basis-independent statement, state the representation
space, the action, the invariant (e.g. a multiset or a spectral quantity),
and the invariance check. That is a stronger claim and usually needs
experiments, not only relabeling.

## Limit

Nothing here changes the existing attention-state condition or any
`verify` output. In particular, "character" is a mathematical invariant, not
an empirical validation; two models with matching summaries are not thereby
verified. The note only separates three levels that the repository often
mentions in one sentence: representation, coordinates, and claim.
