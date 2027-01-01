# Checking deferred edits and long repetitions

Run with Python 3.10 or later and two reviewed local files. The loader executes both modules. Leave assertions enabled.

```sh
python3 -B audit.py path/to/interval.py path/to/candidate.py
```

The script sends each operation in order to a plain list model, the original evaluator and the candidate. It checks exact result shapes and nested types, including Boolean flags, checks both mutators for `None` and checks all saved replies again after each history. The items and contributions reject hashing, comparison, truth tests and ordinary mutation. A mismatch raises an exception and stops the run.

## What the examples check

A print queue keeps slot numbers, paper stock, duplex settings and copy counts in order. Suspended slots contribute nothing. A range lists active slots by absolute position. Repeating an active job a positive number of times yields one line with the requested copy count, even at `2**63 - 1`. The independent model builds the expected lines directly. The workload includes overlapping ranges, duplicate writes in a batch and restored jobs.

The adverse histories move changes across block boundaries at widths 1, 3 and 7. Two nearby edits can leave the full reduction tree out of date while the evaluator reuses its two exterior products. A distant edit then requires repair of all pending changes. The checks also clear summaries during a deferred edit, revisit partial ranges and repeat one job at 76 large counts in groups with the same high bits before suspending it.

A second stress test follows a five-position carousel with four extra entry states. These reach the ring within two steps. Each visit advances a dial modulo 128 and increments a counter capped at 256. The result keeps the first and last visited states, so order matters. Repetition at one slot fixes a rotation of one to four positions. After 256 visits, removing a further 640 visits preserves all fields and the outgoing state. Those visits are 128 whole turns with identical dial increments. This lets the oracle replay at most 895 visits even for the largest count. Joining two such 128-turn summaries can reuse the left object. The evaluator must still account for any incomplete turn and the turns left after removing whole groups of 128. The test changes the rotation at a cached slot and repeats from all nine states.

## Scope

Each engine receives 236 queries, 639 repetitions, 105 edit batches and 13 clears. The two sets of 875 saved answers are checked again. These are selected valid histories. Some ranges can use the original implementation inside the candidate, so the separate model matters. The test does not reach the outer answer cache limits, bound storage or establish performance. Scattered one-off repetitions can leave per-index state and power tables with little reuse.
