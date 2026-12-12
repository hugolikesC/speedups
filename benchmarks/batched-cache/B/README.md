# One evaluation per missing ID

**Batch scratch track.** The cache starts empty. Its size may exceed the
limit within one batch. At every yield it holds exactly the same IDs and
recency order as ordinary least recently used eviction with `K` slots.

`candidate.run(evaluate, batches, max_entries)` returns a one-pass iterator
of fresh lists. Use CPython 3.10+ and a positive integer limit. Requests are
plain strings and the evaluator must be pure and fixed throughout the run.
Results can be plain strings, bytes, integers or `None`.

```python
from candidate import run

batches = [list("abcabc"), ["a"], []]
assert list(run(str.upper, batches, 2)) == [list("ABCABC"), ["A"], []]
```

## Why the call count is minimal

Let `C` be the incoming cache keys and `D` the distinct requests in this
batch. Each ID in `D - C` requires a call under ID-only memoization. The
plain working dictionary keeps every result through the final request.
The first miss evaluates the ID and subsequent occurrences find its value.
In the example the first batch makes three calls, while compulsory admission
with two slots makes six. Both leave `b` and `c` resident, so `a` misses next.

## How recency is restored

* For at most `2K` requests, moving each ID to the end of a dictionary
  maintains oldest-first order. Trim the oldest excess entries once. A list
  matching all keys in order can take a copy of the values immediately.
* For longer lists, first try direct lookups if the first ID is cached.
  A failed trial has made zero calls. Fill misses in request order, then
  scan backwards. The first distinct IDs encountered are the most recently
  used. Stop when all slots are known. If there are too few, append untouched
  old entries in decreasing recency order and trim the tail. A direction bit
  saves reversing this table until a short batch needs it.

For `n` requests and `m` missing distinct IDs, expected dictionary work is
`O(n + K)`, excluding evaluation and key hashing costs. Temporary tables use
`O(K + m)` slots. The output and a possible abandoned lookup pass use
`O(n)` references. Only the bounded dictionary and its direction persist
as cache state. No request or output list is kept for later reuse.

A difficult case is a long run of one cached ID followed by one new ID
with many other old residents. The speculative lookup fails near the end,
then the backward scan can visit every request. Ordinary LRU also needs
only one call. The extra passes can make this method slower.

## Check

```sh
python3 -B check.py
python3 -B check.py --exhaustive
```

The check compares first-miss traces and ordered outputs with an independent
oracle. Inserting fresh keys before probing distinguishes different eviction
orders. It also reuses an input buffer and edits earlier output lists.
The optional second command checks every sequence of zero to seven requests
over three IDs, with four starting histories and eviction probes for each
capacity from one to three. This adds 78,720 short streams.
