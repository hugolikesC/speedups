# Daily campground staffing

A regional operator estimates how many staff blocks to assign to each
campground for a day. A frame is a list of independent requests in report
order. Duplicate requests keep their positions. All staffing rules here are
synthetic planning assumptions.

The low 32 bits of each request hold five counts. The first three bytes,
from least to most significant, give arriving parties, vacated pitches and
occupied pitches after turnover. The fourth byte holds open washhouses in
its low four bits and open campground loops in its high four bits. Generated
records are unsigned. The same low word can be read from a signed container.

## Daily work

| Duty | Person-minutes |
| --- | --- |
| Check-in | 5 per arrival and 10 per started batch of 12 packets |
| Turnover | 8 per vacated pitch and 6 per started cart load of 6 pitches |
| Patrol | 1 per occupied pitch and 8 per open loop |
| Washhouses | 4 per circuit and 12 per building on each circuit |

With H washhouses open, a crew makes one opening circuit and one more for
each started group of 16H occupied pitches. With none open, circuit work
is zero. The score sums all minutes. The second stage rounds the total up
to blocks of 210 available minutes. The estimate assumes staff can share
the duties and does not assign individuals to shifts.

For 12 arrivals, six departures, 32 occupied pitches, two washhouses and
three loops, the four duties take 70, 54, 56 and 56 minutes. The total of
236 needs two blocks. The 33rd occupied pitch adds a minute of patrol and
another 28-minute circuit, still within two blocks.

## Traffic

The ordinary report follows 144 campgrounds across five weeks. Each day
starts with the previous occupancy. Friday and Saturday fill more vacant
pitches and Sunday has higher turnover. Open facilities stay fixed at each
park while the daily counts change.

The adverse report has 32 batches of competing layouts for temporary event
campgrounds. Each proposal has fresh facility counts and busy arrival and
departure estimates. More combinations occur, and repeating an entire
request is uncommon.

## Reusing work inside a request

The specialist builds separate 256-entry tables for arrivals and departures.
It also builds 16 rows of 17 circuit costs. For occupancy n, use group
`g = ceil(n / 16)`. For any nonnegative integer q and positive H, the
condition `n <= 16 H q` is equivalent to `g <= H q`. Replacing n by 16g
therefore gives exactly the same number of circuits. A closed washhouse
system has zero cost in every group. Patrol still uses the original n.

The 256 layout codes each select a loop cost and one shared circuit row.
The specialist unpacks one frame at a time, adds the components and divides
once. The check-in table already includes the 209-minute rounding offset.
Rounding duties separately would overstate staffing.

A general runtime could tabulate pure subexpressions by the few input
fields they read. Coarser keys require an equivalence argument for that
particular calculation. This example has 272 circuit keys even though
there are over four billion possible full records. Table construction,
conversion and output assembly count on every call. Short jobs or much
larger field ranges may favour direct arithmetic or building entries only
on demand.

Run `python3 -B check.py` for independent arithmetic, full-frame comparisons,
the worked example, every occupancy and washhouse combination, signed
containers, reordered frames and retained replies.
