# Reusing report rows before decoding

Each job receives a series of complete binary snapshots of a table. The
caller needs every row of every report in order. A small correction often
leaves many records intact, even if inserting a record moved a long suffix.

## Interface

`cases(seed)` supplies four jobs. A payload is `(operation, frames)`, where
each frame is `(option, data)`. The option is a plain 32-bit integer and
the data is a bytes object containing complete fixed-width big-endian rows.
Each function returns a tuple of reports. Each report is a tuple of answers
in the order of that frame, including duplicates.

| Operation | Record | Option | One answer |
| --- | --- | --- | --- |
| `departures` | `>HHBB` route, minute, bay, delay flag | Local minute offset | Sign text, with time wrapped at midnight |
| `cartons` | `>4H` three dimensions in mm and mass in g | Density in g per litre | The greater of mass and volume weight rounded up to grams |
| `signal` | `>8h` eight signed samples | Zero point | Minimum and maximum after subtracting the zero point |

The first three streams revise departures, add or remove cartons and correct
samples. The last one keeps a short fixed dispatch list ahead of repeated
carton sizes in changing order.

```python
from struct import pack
from trial import direct, strong, optimized

light = pack(">4H", 100, 100, 100, 120)
heavy = pack(">4H", 100, 100, 100, 300)
before = light * 64
after = light * 32 + heavy + light * 32
job = ("cartons", ((180, before), (180, after), (200, after)))
reports = optimized(job)
assert reports == direct(job) == strong(job)
assert reports[1] == (180,) * 32 + (300,) + (180,) * 32
assert reports[2][0] == 200
```

## What can be skipped

`direct` uses `Struct.iter_unpack` and `itertools.starmap` on each frame.
`strong` adds a per-option `functools.cache` on the decoded fields and
reuses the last report for that option if the full snapshot is unchanged.
A row-cache hit still requires decoding the fields and looking up the key.

`optimized` adds a check before decoding. For each group of 32 records,
it tests the old bytes at the same row position. If the length changed, it
can also test the position at the same distance from the end. For a group
starting at row `i`, the second candidate is `i + old_rows - new_rows`.
Negative positions are rejected. The final group can be shorter.

An exact match at either position justifies copying the old answers because
the option is identical and each answer depends only on its own fields.
A miss goes through the same decoder and row cache as `strong`. This requires
position-independent rules and immutable answers. It needs no edit history,
change hints or knowledge of later frames. All caches expire on return.

## Costs and limits

The first frame for each option pays the full setup and decoding cost.
Subsequent changed frames can still take linear work. Byte slicing and
comparison cost work proportional to the bytes examined. Even matched
groups require copying output references through a temporary list. Besides
the full answers, storage covers the distinct decoded keys and results,
the last snapshot per option and a temporary report under construction.

If either frame has fewer than 64 records or neither edge group matches,
the method falls back to the row cache. Changes at both ends can hide an
unchanged middle. The fixed dispatch list presents the opposite problem.
Its matching first group admits a block walk even though most other
positions have changed. Cheap lookups can make that extra work a loss.

Run `python3 -B check.py` with Python 3.10 or later. A separate field decoder
checks every answer. Additional histories exercise empty tables, repeated
rows, shifted tails, option changes and block boundaries. The checks print
decoded record counts for `strong` and `optimized`, followed by rule calls.
