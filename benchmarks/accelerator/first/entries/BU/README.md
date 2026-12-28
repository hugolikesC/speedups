# Reuse equal requests and rank whole runs

The first frame can go straight through both callbacks. Plain requests use
two nested maps. Watched requests pass a fresh field lookup to each score
call. All reuse belongs to one job. There is no trial run.

## When work can be skipped

An identical item sequence under unchanged fields gets the preceding
immutable reply. A uniform batch needs one result for all positions.
If only the top positions are wanted, every position ties, so the first
k indices answer the question without evaluating the callbacks.

For other batches of at least eight items, two probes can bring the previous
frame's results into a dictionary. Both sampled keys must occur in the
previous input. Its stored values must cover at most 4096 positions and at
most twice the current length. A dictionary can also start empty when at
least a quarter of the first 32 requests (or the whole shorter batch) are
repeats, or when there are signs of long runs. Uniform batches requesting
all values also start this dictionary if needed.

A miss computes the final integer for the actual item. A hit supplies it
in place. The dictionary holds at most 4096 keys and is discarded after
a frame fills it. On ordinary dictionary lookups in batches of at least
eight, adding more than three keys per four positions also drops it.

The first real field change in a frame causes the entire update to be
applied and all reuse to be discarded before scoring. Reassigning equal
integers leaves the state unchanged. This conservative rule also covers
conditional and repeated reads. A change to an unused field loses reuse.

## Long runs and ties

For batches of at least twelve items, matching triples at both ends and
a middle item matching a neighbor suggest long runs. Grouping then checks
every boundary exactly. For all values, each group's answer is repeated
for its length. For ranking, each run contributes one score and a
half-open interval of positions. A stable descending sort keeps tied
intervals in input order. Expanding each interval in increasing order
and stopping at k preserves ties even across separated runs.

For example, runs of lengths 5, 4 and 7 with final scores 9, 3 and 9 give
the first seven winners as 0, 1, 2, 3, 4, 9 and 10. Other batches rank
individual positions with a stable sort or find the first maximum for
a single winner.

## Costs and limits

For n items, the prefix probe hashes at most 32 keys. The two membership
checks and dictionary preparation take at most linear work at ordinary
hash costs. Uniformity and sequence comparisons can scan the batch.
Grouping copies one run at a time to measure its length. With r runs,
ranking takes O(n + r log r + k) work apart from callback costs and
uses space for r spans, the longest temporary run and k winners. Ordinary
ranking takes O(n log n) work or O(n) for a single winner. Returning all
values still requires n output positions.

A repetitive prefix can precede a stream of unique keys. Sampled runs
can surround a rapidly alternating middle. Both patterns can add work
over direct evaluation. Very large integers can make hashing or comparison
expensive, and collisions can make dictionary lookups costly. No decision
based on a sample authorizes returning an unchecked result.

Run `python3 -B -bb check.py` for differential checks against independent
per-position evaluation and a full sort by score and index.
