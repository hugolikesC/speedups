# Auditing an editable packing carousel schedule

After reviewing both input modules, run
`python3 -B audit.py path/to/interval.py path/to/candidate.py` with
Python 3.10 or later. The script compares both engines with an independent
oracle. A mismatch raises an exception and produces a nonzero exit.

A packing carousel takes two setup advances, then cycles through five
pockets. Each subsequent advance packs one unit. A command can park the
machine at its initial state, hold it still or advance one to three times.
Each answer gives the final state, command and unit counts, and the first
and last 32 command records in order. Records include absolute position,
incoming and outgoing state, output quantity and a Boolean production flag.

The scanner advances one step at a time. The oracle computes positions
directly from total advances and calculates output after subtracting any
remaining setup. For a long repetition it computes the records at the
requested ends by ordinal, always using the same absolute item position.
The trace preserves every command for spans up to 64 visits. Items and
contributions reject comparison, hashing and truth testing.

## Replay

| Schedule | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 26 | 25 | 13 | 3 |
| Adversarial | 990 | 165 | 25 | 2 |

The ordinary schedule interleaves previews, command changes and repeats.
The adversarial schedule changes the state entering otherwise unchanged
gaps. It moves an edit into a previously cached gap, returns to the original
edit position and checks the same gap again. Other cases include duplicate
edits, unchanged boundary items, partial final blocks and dense rewrites.

A sequence of 140 maximum-count repetitions followed by 900 distinct
short queries exercises cache turnover. Counts around the first return
to a pocket and near the 63-bit limit probe reuse of the setup prefix,
complete cycles and changing remainders.

Both engines matched the oracle on 1,249 calls each. The audit checked
all 1,206 answer pairs per engine again after later operations, along
with exact types, input preservation and mutator returns. The check
covers one seven-state machine. Long answers retain only edge records
and totals, so a change confined to the unreported middle could go
undetected. Frequent changes of entry state can also limit reuse.
