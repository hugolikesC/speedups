# Numerical batches with partial reuse

`cases(seed)` yields three tuples of `(name, fn, make_items, key)`. Each factory recreates a fresh list for the same integer seed. All results are exact integers. The factories expand the seed into a deterministic byte stream using SHAKE-256. Input tuples and projected keys are never hashed during generation.

## Matched grid calculations

For a point `(x, y)` on an integer lattice, `gcd(x, y)` counts the primitive intervals from the origin to that point. Each grid batch starts with 96 pairs of points. One point in each pair has `x = 4*y`. The other adds a positive odd displacement to `x` before scaling. Four passes visit all 192 points in seeded order. One member of each pair stays at scale 8 while the other takes scales 8, 9, 10 and 11.

* `j-skew-grid` repeats the displaced points and varies the scale of the aligned points.
* `j-aligned-grid` repeats the aligned points and varies the scale of the displaced points.

The first passes contain the same set of points. Both lists have 768 positions, 480 distinct points and exactly the same positions of equal keys. Every pair of coordinates has widths of 514 and 512 bits. Scaling both coordinates preserves the Euclidean division quotients. The aligned case needs only an exact division, while the displaced case typically needs many reductions. The same 288 saved calls can therefore be worth very different amounts of time.

## Clock conversion

`j-event-ms` converts event timestamps in nanoseconds to whole milliseconds. Each record is a fresh list of sequence number and timestamp. Only the timestamp determines the result. Every eight events contain one pair recorded on the same tick, giving 7,168 distinct timestamps across 8,192 events. Projection and dictionary work can cost more than the integer divisions they avoid.

## Check

From this folder run `python3 -B check.py` with Python 3.10 or later. It compares direct evaluation with first-occurrence dictionary reuse, checks fresh identities and unchanged inputs, independently verifies each answer and checks the matched recurrence patterns.
