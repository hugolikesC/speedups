# Reusing an ordered projection across packed bytes

A horizontal resize can use the same pixel positions on every scan line. A ranking can move every checkpoint column by the same permutation. Both are instances of `gather(order, fields)`. For each field, return the bytes at the requested positions in order, including repeated positions.

```python
from trial import gather

order = (2, 0, 2, 1) * 4
fields = (b"ABC", b"123", b"xyz", b"rst")
assert gather(order, fields) == (b"CACB"*4, b"3132"*4, b"zxzy"*4, b"trts"*4)
```

The input is a tuple of valid nonnegative integer positions and a tuple of equal-length plain byte strings. The result is a tuple of byte strings. Input validity is a precondition. The method retains no state between calls.

## How the lookup works

A 256-byte source slice can serve directly as the table for `bytes.translate`. The string being translated holds **offsets**. Every input byte selects one output byte from the source slice. Short fields can be padded because all offsets are valid. The same offsets work on every field.

For wider fields, source position x permits table starts from x − 255 through x, clipped to the field. Intersect these intervals until the next request would make the intersection empty. Emit that group and start another. Each group is a consecutive part of the requested order, even when the source positions move backwards. The longest feasible first group can replace the first group of any cover, shortening or removing later groups. Applying that argument to the suffix proves that the completed plan uses the fewest contiguous output groups under this table constraint.

## Reproduction

Run `python3 -B check.py` with Python 3.10 or later. It loads `trial.py` by path and checks independent full outputs, saved replies, stable ties, boundary widths, 1,024 short orders against a minimum-cover calculation and 768 fixed-width mask projections.

`cases(seed)` supplies synthetic jobs. Each of `direct(payload)`, `strong(payload)` and `optimized(payload)` derives the order from the same raw job and returns the entire answer.

| Job | Computation and result |
|---|---|
| first | Map output pixel centres to source pixels and return resized grayscale scan lines. |
| second | Stably sort vehicles by elapsed time. Return vehicle indices, sorted times and reordered throttle readings at every checkpoint. |
| third | Remove weekends and closures from four years of machine schedules. Return the open day indices and every machine's settings. |
| adverse | Read warehouse attributes in requested product order. Widely scattered references interrupt almost every table. |

## Costs and limits

Direct maps each field's indexing method over the order. Strong builds one `operator.itemgetter` for the whole order and packs each returned tuple. Optimized uses the table plan, falling back to strong for fewer than four fields, fewer than 16 requests or a nonfinal group shorter than 16. These cutoffs are heuristics. A late jump can waste most of a planning pass.

For C fields, K requests and P groups, the completed plan takes O(K) setup and CK internal byte lookups across CP translations. The wide path slices 256 bytes per table, including overlaps. Multi-group results stage K fragment bytes per field before joining them. The short path may pad each field to 256 bytes. Strong instead creates a temporary tuple of K items per field when K is at least two. All paths return CK data bytes plus any job-specific indices and times. The inputs start packed. Converting unrelated object records to this layout would be an extra cost.

For seed 1 the resize emits 60,340 bytes in 140 translations. The ranking emits 27,008 bytes in 128 translations. The calendar emits 47,328 bytes in 288 translations. The warehouse job declines at the second request. These counts describe the work and make no elapsed-time prediction.
