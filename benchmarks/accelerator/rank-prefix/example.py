"""Run with the matching Speedups Prefix wheel installed."""
from speedups_prefix import rank

# The last field identifies the original row. It is never an ordering key.
deliveries = ((b"NE", 7, "A"), (b"NW", 2, "B"), (b"NE", 3, "C"),
              (b"NE", 3, "D"), (b"NW", 1, "E"))
first = rank(deliveries, 0, 1, limit=2)
assert first[0] is deliveries[2] and first[1] is deliveries[3]
print("First two by district and day", first)

urgent = rank(deliveries, lambda row: row[1], 0, limit=3)
assert all(row is deliveries[i] for row, i in zip(urgent, (4, 1, 2))) and len(urgent) == 3
print("First three by day and district", urgent)
