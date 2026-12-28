# Checking edited ranges and repeated commands

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
Python 3.10 or later. Use trusted source files. The check runs each
implementation against an independent oracle, exits on a mismatch and
checks saved replies again after releasing both engines.

## Pick slips

A warehouse prints active order lines in their original order, preserving
absolute line numbers, quantities and priority flags. Cancelled lines
contribute nothing. Two seeded streams edit the same block several times,
move the edits to the first and clipped last blocks, then update both ends
in one batch. They mix full and partial ranges, duplicate edits, unchanged
references and repetitions. A cancelled line repeated 2⁶³−1 times still
produces an empty slip.

This checks whether cached outer ranges survive only while valid. The
oracle reconstructs each slip directly from the current list. Input
records and nonempty contributions reject comparisons and hashing.

## Conveyor phases

The adversarial stream first visits a seven-phase cycle through phase 2.
A different startup path reaches phase 3 after four steps and reaches
phase 2 after ten. Requests can stop between these two points. The test
also switches among disconnected cycles, revisits a command after using
73 positions and edits commands already used for both ranges and repeats.

The ordered summary records the first and last position and phase, the
step count, the number of dispatches and the sum of their one-based step
numbers. A dispatch occurs on entering a step in phase 2. Reordering two
pieces can change the sum because each later dispatch shifts by the
length of the earlier piece. The oracle enumerates small traces. For huge
counts it sums an arithmetic progression with spacing seven and derives
the final phase directly.

## Scope

| Stream | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Pick slips, each of seeds 1 and 2 | 100 | 13 | 26 | 1 |
| Conveyor | 9 | 179 | 3 | 1 |
| Total per implementation | 209 | 205 | 55 | 3 |

All 472 calls per implementation matched, including exact result types
and update return values. This covers selected paths and edits. It does
not exhaust state graphs or the directional table's space limit. A short
walk ending before a known cycle anchor can still require one step per
visit even after the cycle has been discovered.
