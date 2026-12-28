# Update a complete view from changed input cells

An order editor, a grayscale layer preview and shuttle signs all display a
fixed row of computed values. After every batch of edits the caller needs
all values in order. Most batches change only a few. The fourth job reprices
every discount band together to exercise dense invalidation.

## Contract

`cases(seed)` supplies four jobs. Pass any job to `direct`, `strong` or
`optimized`. Each job is `(tag, n, initial, batches)` with n positive.
The input cells are a tuple of plain integers. Each batch is a tuple of
valid `(cell_index, new_value)` writes applied in order. A result contains
the initial tuple of n answers and one complete tuple after every batch,
including empty batches. Each job starts with fresh state.

| Tag | Cell layout | Output at index i |
|---|---|---|
| order | n quantities, n unit prices in cents, n zero-based band indices, then discounts in basis points | Discounted line amount, rounded half up to cents. Zero units give zero. |
| layers | n opacity bytes, n foreground intensities, n background intensities, all stored as integers in 0–255 | Nearest integer blend, with 255 fully opaque. |
| shuttle | n next-stop indices in 0 through n−1 | The next three stops from i, following the current links. |

For example, change the destination of stop 1 from 2 to 3.

```python
from trial import optimized

job = ("shuttle", 4, (1, 2, 3, 0), (((1, 3),),))
assert optimized(job) == (
    ((1, 2, 3), (2, 3, 0), (3, 0, 1), (0, 1, 2)),
    ((1, 3, 0), (3, 0, 1), (3, 0, 1), (0, 1, 3)),
)
```

Sign 2 reads cells 2, 3 and 0. Its route stays valid even though stop 1
appears in its output.

## Methods

* `direct` recomputes the entire view with ordinary list indexing.
* `strong` records the current set of input indices for each answer. It
  tests a single changed key by membership or several by set disjointness,
  then reevaluates only intersecting queries and refreshes their sets.
* `optimized` records readers in the other direction. Reading cell k sets
  bit i in its integer mask. A changed cell contributes its mask to the
  pending queries, then clears that mask. After the batch, reevaluate each
  pending index once in ascending order. Every read renews its bit.

Each query is pure and deterministic, reads all changeable data through
the supplied indexer and returns immutable values. An unscheduled query
can only see the same previous reads, so its control flow and result are
unchanged. Clearing a mask is safe because all its readers are already
scheduled. A former reader can cause an extra evaluation when an abandoned
cell changes. Its old bit then disappears unless renewed. A write restored
later in the same batch can also trigger extra work.

Both incremental methods switch to direct evaluation on the first batch
that schedules every query, including that frame. This avoids maintaining
a dense index during repeated bulk updates. A single broad update can
also sacrifice later sparse reuse. Neither method looks ahead.

## Costs and replay

All methods initialize the cells and evaluate n queries. Each frame copies
n answer references into a tuple. The strong control tests n read sets per
changed batch. The indexed method instead unions one mask per changed write
and extracts one bit per scheduled query. Every tracked read also pays for
a set insertion or mask update. With C cells and W machine digits per n-bit
mask, indexed storage is O(CW + n) beyond the outputs and inputs, and each
mask operation can cost O(W). Wide views, high turnover and dense fanout
can outweigh the saved discovery work. The control uses space proportional
to the current read sets plus the cell and answer arrays.

For example, the first seed's shuttle job swaps two links in each of 72
batches. The control tests 160 × 72 = 11,520 sets. The index unions and
clears 144 masks and extracts 575 pending bits. Including setup, the index
tracks 2205 reads versus 1773 for the control because it sometimes revisits
former readers. All three methods deliver 11,680 ordered routes.

Run `python3 -B check.py` with Python 3.10 or later. It checks complete
ordered frames against an independent computation, including branch changes,
cycles, repeated writes, retention and both generated seeds. Its separate
counting wrapper reports query calls, reads and tracked reads. These counts
exclude the set tests, mask operations and unavoidable output copies.
