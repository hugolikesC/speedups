# A single footprint can fill the projection cache

The revised search returned the expected ordered tuples in all 365 checked jobs, covering 72,026 answers. The main limit was storage during floor placement. Even one footprint can keep a quadratic number of bits live in the number of board cells. The footprint need never repeat.

## What the checks cover

Run `audit.py` with the original module path followed by the revised module path. It compares both implementations to independent references and checks the types of the tuple and every integer. It checks the saved replies again after processing all later jobs.

* The log reference splits patterns into literal fragments separated by one-byte wildcards. The tests exhaust texts and patterns through length four over three bytes, including zero and the wildcard byte. Longer jobs place first hits on both sides of band boundaries, share overlap between short and long queries, and vary the available starts around the direct-search cutoff.
* The catalog reference keeps the strictest minimum for each field and intersects sets of qualifying row numbers. A small exhaustive grid covers ties, missing rows, zero thresholds and repeated fields. Reversing and duplicating constraints must preserve the selected row. Other cases place the first qualifying row immediately around probe and band boundaries.
* The floor reference counts forbidden origins using blocked cells. The checks enumerate all two-by-three boards and normalized nonempty subsets of their cells, then transpose both board and footprints. Further cases include separated coordinate minima, very large offsets, vertical overlap across bands and rows wider than the nominal bit budget.

## Why a band can still retain many large integers

Take a square board of side `w` with only the top left cell blocked. Use one solid square footprint of side `m < w`. There are `(w - m + 1)**2` possible origins. Only the top left origin fails. The placement one column to its right survives every test, so early intersection failure cannot save work.

In the following cases the first band reads the whole board. The bottom right cell is free. The horizontal projection for displacement `x` therefore has bit length `w*w - x` after clipping. Shifting it by `y` rows leaves `w*w - x - w*y` bits. Every offset has a different length. The aligned projection dictionary retains them all until the band ends, although every point occurs only once. The sum of these lengths is

```
m*m * (2*w*w - (m-1)*(w+1)) / 2
```

| Board side | Footprint side | Valid origins | Retained aligned bits | Obstacle and offset pairs |
| --- | --- | --- | --- | --- |
| 33 | 32 | 3 | 575,488 | 1,024 |
| 64 | 32 | 1,088 | 3,162,624 | 1,024 |
| 65 | 64 | 3 | 8,790,016 | 4,096 |

The counts are derived from the checked shapes and code. They exclude dictionary storage, integer headers and temporary values. The 65-row board exceeds the nominal budget. Its 64 owned rows and 63 rows of requested overlap still include the entire board after clipping.

For power-of-two `m` at least 64 and `w = m + 1`, the first band always spans the board. The formula grows as the fourth power of the side length. At side 257 with a 256-cell-wide footprint this implies over 259 MiB of logical aligned bits for four candidate origins. This larger case is an extrapolation and was never allocated by the audit.

## A bounded alternative for sparse obstacles

The floor reference implements a different strategy. A blocked cell at `b` conflicts with an offset `d` only at origin `b - d`. Keep these differences inside the legal rectangle and deduplicate them. Every failed placement has such a witness, and every retained difference proves a collision. Subtracting the set size from the number of possible origins is exact.

Scan the board once. With B blockers, P offsets and T possible origins the extra work per footprint is at most B times P pair checks, with at most the smaller of T and B times P distinct forbidden origins. When T is tiny, checking those few origins directly also avoids the projection cache. For a dense board of obstacles, enumerating differences can be expensive. Keep the bitmap path for that case, with a joint storage cap on horizontal and aligned projections and priority for offsets used by several shapes.

The same choice arises when placing component pin patterns on a panel with sparse defects. It depends on obstacle density, the number of valid starting positions before obstacle tests, and reuse between shapes. These counts give no runtime comparison.
