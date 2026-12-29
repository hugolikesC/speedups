# Reusing a second calculation across distinct records

`run(prepare, finish, items)` applies two pure, deterministic operations
in order. The stock codes `hand-tools/4`, `clips/1` and `hand-tools/9`
can be split at the slash and formatted for shelf signs. The labels are
`Hand Tools`, `Clips` and `Hand Tools`. A catalog with many different
codes may need relatively few label conversions.

## Choosing where to reuse

Each block contains at most 4096 positions. Blocks shorter than 32 use
nested maps. On larger blocks a sample of up to 32 input keys checks for
repetition. Grouping also requires a full type check. Only a block of one
exact primitive type can take this route. An insertion-ordered dictionary
preserves first occurrences and scatters the finished answers back to every
original position.

For the second operation the code learns from completed work. It starts
with an observation budget near the square root of the number of pending
inputs. If the first half shows no hits in a long block, it evaluates the
intervening records directly and resumes tracking one quarter of the way
through. This gives a recurring sequence a chance to appear after an
initial run of unique values. Every call contributes to the answer.

For a sample of m keys among n pending inputs, each repeat of an eligible
key counts as a hit. The rule keeps indexing when twice n times the hit
count reaches m squared. The intuition is that the
number of pairs available to reveal a repeat grows quadratically with m.
The second stage checks again after four times the initial budget if enough
work remains. Weak evidence sends the rest through direct maps.

## Exact results and limits

Separate dictionaries for exact `int`, `str` and `bytes` values store positions
in the output list. Consecutive values of the same type use the active
dictionary directly. Other intermediate types go through `finish` without
hashing or comparison. Only internal indices are tested, so answers can be
`False`, `None` or unhashable. Equal hashes alone never establish a match.

Each finish is resolved before the next prepare. A callback raising
`StopIteration` becomes a runtime error, including when a map terminates
early. Other exceptions propagate. Tables are local to one block with at
most 4096 keys per stage in total.

The rule can miss delayed repeats or keep indexing after an unusually
repetitive start. Cheap callbacks, frequent type changes, hashing long
strings and collision-heavy inputs can make direct mapping preferable.
Block boundaries also discard potentially useful entries.

Run `python3 -B -S -bb check.py` for differential, ordering and error checks.
