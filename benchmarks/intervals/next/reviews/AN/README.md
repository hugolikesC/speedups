# Checking ordered reports from a display program

A display has 13 intensity levels. Each command maps the current level to
its successor. A query plays a range of commands, while a repetition plays
one command at its original slot. The report records frame count, total
intensity, the sum of intensity times the one-based frame number, and the
first and last eight transitions with absolute slots. The final level is
returned separately.

Joining two reports shifts the right frame numbers by the length of the
left part. Reordering equally long cycles can preserve the total intensity
while changing the weighted sum or the transition records. Both commands
and reports reject comparisons and hashing.

## Cases

The ordinary program interleaves fades, holds and blank frames with edits,
including repeated writes at one position. An independent oracle plays
each requested frame and computes the report from the resulting log.

The adverse program first enters a five-level cycle through levels 7, 6,
5 and 4. A second path through 9 and 8 joins the same cycle at level 2,
one frame before the original anchor. This tests reuse of the correct
ordered product when the approach distance changes. Other requests cover
a separate two-level cycle, a fixed point, different run lengths around
four-bit boundaries, 131 distinct slots and edits at a clipped final leaf.

For huge counts the oracle uses a property specific to that display
pattern. From any of the first five levels, each frame advances by two
modulo five. Frame numbers at one phase form an arithmetic progression
with difference five. Summing those progressions gives the weighted sum
without constructing powers or searching for a cycle. Short repeats
cross-check this formula against frame replay.

## Running the audit

After reviewing both modules, run
`python3 -B audit.py path/to/interval.py path/to/candidate.py`.
The audit compares exact ordered fields and types immediately and again
after dropping both engines. A mismatch causes a nonzero exit.

Each evaluator received 67 ordinary and 440 adverse calls. All checked
reports agreed, including 982 saved replies across both engines. This is
a finite test. The largest counts start on the five-level cycle. Large
transient paths are untested, and discovery of a long cycle can consume
work that a single short-lived request never reuses.
