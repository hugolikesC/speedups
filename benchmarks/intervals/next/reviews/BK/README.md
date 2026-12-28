# Ordered conveyor loads after edits

The audit checks an interval evaluator against a package loading model.
Each instruction advances a feeder to a new phase and may release a box.
The packaging weight depends on the instruction's absolute location.
Repeating one instruction keeps that location fixed.

A nonempty load reports box count, total mass and the first moment of
mass at unit-spaced positions starting at zero. Joining loads moves each
box on the right by the length of the left load. Two boxes of masses
three and nine have moment nine in that order and three in reverse.
A silent instruction can change phase while contributing no box.
An empty load has the identity value `None`. Inputs and nonempty
contributions reject comparison, hashing, ordering and truth testing.

The ordinary examples mix range queries, repetitions, duplicate writes
and clearing over two deterministic six-phase programs. The oracle lists
the boxes directly and sums their individual moments.

The adversarial program reaches a five-phase wheel within nine steps.
For long repetitions, the oracle checks that five more steps return to
the same phase. It sums the positions of whole laps as an arithmetic
progression and expands the final partial lap. A 257-step example
cross-checks this formula by literal expansion.

With 128 states, positions 2, 18, 34 and 50 compete for the same
repetition slot. The tests vary counts by multiples of seven, change
lap parity, cross the 32-reply limit and edit a clipped final block
after caching several starting states. The same sequence at 129 states
exercises the fallback. A separate single-state example changes silent
cells into active cells and back.

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py`
with the two reviewed modules. Each implementation receives 440 queries,
200 repetitions, 37 replacements and 9 clears. The audit checks all 640
answers per implementation again after releasing the engines. All checks
passed on the reviewed files.

This sample cannot establish correctness for every transition graph.
The 129-state path delegates to the reference engine, so the separate
oracle is important. Repeatedly alternating colliding positions can
discard a complete repetition cache on each switch.
