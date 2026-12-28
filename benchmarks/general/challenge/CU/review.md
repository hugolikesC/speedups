# Updating shared inputs by occurrence

The reverse index is useful when row definitions stay fixed and a small
edit reaches few output positions. The main risk is that a cheap formula
leaves too little work to save. Discovering edits, building sets, forming
unions and copying a complete output can outweigh the avoided arithmetic.
A single popular input can also invalidate nearly every row.

The competitor records the three operand occurrences of each row in
lists. It updates all changed inputs before replaying those occurrences
against the current snapshot. Each write is deterministic, so overlapping
edits can safely write a position again. There are at most three visits
per row. A full refill replaces replay when the occurrence count reaches
the row count. Duplicate rows stay distinct and each completed list is
frozen before the next edit.

There are two further controls on cost.

* If three spread-out slots all differ, refill immediately. This heuristic
  can waste work on unused slots but cannot authorize reuse. On full page
  republication it takes three probes per changed frame instead of building
  a list of changes across 109 slots. Both methods still test whole-frame
  equality and produce all 96 paths.
* Compute adjacent free bits per input before intersecting availability.
  The first calendar frame requires 44 such projections for 192 rows.
  For prices, keep the initial rounded discount, then fold the integer net
  into the tax numerator before the second rounding. All three operations
  use inline expressions.

Occurrence replay transfers to pure fixed-arity computations with cheap
repeated writes. Expensive formulas, high overlap or effects favor
deduplication or a different evaluation contract. The arithmetic shortcuts
depend on the individual formulas. These observations concern work counts
and semantics only.
