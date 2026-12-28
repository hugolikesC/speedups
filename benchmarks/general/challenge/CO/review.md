# Final-state shortcuts for three kinds of history

The general shortcut transfers to small deterministic state machines whose
recent events erase earlier distinctions. A constant suffix map proves that
the initial state and older events cannot matter to the final answer. The
same proof would lose intermediate outputs or accumulated charges.

The competitor uses the structure of each transition family.

- **Stock.** A suffix shifts the input by its net movement and clips it
  between the largest suffix sum and 12 plus the smallest, including the
  empty sum. Growing that range of sums to width 12 forces one answer.
  On the crossing step return the previous upper bound for an upward
  crossing or the previous lower bound for a downward one. A reset picks
  the lower bound. Separately, opposite pairs impose upper or lower caps.
  All caps contain the interval from 3 to 9, so only the tightest ones
  matter. Three matching pairs invite a full native check using strided
  slices and byte translation. This shortcut handles either direction.
- **Word wrapping.** Each positive column has one character encoding its
  final column. Prepending a width w drops the first w + 1 characters
  and appends w + 1 copies of the result from column w. Track the final
  run of identical characters. A run of 24 proves convergence even for
  this nonmonotone rule. After 96 words, evaluate any unresolved prefix
  forward. Before a nonempty suffix, columns 0 and 24 act alike.
- **Smoothing.** Every transition preserves order. Run the extreme states
  forward over suffixes of 16, 32 and 64 events when available. Matching
  endpoints certify every start. Otherwise run forward after the last reset.

**The main failure is persistent dependence on the initial state.** Repeating
a delivery of one followed by its withdrawal fixes every starting stock
from 0 to 11. The general predictor cannot discard the prefix, and even the
pair shortcut must verify it. That verification uses linear temporary bytes.
On a false match it can be followed by a second scan. Constant sensor codes
can also have several fixed points. A general map has broader applicability
than these specialized rules, but it pays to represent every state when a
few bounds could suffice. No elapsed-time comparison was made.

Run `python3 -B check.py PATH_TO_TRIAL_PY` from this directory to compare
complete ordered answers and exact types with all three submitted methods.
