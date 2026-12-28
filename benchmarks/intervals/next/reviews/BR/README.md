# Auditing editable intervals with a packing line

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with Python 3.10 or later. Supply trusted source files. The script loads each module with importlib and checks the two evaluators separately against a direct inventory calculation. A discrepancy raises an exception with the case, evaluator and operation number.

## Independent model

A station adds a fixed number of units per pulse. Full cartons ship immediately. A zero setting closes out any partial carton. The incoming state counts loose units. The result includes the final fill and an ordered log of station positions, settings, pulse counts, starting and ending fills, cartons shipped and a Boolean continuity flag.

The scanner works one pulse at a time. Joining logs coalesces consecutive runs of the same station and setting. Counts add, outer fills survive, and continuity requires every internal boundary to agree. This operation is associative because every boundary contributes the same check regardless of grouping. Reversing distinct stations changes the log.

The oracle tracks cumulative occupied space, rounding up to a carton boundary on closeout. It computes a repeated station's entire volume by multiplication, including counts through 2⁶³ − 1. No scanner or join is called by the oracle. Items and reports reject comparison and hashing. The audit checks exact tuple, integer and Boolean types, the supplied empty identity, mutation results and saved replies after releasing the engines.

## Structural risks and coverage

The ordinary run mixes production windows, repeated pulses, settings changes and clearing. Adversarial ranges reuse endpoints at different binary cuts with width 11, including left and right fragments and a one-item final block. Other cases exercise repeated writes to a single position, restoration, a 15-state cycle, closeouts, the same item at distinct offsets, cache turnover and empty input.

The replay passed 574 operations per evaluator, comprising 455 queries, 89 repeats, 25 replacements and five clears. All 1,088 saved replies across both evaluators also matched.

One limitation is invalidation by batch length. In the 133-station case there are 13 blocks. Eight successive writes to one station meet the candidate's threshold for discarding the entire tree. The next whole-array read can scan all 133 items even though only one block changed. The audit checks answers and does not measure runtime or establish correctness for every possible callback.
