# Reuse ordered records across successive exports

A live view often appends complete rows or drops a prefix while adding
new rows. Verify the shared bytes once and reuse the corresponding run
of immutable answers. This can avoid splitting, allocating, hashing and
looking up individual records already present in a per-job cache.

## Interface

`cases(seed)` supplies four jobs. Each input is `(operation, snapshots)`
with an ordered tuple of ASCII byte strings. A snapshot contains nonempty
LF-delimited records, with no carriage returns. The final LF is optional.
Empty snapshots are valid. Each function returns a tuple of snapshots of
results in original order, preserving duplicates. Row computations must
be pure and independent of position, neighbors and time. All dependencies
must be in the record or fixed by the operation for the entire call.

* `orders` reads item ID, quantity, unit cents and rebate in basis points.
  It returns ID, gross cents, discount rounded half up and net cents.
* `geometry` reads a feature ID followed by one or more integer coordinate
  pairs. It returns ID, minimum x, minimum y, maximum x and maximum y.
* `search` reads a byte key, a space and text. It returns the key and
  sorted unique lowercase words as bytes. The last case shuffles this
  same corpus repeatedly to challenge reuse.

The numeric fields are whitespace-separated integers. Quantities and
prices are nonnegative, rebates range from 0 to 10000. Use values whose
inputs and results fit in 256 bits.

## Example

```python
from trial import optimized

job = ("orders", (b"2 3 100 1250\n7 2 80 0\n", b"7 2 80 0\n2 1 99 500\n"))
assert optimized(job) == (
    ((2, 300, 38, 262), (7, 160, 0, 160)),
    ((7, 160, 0, 160), (2, 99, 5, 94)),
)
```

The second snapshot starts with the former last row. Its answer carries
over. Item 2 has changed and needs a new calculation.

## Controls, discovery and limits

`direct` splits each snapshot and computes every row. `strong` adds a
fresh per-call dictionary cache keyed by exact row bytes and returns the
previous result for an identical snapshot. `optimized` uses that same
cache and checks whether the previous snapshot is a prefix. Otherwise it
locates the first current row after a line boundary in the previous bytes
and verifies the **entire** candidate suffix against the current prefix.
The previous suffix must end at an LF. Counting LFs before its start
gives the number of answers to drop. Only the new tail is split and sent
to the cache. One failed candidate falls back to the strong path. A
duplicate anchor can hide a later match without affecting correctness.

All methods pay for the first view. The cached variants parse each
distinct row once. The benefit over the stronger control depends on
whether skipped splits and dictionary lookups pay for byte searches,
validation, slicing and tuple assembly. A changed view may still copy a
linear number of result references. Temporary byte slices can span a
whole view. Both caches retain unique rows and their results for the
duration of the job, in addition to the returned snapshots. A shuffled
view or an interior edit can add search work with no saving. Frequent
unrelated inputs favor direct computation.

Run `python3 -B check.py` from this directory on Python 3.10 or newer.
It checks the four jobs for seeds 1 and 2 in both directions, worked
answers, retained results, and exhaustive short snapshot transitions.
