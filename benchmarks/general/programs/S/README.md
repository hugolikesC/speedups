# Updating many mixtures with one integer

Changing one lamp can affect every pixel in a preview. Changing a part can
affect every assembly. Reclassifying one event type can affect every window
of a log. In all three, each output position uses a fixed quantity of each
source. **Store the quantities for one source as digits of an integer.**
One multiplication and addition then update every position that uses it.
The integer grows with the number of positions.

Use Python 3.10 or later with only the standard library. Run
`python3 -B check.py` to compare all ordered replies against independent
definitions. The checks include both seeds, empty inputs, duplicate writes,
changed and restored records, maximal channel values, the full 256-ID
catalog and windows too long for the packed path.

```python
from trial import direct, strong, optimized

# Each row lists quantities of two parts. The second part changes twice.
rows = (bytes([2, 3]), bytes([1, 0]))
parts = ((110, 10, 10), (42, 2, 2))
edits = (((1, (52, 2, 2)),), ((1, parts[1]),))
job = ("kit", rows, parts, edits)
assert direct(job) == strong(job) == optimized(job) == ((80, 10), (95, 10), (80, 10))
```

## Inputs and replies

`cases(seed)` returns four synthetic jobs in the order described by
`label()`. A job is `(operation, rows, records, batches)`. Rows are fixed
byte strings. Up to 256 source records are indexed from zero. Each batch is
a tuple of `(index, replacement_record)` pairs in application order. Later
writes win. All sequences outside the byte strings are tuples. Each method
returns an immutable tuple containing the initial answer followed by a
complete answer after every batch, including empty ones.

| Operation | Raw records and rows | Answer per snapshot |
| --- | --- | --- |
| `light` | Three RGB bytes per lamp. Each pixel has one byte of weight per lamp, summing to at most 256. | Three byte planes in RGB order, each weighted sum rounded down after division by 256. |
| `kit` | Each part has `(gross grams, tare grams, units)`, with positive units and net grams in 0–65535. Each assembly has one quantity byte per part. | Ordered tuple of assembly weights. Round each part's net grams per unit up before multiplying by quantity. |
| `log` | Each category has `(severity, muted)`. Each window contains raw category IDs in event order. | One byte per window, 1 when at least eight events have severity 3 or above and are unmuted, otherwise 0. |

Callers supply well-formed inputs. A source change must apply uniformly
wherever that source occurs. A layout change requires a new job.

## Three implementations

- `direct` maintains current source values and rebuilds the reply with dot
  products or byte translation and counting. It already computes the three
  lighting channels together.
- `strong` keeps the current vector of totals. It discovers a column only
  when needed and applies differences using built-in arithmetic over that
  column. In a log, building a column counts one category's occurrences in
  every window. When a batch has at least half as many writes as there
  are source records, it recomputes the totals from the rows.
- `optimized` transposes the input inside each call, builds packed columns
  and updates one integer. If there are fewer rows than records it chooses
  `strong` to avoid eager indexing. This heuristic uses the initial shape
  alone. Both incremental methods use direct evaluation when a log window
  exceeds 255 events. Neither method inspects later edits.

Let `a[j,k]` be the quantity of source `k` in row `j`. In logs this is
the number of occurrences. For base `B`, column `C[k]` is the sum of
`a[j,k] * B**j` over all rows. With source values `v[k]`, the packed
total is the sum of `C[k] * v[k]`. A replacement
adds `C[k] * (new - old)`. By distributivity this restores the exact
total even for a negative change. Each final digit stays in range after
each individual replacement, so extracting digits in little-endian order
recovers the independent row results.

- Lighting uses six bytes per pixel. Encode one lamp as
  `red + green * 2**16 + blue * 2**32`. The three 16-bit channel sums
  each fit because `255 * 256 = 65280`. The upper byte of each channel
  gives the requested intensity.
- Assemblies use four bytes per row. The largest possible total is
  `256 * 255 * 65535 = 4278124800`, below `2**32`.
- Logs use one byte per window. Disjoint categories contribute at most
  the length of the window. Byte translation converts counts from 0 to
  255 into the threshold flags.

## Cost and limits

For N rows, K sources and w bytes per digit, the base is `256**w`. Packed
setup builds K columns of N digits. Dense rows require a transpose of
`N * K` bytes. Log setup counts each category separately in every window,
scanning the input K times. The columns have `N * K * w` bytes of digit
capacity, plus Python integer overhead. Each changed source uses a
bounded-size multiplier and arithmetic on up to `N * w` bytes. A changed
total needs another `N * w` bytes of extraction plus the returned objects.
Keeping all answers costs space proportional to the number of published
values.

For example, the 144-pixel case has 12 sources and 48 changes. For both
checked seeds the vector control applies 6,912 individual pixel corrections.
The packed path applies 48 wide corrections after constructing 12 columns
of 864 bytes each. Both publish 33 complete RGB snapshots. These counts
describe different operations and do not predict elapsed time.

The adverse job has 96 categories, 16 windows and five broad replacements.
The shape guard delegates to the vector control. The checks also force the
packed kernel there. Short jobs with many unused categories can still pay
for a largely unnecessary index, and the guard may reject useful packing
on a long replay. This technique combines incremental linear updates with
familiar carry-free digit packing. It requires proven numeric bounds and
fixed coefficients. Arbitrary interactions between sources do not fit.
