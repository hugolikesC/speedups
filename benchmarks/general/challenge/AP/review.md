# Competing with a predicted failure

A single failed test proves rejection when only the Boolean result matters.
The submitted successor table can transfer to unrelated checks where one
failure reliably predicts the next. The main risk is that **a bound on
extra tests does not bound their cost**. A misplaced substring search can
be expensive, and prediction, list shifts and dispatch may cost more than
the bit operations saved on a noisy calendar.

This competitor uses three alternatives.

* For reports, try all phrases at the last observed distance from the end
  with `str.endswith`. On a miss, search each first-word prefix and then
  its complete phrases. Every match implies its prefix is present.
* For points and reservations, count gaps between repeated failing indices
  in a bounded prefix. Four votes covering at least half the opportunities
  select a period no longer than the rule count. Recheck the candidate at
  each phase and scan on a miss. A clean row preserves the phase's hint.
* A point inside a certified origin-centered disk passes every plane by
  Cauchy-Schwarz. A negative bound disables that shortcut. Without a
  learned period, reservations use short-circuit `any` over pairwise masks.

Learning consumes rows in order and emits their answers immediately into
the output buffer. Auxiliary state scales with the rules and phrase text.
An irregular stream can defeat the hints and repeat a test on fallback.
The rival has no bound on excess tests like the submitted policy's.
Reports with changing suffixes and streams with inserted rows are useful
stress cases. No timing conclusion follows from the correctness checks.

Run `python3 -B check.py /path/to/trial.py` here to compare the four
implementations against independent definitions.
