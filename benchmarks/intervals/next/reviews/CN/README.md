# Audit of editable interval summaries

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
the two reviewed Python modules. The script loads both by path. It compares
each engine separately with an independent expected result. A mismatch or
unexpected exception stops the run with the scenario, engine, operation
and occurrence number.

## Print strip

A preview reports the length, total ink load and first moment of ink load
about the left edge. Each motif has a density and a roller advance. The
incoming phase selects a multiplier from one through seven. A registration
mark adds one unit at source positions divisible by eleven. A zero advance
resets the roller. Other advances rotate it modulo seven.

Joining strips shifts the right moment by the length of the left strip
times the right load. Reversing operands can change the answer. Several
previews share an end but reach the middle cut in different phases. Others
pass through a reset and reach it in the same phase. Edits move the reset
and replace a repeated motif twice in one batch.

The oracle enumerates loads for ranges and short repeats. For long repeats
it sums the output positions in each of seven residue classes, or treats
the first impression separately for a reset. The source address stays
fixed while output positions advance. Counts include the maximum legal
value and a long repeat ending partway through a cycle.

## Address proof

The one-state output contains every absolute address and color in order.
The oracle slices a separately encoded byte stream or repeats one record.
This exposes dropped, duplicated and reversed cells even when colors match.

A sweep uses all 256 starts and all 256 stops around the cut at 256 in
four pairings. Together with a distinct initial range this crosses the
1,024-answer limit. The audit also exercises neighboring cuts, partial
cells, 129 repeat positions and a clipped last leaf. Edits touch 11 and
then 12 of 23 blocks in separate batches, straddling the whole-array
rebuild threshold. Further edits accumulate before the next full query.

## Observations

| Public calls per engine | Queries | Repeats | Replacements | Clears |
|---|---:|---:|---:|---:|
| Print strip | 69 | 106 | 3 | 1 |
| Address proof | 1,071 | 136 | 7 | 1 |

All tested results matched, including 2,764 retained replies checked again
after releasing the engines. Items and contributions are immutable,
unhashable objects that reject comparisons. Checks include exact result
types, empty intervals and mutator returns.

The audit does not measure cache costs. A nonempty edit
can discard useful endpoint summaries even if all edited positions lie
outside the queried range. Passing these traces cannot establish
correctness for every scan law or sequence of requests.
