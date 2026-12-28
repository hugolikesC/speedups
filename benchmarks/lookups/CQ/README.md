# Daily shelf prices

`cases(seed)["shelf-price-history"]` returns a tuple of daily prices in cents and
a list of report requests for one synthetic product at one store. Day zero is
the first observation. Each of 60–80 cycles has 16–35 regular days followed by
a flat 3–14 day discount. The regular price is drawn every six cycles.
Each report compares trailing windows a year apart, reviews promotions and
their preceding fortnights, and adds custom lookbacks. Some reports contain
empty or repeated intervals. Only a local seeded `Random.random` stream is used.

The history spans 1,140–3,920 days. Each of 72–88 requests contains at most 76
intervals. The twelve year-over-year windows alone cover 1,464 days per
request counting overlaps, and no interval exceeds 730 days.

`special(spec).apply(request)` returns one pair per half-open range in order.
Each pair holds the minimum price and its earliest original day. The first
range below starts inside a sale and includes a later sale at the same price.

```python
from workload import special

index = special((499, 399, 399, 499, 399, 399))
assert index.apply(((2, 6), (3, 6), (4, 4), (2, 6))) == (
    (399, 2), (399, 4), (None, None), (399, 2)
)
assert index.apply(()) == ()
```

## Index of price cuts

A first minimum strictly after the left endpoint must be cheaper than its
predecessor. Keep only these price cuts as ordered `(price, day)` pairs.
Let `prefix[t]` count cuts before day `t`. For nonempty `[l, r)`, compare day
`l` with cuts in `[prefix[l + 1], prefix[r])`. Day `l` wins any tie.

A sparse table stores the lexicographic minimum for each power-of-two block
of cuts, combining two half-sized blocks per entry. For a nonempty slice of
cuts, a lookup by count selects the largest fitting width. The blocks of this
width at both ends cover the slice. Overlap leaves the minimum unchanged.

For N days and D cuts, construction time and storage are O(N + D log(D + 1)).
A request of Q intervals takes O(Q + 1) time and O(Q + 1) space including
the reply. The index is static and retains no queries. The prefix counts
still require linear space on flat histories. On a strictly falling history
the table grows to O(N log N).

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The check compares both seeds and adversarial histories against a direct
scan, interleaves indexes and verifies retained replies.
