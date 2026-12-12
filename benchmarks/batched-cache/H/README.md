# Black-box checks for bounded batch reuse

**The cache limit applies at batch boundaries.** The iterator may use
temporary storage within a batch. It measures evaluator calls, with no
timing or performance claim. Use CPython 3.10+ and the standard library.

```sh
python3 -B check.py
```

To check an implementation, pass its callable directly. The example below
uses the included ordered control.

```python
from probe import audit
from check import _ordered

report = audit(_ordered)
print(report)
```

The callable takes `(evaluate, batches, max_entries)`. It must start cold
and yield one fresh plain list of answers for every plain list of string
IDs. `audit(run)` returns a dictionary with `ok=True` on success. It raises
on a failed check or propagates an exception from the implementation.

## What the probe observes

An independent list model tracks least recently used (LRU) order, oldest
first. For each batch the probe records the callback IDs and checks three
conditions.

1. Every requested ID absent from the incoming LRU set must be evaluated
   at least once. This catches reuse of evicted answers and cross-run leaks.
2. Every callback must use a plain string ID from the active batch.
3. The call count for this batch cannot exceed ordinary LRU misses. Savings
   from earlier batches cannot conceal extra calls later.

For example, at capacity one a cold batch `[A, B, A]` needs two or three
calls. The next batch `[A]` needs zero. Remembering only the first occurrence
of each ID can produce the right first answers but leave B in the slot.

To check eviction order, replay a prefix from cold, insert a chosen number
of new IDs one at a time, then request all expected survivors together.
They must all hit. Each displaced ID is then requested separately and must
miss. Each eviction depth gets a new run, so probing one depth cannot
repair the order before the next test.

The caller edits, resizes and recycles lists, sometimes using an edited
answer list for the next input. It checks earlier buffers for unexpected
writes. Values include `None`, zero, empty text and empty bytes. Exact types
matter because a boolean can compare equal to an integer. Other cases cover
513 empty batches, long scans, distinct Unicode spellings, and every split
of every four-request sequence over three IDs at capacities one and two.

## Reading the report

The controls cover 920 cold runs, 8,118 batches and 27,665 requests per
audit. Full within-batch reuse takes 13,285 calls. Ordered LRU takes 14,302.
The self-test accepts three controls and rejects 26 deliberately broken
programs, checking the reason for each rejection.

* `min_calls`, `calls` and `lru_calls` give the summed lower bound, observed
  count and upper bound.
* `primed_runs` counts runs that pull the first batch during construction.
  Preparing the first batch is allowed. Pulling another batch or checking
  for end of input before yielding the current answer fails.
* `matches_lru_trace` reports whether the exact ordered callback sequence
  matched LRU in every batch. Reordering calls can be legal on this track.

The checker keeps caller buffers, snapshots and a current call log for
testing. It cannot detect unused hidden references or certify peak storage,
compulsory admission or the private eviction order on untested inputs.
A matching call trace alone cannot certify the stricter service-time track.
