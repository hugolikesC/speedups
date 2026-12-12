# Geometry batches

`cases(seed)` takes an integer and yields three tuples of the form `(name, fn, make_items, key)`. Each factory starts a local integer generator and rebuilds its list by value. The reference answer is `[fn(x) for x in make_items()]`. If a key function is present, equal projected keys permit reuse. Otherwise the item itself is the key.

## Three different costs

* **o-stock** asks how much rectangular sheet material encloses a set of points in millimetres, allowing rotation. The 96 orders use eight part designs. Each order has its own tuple of 18 coordinate pairs. The answer gives the area in square millimetres as the numerator and denominator of a reduced fraction. Repeated geometric work can dominate hashing.
* **o-shore** measures 2,048 binary survey tiles from four sectors. Each record contains a tile number and 32 bytes encoding a 16 by 16 mask, with the low bit at the left of each little-endian row. Only the mask matters. Uniform water, solid land and straight banks recur among irregular shorelines. Empty tiles return `None`, which is a valid cached result.
* **o-boxes** computes pixel areas of 4,096 detection boxes on an 8,192 by 8,192 image. Each mutable list holds the left, top, exclusive right and exclusive bottom bounds. The key is the full tuple of bounds. Coordinates rarely repeat, even when areas coincide. Constructing and storing keys can cost more than the two subtractions and multiplication.

## Exact geometry

For the stock calculation a smallest enclosing rectangle has a side parallel to a convex hull edge. Otherwise each side touches a single hull vertex, which stays the supporting vertex for small rotations in either direction. The two rotated spans of one dimension have the form `w cos(t) ± c sin(t)`. Their product is less than `w²`. This holds for both dimensions, so one of those rotations would reduce the area. Testing hull edges therefore suffices. Integer projections and cross multiplication avoid rounding.

For land tiles, count occupied pixel centres, horizontal and vertical neighbour pairs, and solid 2 by 2 squares as V, E and F. The answer gives land area V, perimeter `4V − 2E` and Euler characteristic `V − E + F`. The tile exterior is water. Land uses four neighbours and water uses eight, so diagonally touching land pixels remain separate. A row boundary must never connect the last pixel to the first pixel of the next row.

## Check locally

Run with Python 3.10 or later. An optional integer argument selects another seed.

```sh
python3 -B check.py
```

The check compares direct and dictionary execution, checks fresh input objects and unchanged values, and verifies answers independently using all point-pair orientations, padded flood fills and half-open range lengths. The data are synthetic. The balance between computation and reuse depends on the inputs.
