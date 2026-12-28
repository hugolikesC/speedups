# Checking an editable motion log

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
two reviewed source files. Both engines receive the same ordered calls.
Each reply is checked against an independent calculation on a separate
editable sequence. A discrepancy raises an exception.

A nonzero command moves a carriage by its signed amount plus corrections
for the absolute slot and controller phase. Each move advances the phase.
A zero command holds the carriage and phase. Starting at position zero,
the contribution records the number of moves, net displacement and sum
of positions after each move. Appending m moves to a displacement x adds
m times x to their position sum, so order matters. Empty motion contributes
`None`. Immutable wrappers reject comparison, hashing and truth tests.

The oracle weights the displacement at zero-based move j by n − j for n
moves. For a repeated slot, visits to each periodic phase form an
arithmetic progression. Summing its weights directly checks counts up to
2⁶³ − 1 without using the evaluator's join, path discovery or cache.

| Trace | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Ordinary edits and overlapping views | 341 | 26 | 26 | 3 |
| Two startup phases then a five-phase cycle | 98 | 290 | 6 | 3 |
| Two startup phases then a fixed point | 42 | 126 | 6 | 3 |

The ordinary trace warms crossing ranges over fourteen blocks, with a
single command in the final block. It revisits a previous range, queues
multiple writes before a long read and replaces the same slot twice.
The cycle traces check that startup corrections occur only once, even
after a cached prefix grows into a cycle. They revisit both short and
long ranges from every phase after replacing a repeated command.

Both engines agreed with the oracle for 970 calls each. All 1,846 saved
query and repetition replies retained their types and values after later
edits and engine release. The traces cover fixed phase progressions.
They leave arbitrary state transition graphs untested. Many starting
states can also require separate stored paths through the same cycle.
