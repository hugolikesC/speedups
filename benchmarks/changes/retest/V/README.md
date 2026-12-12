# V — Validate the last read set with live dictionary views

`candidate.run(evaluate, initial, frames)` follows the [edit-stream contract](../../PLAN.md).
It keeps one answer and one record of observed key-value pairs per request ID.
It uses no thresholds, profiling or reverse dependency index.
The target is the same sequence of evaluations and reads as `controls.validate`,
with less interpreter work on cache hits.

## Why it works

For a general lookup the check is `trace.items() <= state.items()`. CPython
executes the subset test in C. Both views stay live, so a cache entry can
keep the same view as its dictionary is cleared and refilled. A failed check
always replaces the trace, even when the answer stays equal. Repeated reads
of a key agree within a frame, so a single pair suffices.

An absent field matters as much as a present one. The private state uses
`None` for deletions. Reading an unseen key also inserts `None` with
`setdefault`, making an unchanged absence pass the subset test. Stored values
under this contract have exact type `int`, `str` or `bytes`, with no `bool`.
Equality on the possible read results therefore implies equal type too.
Answers can include booleans and are retained without conversion.

If every prior read would return the same value, determinism forces the
first read, its answer and each subsequent branch to agree in turn. This
also covers computations that perform no reads. A new key on another
branch is discovered when an earlier read changes and triggers reevaluation.

## Consecutive frames

When the request list repeats immediately, all its entries were valid
at the preceding frame boundary. An empty edit needs no check. A one-key
edit can only break a trace containing that key with a different value.
For larger edits we test complete traces. The repeated list of cache entries
is built on the first repetition. Duplicates share the mutable entry, so a
refresh serves later occurrences too. A private copy of the ID list protects
the comparison when the caller recycles frame containers.

A changed request list, even an empty one, ends the shortcut. Any returning
ID then receives a full check because it may have skipped several edits.
Each frame yields a fresh list. The iterator consumes one frame at a time.

## Costs and limits

For an unchanged list of length *m* and at most one edit, lookup and output
take expected O(*m*) dictionary operations plus the work of any necessary
refreshes. General validation can inspect every pair of every requested trace.
These counts exclude variable hashing and comparison costs. Memory grows with
all distinct IDs, their latest read sets, the last request list and all
state keys ever written or read, including missing keys. Cold IDs and
frequent layout changes can cost more than a scalar loop.

The original twelve F/G/H/J/O/P streams were open development data for
selecting the representation and shortcuts. Separate unseen workloads are
needed to evaluate transfer.

Run `python3 -B check.py` here on Python 3.10+. The independent test compares
exact answer types and values against direct evaluation, and call traces
against a scalar oracle. It recycles inputs, changes earlier output lists,
edits keys during empty frames and switches branches with equal answers.
