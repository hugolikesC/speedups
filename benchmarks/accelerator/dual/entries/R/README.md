# Ordered reuse for a two-stage map

`run(prepare, finish, items)` accepts a tuple and two pure deterministic functions. It returns a tuple in input order. For example, a timetable can turn departure minutes into hourly headings.

```python
from candidate import run

times = (0, 5, 60, 95, 119, 1439)
headings = run(lambda minute: minute // 60, lambda hour: f"{hour:02d}:00", times)
assert headings == ("00:00", "00:00", "01:00", "01:00", "01:00", "23:00")
```

All departure times differ. The intermediate hour repeats, so the formatter can share the completed headings for midnight and 1 am.

## One lookup per active stage

Each stage keeps separate dictionaries for exact integers, strings and bytes. A run of one type uses the same bound dictionary method. A type change selects the appropriate method by type identity. This keeps text and bytes apart even when their hashes collide. Booleans, subclasses and other objects bypass that stage's lookup.

At position i, `setdefault` records i for a new key or returns its earlier position. An earlier position always points into the completed output. An input hit skips both calls. An intermediate hit skips only the final call. The method never tests the answers themselves, so false values and unhashable results are safe. Callbacks must allow equal primitive values of the same exact type to be interchanged.

## When probes miss

Up to four items run directly. Longer jobs check for reuse in groups of 64. If only intermediate values repeat, input probes pause for up to 512 positions. If neither stage finds a hit, a direct stretch starts at 64 positions and doubles up to 512 on successive misses. The last group stays available for another check. The algorithm can miss repeats during a pause. Hashing fresh keys or frequently switching types may cost more than a cheap callback.

Before a group, each active stage reserves room for all possible new keys. It clears its three tables together if they could exceed 4096 entries combined. This can evict useful keys. All tables are local to the call. The output list and final tuple require linear space.

A direct stretch uses nested maps in item order. A short result signals callback `StopIteration` and raises `RuntimeError` before any further calls. Explicit calls convert the same exception directly. Other errors propagate, including callback `KeyError`.

Run `python3 -B -S -bb check.py` with CPython 3.10 or newer.
