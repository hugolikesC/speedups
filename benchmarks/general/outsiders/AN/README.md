# Staging load for two queues

This application uses the `toll` operation from trial AN. One station
scans a tote from the front of either of two lanes at each step. Each
lane starts with five totes. All scans take the same time. We want the
least cumulative number of items waiting in the staging area, sampled
at the start and after each of ten scans. Other items waiting for a
different station contribute to the reported load.

After taking i totes from the first lane and j from the second, the
load is the number of items left in both lanes plus the outside load
at step i + j. This gives a 6 by 6 grid of byte costs stored in row
order. Advancing down or right consumes one tote in FIFO order. Every
allowed interleaving visits eleven states, including both corners.
Each input grid produces one integer minimum, in input order.

## Traffic

* Ordinary traffic has seven replenishment runs, each with twelve store
  orders for a standard pair of kits. One order in five on average is
  subject to a possible reduction in one tote.
* Adverse traffic uses 84 individually packed orders. Both lanes are
  drawn afresh for every order, so there may be little repeated work.

Totes contain 1 to 16 items each. Each order has 1 to 36 outside items
and may receive up to 12 more for a few scans. The largest possible
load is 208. An outside delivery changes all states at a given step
together. This differs from a single fee applied to every grid cell.
The payload contains only the complete load grids.

## Specialist

Every interleaving visits one cell on each antidiagonal. If two grids
differ by a constant on each antidiagonal, every schedule's total changes
by the same sum of eleven constants. Subtracting the cost of a fixed
schedule that empties the second lane first cancels that sum. The
specialist caches this difference between the optimum and the fixed
schedule's total.

Adjacent differences determine an antidiagonal up to a constant. To
compute all 25 differences, the specialist widens each byte to a
16-bit field. Cells at (i, j) and (i + 1, j - 1) are five fields apart.
Adding 256 to each minuend before subtracting the shifted fields keeps
each result between 1 and 511, preventing borrowing across fields.
The mask retains those nine bits only for i below five and j above zero.
Equal keys therefore imply the required relation even on arbitrary
6 by 6 byte grids.

On a miss, six running column costs give the minimum by dynamic
programming. On a hit, the specialist still packs the grid and sums
the fixed schedule. Setup and cache storage are local to one call.
With these fixed dimensions, expected work is linear in the number
of grids and cache space is linear in the number of distinct keys.
Unrelated orders pay the full discovery cost with little reuse.
Optional waits or variable paths that skip steps would invalidate
the cancellation argument.

Run `python3 -B check.py PATH_TO_TRIAL_PY` from this directory with
Python 3.10 or later. The check enumerates all 252 possible schedules
for each grid and compares complete ordered answers.
