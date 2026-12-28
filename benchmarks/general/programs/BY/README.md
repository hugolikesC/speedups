# Verified uniform batches

When requests already arrive in batches of catalog IDs, a uniform batch
can repeat one immutable answer. The optimization targets the work of
assembling the answer **after** ordinary catalog lookup has already
eliminated repeated conversions.

Each job is `(tag, records, batches)`. All sequences are tuples and every
ID is a nonnegative integer index into this job's immutable records.
For each batch return a tuple containing one result per ID in order.
The outer tuple preserves batch order, including empty batches.

| Tag | Catalog record | Per-position result |
|---|---|---|
| `kits` | Component weights in whole grams | Packed weight in grams |
| `rgb` | Three bytes in red, green, blue order | Six lowercase hex digits |
| `notices` | ASCII message fragments | Text with one space between fragments |

```python
from trial import direct, strong, optimized

job = ("kits", ((10, 5), (30, 2)), ((0, 0, 0), (0, 1, 0, 0, 0), ()))
expected = ((15, 15, 15), (15, 32, 15, 15, 15), ())
assert direct(job) == strong(job) == optimized(job) == expected
```

## Controls and selection

- `direct` maps the conversion over records at the requested positions.
- `strong` converts the catalog once per job and gathers each row with
  `operator.itemgetter`, handling empty and singleton rows separately.
- `optimized` builds the same table. Different first, last or middle IDs
  rule out a uniform row immediately. Otherwise `tuple.count` verifies
  every position in a built-in loop. A full match uses tuple repetition.
  Any mixed row uses the same indexed gather as the strong control.

The count prevents a false match in the second batch of the example.
New jobs rebuild the table even when their IDs are unchanged. This requires
pure conversions and shareable immutable results. It does not preserve a
requirement for separate mutable copies or per-request side effects.

## Costs and replay

For N positions, B batches and K catalog entries, direct performs N
conversions. Both table methods perform K, including unused entries.
If U positions lie in H uniform rows, the candidate makes N − U + H table
selections. It adds up to three probes per nonempty row plus a scan of
every row passing those probes. All methods write N result slots and B
row slots. The table uses K references. The candidate additionally
collects B row references in a list before converting it to a tuple.
No cache survives the job. Forming batches from a flat stream would add
work outside this contract.

The supplied jobs model packing waves, banded artwork, transit alerts
and a detailed image with repeated border colors. Every row in the last
job contains multiple colors. A center divider in some
rows forces a failed full scan before gathering. Short batches, unused
catalogs and mixed data can all favor a control.

Run `python3 -B check.py` with Python 3.10 or newer. The check verifies
both seeds, every row of length zero through six over three IDs, changed
catalogs, concealed edits, output types, size bounds and retained answers.
