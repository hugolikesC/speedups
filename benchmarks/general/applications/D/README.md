# Departure status totals and cancellation locations

A dispatch desk receives a full departure list after each bulletin. It counts normal, late, short-turn and cancelled services and highlights the first and last cancellations in the export. A short-turn service ends before its usual terminus.

Each synthetic day covers 28 routes in both directions. Rows give route, direction, departure time, bay and status, separated by tabs. The batch starts with the schedule. Four bulletins each revise one or two departures. The final empty snapshot clears the board at the end of service. Only the complete byte strings reach the client.

## Exact result

A status is the three-byte sequence tab, code, line feed. Codes in count order are N, L, T and C. Count every exact marker, including in binary fragments. An incomplete marker contributes nothing. No other fields are validated. A carriage return before the line feed changes the sequence and prevents a match.

The reply contains byte length, the first two bytes, the last two bytes, the four counts as a tuple, then the first and last zero-based byte offsets of a cancellation's C. Both offsets are −1 when absent. A fragment shorter than two bytes supplies its entire content at each edge.

This example splits the second status field just before its C.

```python
from workload import merge, scan, special

data = b"R02\tA\t0720\t3\tN\nR02\tB\t0730\t12\tC\n"
expected = (31, b"R0", b"C\n", (1, 0, 0, 1), 29, 29)
assert scan(data) == merge(scan(data[:29]), scan(data[29:])) == expected
board = special()
assert board.apply(data) == expected
assert board.apply(b"") == scan(b"")
```

## Two ways to combine work

The merge function checks the two edge fragments where the inputs meet. Each fragment is shorter than a marker, so every match there crosses the join. It adds those matches to the two sets of counts and shifts the right offsets by the left length. The result is the same summary as scanning the concatenation, independent of grouping.

The manual client compares 4,096-byte pages with the previous snapshot. Each page includes up to two preceding bytes and owns every marker ending on that page. Checking the preceding bytes also catches a change just before the page boundary. It recounts changed pages, adds the counts and locates the outermost cancellations in the current bytes. Small snapshots use a direct scan.

Comparison still reads unchanged bytes. The cache holds roughly one snapshot plus the overlapping edges and counts. An insertion near the start can invalidate almost every page.

Run `python3 -B check.py` with Python 3.10 or newer. The checks use an independent byte-by-byte reference, split markers, arbitrary binary data and two clients receiving snapshots in opposite orders.
