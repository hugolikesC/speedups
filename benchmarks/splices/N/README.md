# Rack inventory

A warehouse dashboard reports the size of a bin inventory and four counts that need attention. Each bin occupies one byte. Values 1–252 are ordinary stock quantities. The other values are separate states.

| Byte | Meaning |
| --- | --- |
| 0 | Empty |
| 253 | Recount required |
| 254 | Access blocked |
| 255 | Awaiting survey |

`scan(data)` returns `(bins, empty, recount, blocked, unseen)`. For example, a fresh reading of 12 units replaces two bins when a divider is removed.

```python
from workload import merge, scan, special

report = special(bytes([7, 0, 253, 254, 255]), scan, merge)
assert report.value() == (5, 1, 1, 1, 1)
assert report.replace(1, 3, bytes([12])) == (4, 0, 0, 1, 1)
```

## Editable table

`cases(seed)["rack-inventory"]` gives the initial bytes, scan and merge functions and a list of edits. The synthetic inventory starts with 512 racks of 12–20 shelves, each with 16 bins. Each round picks six different regions by rack index. A rack arrives, one bin is corrected, adjacent shelves are blocked, a rack changes capacity, one shelf is surveyed and another rack is retired. Offsets refer to the table immediately before each edit. The rack layout guides generation only.

| Seed | Initial bins | Final bins | Bytes across all 97 states | Initial bytes plus removed and inserted spans |
| --- | ---: | ---: | ---: | ---: |
| 1 | 129,872 | 130,048 | 12,628,272 | 148,096 |
| 2 | 132,112 | 132,000 | 12,840,000 | 150,272 |

The last two columns compare the lengths of inputs to whole rescans and local updates. They exclude repeated passes for each marker, equality checks and buffer movement. All 96 edits change bytes in both histories. Two edits for seed 1 and four for seed 2 leave all counts unchanged.

## Why the updates work

Each byte contributes one bin and at most one marker. Summing the five coordinates is associative and the empty input contributes five zeros. A split anywhere, even inside a shelf, partitions these contributions exactly. The summary contains counts only. It cannot locate particular bins.

The specialist owns a bytearray and the latest immutable tuple. It counts markers in the removed interval before changing the buffer, then adds the counts from the incoming bytes. It writes changed bytes even when the totals stay equal, since a subsequent deletion may distinguish their positions. A single corrected bin needs only its old and new codes. When more than half the old table disappears, scanning the updated table involves fewer old bytes.

For an old size `n`, removal length `r` and insertion length `a`, counting takes `O(1 + a + min(r, n-r))` work. Reading the report is constant time. A resize may shift the suffix or reallocate the buffer, so a whole update can still cost `O(n + a)`. Storage scales with the current table. The method relies on additive counts and the one-byte record format.

## Check

Run `python3 -B -bb check.py` with Python 3.10 or newer. The check compares each answer with a full scan and an independent frequency count. It exercises all byte values, all splits of a byte alphabet, both merge groupings, equal-count permutations, empty tables, repeated reads, retained answers and interleaved edits.
