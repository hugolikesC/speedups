# Delay the index until a second batch needs it

`run(score, post, k, payload)` handles one job. An empty initial field tuple
selects a plain score. Otherwise the score can read the current fields.
With `k=0` each reply contains all final values. A positive k returns
the best k positions.

## First batch

For a short plain batch the two maps compose directly into the output
tuple. A watched batch passes a field lookup to each score call. No
dependency subscriptions are needed yet.

Starting at 12 positions, the code checks up to 32 keys for repetition.
When repetition looks substantial, insertion-ordered dictionary keys give
the distinct inputs in first occurrence order. Only the dictionary values
change as the results come back. A single `itemgetter` call then restores
all positions, including duplicates.

When at least 64 scores are needed, the same decision applies independently
to their actual outputs. This materializes one batch of scores. Every score
used in the decision feeds the answer. There is no separate trial pass.

For example, the checks include the numbers 0 through 127, each listed
twice in succession, scored by remainder modulo four and projected by
subtracting that remainder from one. A direct calculation makes 256 calls
to each stage. Grouping on this first batch requires 128 scores and four
projections. Both dictionaries and both ordered gathers still cost work.

## Across batches

Keep the previous keys and final values. If another batch shows overlap,
these tuples can initialize a lookup table on demand while fields are
unchanged. A miss computes and stores the final value. A poor overlap
sample can discard useful work, but every lookup still uses the exact key.

At the first effective field change, untracked entries expire together.
With overlap and more frames remaining, a new table can record the keys
that actually read each field. A change removes every recorded reader
before scoring. If all previous reads agree, determinism gives the same
next read or result, including when a branch chooses the next field.
An obsolete subscription to a different field may cause an extra miss.
Leaving it until that field changes saves a second index for cleanup.

Equal final vectors give identical rankings. Equal inputs throughout one
batch also guarantee a tie without calling either stage. Otherwise the
first maximum wins for `k=1`. When enough positions share the maximum,
successive searches can resume after each match. The fallback is a stable
descending sort of positions, so earlier positions win ties.

## Costs and limits

With ordinary hash costs, mapping is linear in positions, field updates
and recorded reads, plus callback work. Each previous-tuple overlap test
uses at most three membership scans. Ranking costs at most O(n log n) per
batch. Beyond replies and current fields, storage covers batch temporaries,
retained distinct keys and subscriptions, all local to the job.

A repetitive prefix can trigger grouping for a mostly unique batch.
A changed field read by every key can empty the table on every edit.
Cheap callbacks can cost less than sampling, gathering and indexing.

Run `python3 -B -bb check.py` for independent comparisons to fresh evaluation
and full position sorting, including conditional reads and large integers.
