# Auditing an editable label printer schedule

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
trusted modules. Each operation goes to both evaluators. A mismatch raises
an exception. The check also rereads the saved replies after releasing the
evaluators.

A command prints a batch and then advances a color wheel by zero to four
positions or returns it to the beginning. Positions 0–2 lead into the
repeating sequence 3–22. A monochrome version stays at position zero.
A nonempty batch takes one tick per unit plus one tick at odd positions.
An empty batch can still move the wheel.

The result contains the final position and a summary of printed batches.
The summary gives the count, elapsed ticks, sum of completion times and
first and last marks. Each mark records the absolute command index, wheel
position and quantity. When two schedules join, every completion on the
right shifts by the duration of the left. Swapping the pieces can change
the answer. Items and contributions reject comparisons, hashing and truth
tests.

The independent oracle adds each completion time as it replays commands.
For huge counts of one advancing command, parity alternates through the
wrap. The oracle counts the odd positions and sums their contributions
as an arithmetic progression. It does not use the evaluator's cycle tables.

| Scenario | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Ordinary revisions and color previews | 97 | 48 | 25 | 2 |
| Moving edits on a monochrome strip | 109 | 30 | 22 | 1 |
| Rotation changes and silent commands | 3 | 487 | 3 | 1 |

The moving edits cross page boundaries and leave a previously narrow edit
window. They also touch a clipped last block, replace the whole schedule
with silent commands and restore a visible command. The rotation case
starts at every wheel position, varies the requested length around a full
turn and repeats after replacing the same index. It checks counts through
2⁶³−1 and includes a cycle that changes state while producing the identity.

The tested calls matched, including 1,548 retained replies across the two
evaluators. This covers selected schedules. It does not exhaust arbitrary
transition graphs, wider state spaces or all replacement patterns.
Repeatedly moving outside a learned edit window can require fresh scans.
