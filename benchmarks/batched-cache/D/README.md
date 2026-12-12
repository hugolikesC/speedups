# Protecting the next request

This is the strict track. Each cold run has K slots, admits every miss and
serves requests in order. IDs are plain strings. A pure, fixed evaluator
returns a plain integer (excluding booleans), string, bytes or `None`.
Use CPython 3.10+ with the standard library.

```python
from candidate import run

rows = run(str.upper, [["a", "b"], ["c", "a"]], 2)
assert list(rows) == [["A", "B"], ["C", "A"]]
```

The example evaluates `a` only once. An ordinary least recently used
cache (LRU) would evict it for `c` and immediately need it again.

## How it works

Only a miss at capacity waits for one more ID in the same list. A trailing
miss uses ordinary eviction. With K equal to one every eviction is ordinary.

Write the full cache from oldest to newest as `a b R`, where R is the
remaining sequence. Suppose the next two IDs are an absent `x` and then
`a`. Ordinary LRU misses twice and ends at `R x a`. Here we keep `a`,
evict `b`, admit `x` and serve the hit on `a`. The final order is again
`R x a`. All other steps agree with LRU. Induction gives the same keys
in the same order at every batch boundary.

The implementation uses an ordered dictionary. It temporarily holds the
oldest entry outside that dictionary, still counting it as one slot.
It discards one entry before calling the evaluator, then appends the two
answers in order on a protected pair. The second answer comes directly
from the held entry. The dictionary and its ordering links use O(K)
space. The pending ID and held tuple take constant extra space. Each
batch returns a fresh list. The code never reads an output list.

## Bound and limits

For M ordinary misses and P protected pairs, the evaluator runs exactly
M − P times. Its calls form a subsequence of LRU's calls. Each pair uses
two disjoint ordinary misses after the first K fills, so

```text
P <= floor(max(0, M - K) / 2)
```

Cycling through K + 1 distinct IDs in one batch attains this bound for
K at least two. Taking the earliest eligible pair maximizes the number of
disjoint pairs of this form. It can replace the first pair in any optimal
selection without disturbing later pairs.

There is no time guarantee. A hot cache or all new IDs give no savings,
and the Python loop can cost more than a C implementation of LRU. Some
useful hits lie farther ahead. Starting at `a b c`, the batch `x c a`
gets no saving here. Evicting `b` on `x` would save a call and still end
at `x c a`. Costs can also vary. Starting at `a b`, the batch `c a b`
saves a call on `a`. Waiting to protect `b` could be worth more.

## Checks

```sh
python3 -B check.py
```

The checks compare call traces with a per-request list model and count
disjoint pairs independently. They cover every split of five requests over
four IDs at K from one to three, mixed batches, eviction order, edited
lists and adverse cases. CPython reference counts check list lifetimes
and the release of the evicted result before evaluation.
