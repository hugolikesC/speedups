# A single changing fee defeats uniform-shift lookup

The direct and improved evaluators matched independent answers across 49 jobs totaling 2,172 rows. All 98 returned streams still matched after subsequent calls. The clearest limit appeared when a route planner varied a single toll. The memoizer solved 256 grids. Two evaluations at the limits of the fee range reproduced every answer, even as the optimal route changed.

## Why two evaluations suffice

On a right/down path a given cell is visited either once or never. With only its fee v varying, split the paths into two families. Let A be the cheapest path avoiding the cell and B the cheapest path using it with its fee removed. An empty family has infinite cost. The optimum is

```text
F(v) = min(A, B + v)
     = min(F(high), F(low) + v - low)    for low ≤ v ≤ high
```

Expanding the second minimum introduces two extra terms. A plus the nonnegative fee increase cannot beat A, and B plus the high fee cannot beat B plus the current fee. This also covers mandatory endpoints. It requires fixed feasibility, a cost-only answer and at most one visit per path.

The audit identifies the single varying column of the byte rows and sends just the lowest and highest fee grids to the direct solver. In the full sweep the cell at zero-based row 2, column 0 went from 0 to 255. The two costs were 273 and 310. The answer grows until fee 37 and then stays at 310. The same rule passed six out-of-order queries with a repeat at each of the 36 positions, including both mandatory endpoints.

Detecting the varying position takes a scan of the batch. For R grids of L cells that costs O(RL) work before two solves and R reconstructions. A short batch may offer little benefit. If a second fee changes independently the two evaluations no longer justify interpolation. The same reasoning applies to choosing the cheapest manufacturing plan when one optional component can be bought at most once per plan.

## Where work is lost

After removing the endpoints, the one-fee sweep fixes the first remaining byte at 246 and another at 8. Their difference of −238 forces the long encoding. Only the varying slot can reach either 0 or 255, so the full-range shortcut never applies. All 256 exact rows and all 256 projected keys are distinct. The memoizer forms 17,408 bytes of shape keys and takes 512 translation slices of 256 bytes each, in addition to all 256 solves. These counts exclude dictionary storage, intermediate objects, hashing and cleanup.

A separate diagnostic checked three ways to group more inputs by the decisions they preserve. The table gives solver calls recorded by passing a counted direct callback to the submitted memoizer. The audit groups inputs by each proposed key and verifies that the reference answers agree within a group after removing any known additive cost. The class counts describe reuse opportunities without measuring the cost of exploiting them.

| Generated family | Rows | Memoizer calls | Proposed classes | Distinct answers |
| --- | ---: | ---: | ---: | ---: |
| Respaced booking ticks | 256 | 256 | 1 | 1 |
| Independent route layer fees | 256 | 256 | 1 | 206 |
| One changing route fee | 256 | 256 | 256 | 38 |
| Planar lighting gradients | 98 | 98 | 2 | 2 |

* **Bookings.** All 45 intervals over ten ticks are present. Respacing eight interior ticks independently keeps 0 and 255 fixed, so the full-range shortcut bypasses reuse. Replacing each tick by its rank among distinct endpoints preserves every ordering and equality, including availability at an exact finish and stable start ties.
* **Route layers.** Every path visits one cell on each of the eleven diagonals of constant row plus column. Subtract each diagonal's minimum and restore their sum. This handles independent layer fees. It captures every additive grid change that moves all path costs equally. Comparing right-then-down with down-then-right around any unit square forces equal changes at its two intermediate cells. These adjacent pairs connect each diagonal. Changing just one fee within a nonsingleton diagonal defeats even this stronger key.
* **Lighting.** An affine brightness plane cancels in four times the centre minus its four neighbours. The diagnostic subtracts the plane through three adjacent noncollinear interior samples and ignores the corners. Signed residuals avoid wraparound. Forming 60 residuals in Python could cost more than the packed pixel solver.

## Reproduction and scope

Run `python3 -B audit.py trial.py improved.py` with the reviewed modules. The public functions run separately from the counting diagnostic. The reference scans room availability by ID, enumerates all 252 monotone routes and computes individual pixel differences. Checks include empty and singleton jobs, 260 simultaneous bookings, interleaved booking widths, signed differences congruent modulo 256, ignored corners and exact contrast thresholds. The comparisons require complete values, order and exact nested types. These synthetic families do not establish runtime performance or universal correctness.
