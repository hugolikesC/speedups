# Reverse pruning with a sorted list of positions

The submitted bit masks suit offline exports where later resets hide large
parts of earlier edits. Each position must evolve independently. Immediate
replies, neighbor reads or externally visible side effects would invalidate
this pruning rule.

The competitor starts with sorted original positions. Two binary searches
find the relevant slice for each edit in reverse order. A reset deletes
that slice from consideration for all earlier edits. Replaying the recorded
positions forward keeps every dependency since the last reset, with no
limit on the number of holes.

For quotes and formatting, a reset followed immediately by an adjustment
on the same interval shares one traversal. Quotes retain both integer
rounding operations. Formatting composes the outer and inner delimiters
before visiting lines. When summed quote reset lengths cover at most one
eighth of the array, a forward loop avoids planning and folds each fixed
fee into the numerator.

| Position visits for seeds 1 / 2 | Submitted splitter | Competitor |
|---|---:|---:|
| Paint | 909 / 878 | 909 / 878 |
| Quotes | 336 / 328 | 188 / 190 |
| Formatting | 813 / 723 | 538 / 498 |
| Scattered overrides | 5,084 / 5,989 | 5,088 / 5,997 |

**The main failure mode is paying for discovery when little work disappears.**
Scattered overrides leave almost every adjustment active. The submitted
splitter falls back to enclosing intervals, and the forward alternative
performs a few more updates. Visits exclude planning and do not measure
time. The sorted approach additionally stores one reference per planned
visit and can shift quadratically many references on repeated front
deletions. The paired quote visits still perform two calculations each.

Run `python3 -B check.py PATH/TO/trial.py` to reproduce the counts and
check full answers and exact types against the direct interpreter.
