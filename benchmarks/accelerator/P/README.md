# Standby wait forecasts for park attractions

A resort board lists the estimated wait for a guest joining each line now.
Each refresh carries a complete ordered list of the latest reports. A report
is self-contained, so there are no shared fields. Reordering the board,
adding a line or showing a report twice must preserve the requested order
and multiplicity.

The ordinary stream refreshes a few line counts at a time. The adverse
stream refreshes every line and revises expected throughput at each step.
Both include temporary stops, planned service changes, additions, removals
and changes of display order. The data are synthetic.

## One report

The low 32 bits of a nonnegative integer hold the following fields. Higher
bits are zero.

| Bits | Meaning |
| --- | --- |
| 0–11 | Guests already ahead, from 0 to 4,095 |
| 12–19 | Initial standby seats per five minutes |
| 20–23 | Number of five-minute blocks at the initial rate |
| 24–31 | Standby seats per five minutes after the change |

The model releases seats uniformly. At rate `c`, the count released after
`t` seconds is `floor(t * c / 300)`. The rate changes once at a block
boundary. A zero rate offers no seats. The score is the first whole second
with enough seats to include the new guest, or `-1` if that never happens.
The board rounds the wait up to five minutes, caps it at 120 minutes and
preserves `-1` for unavailable service.

For example, a line offers 20 seats per block for two blocks, then 10.
With 39 people ahead, the new guest takes seat 40 at 600 seconds and sees
10 minutes. With 40 ahead, seat 41 arrives at 630 seconds and the board
shows 15 minutes.

## Computing the displayed value directly

For rank `r` starting at one and positive rate `c`, the wait in seconds
is `ceil(300 * r / c)`. For any integer block count `m`, this wait is
at most `300 * m` exactly when `r <= c * m`. The displayed block number
is therefore `1 + (r - 1) // c`. If the first phase lacks enough seats,
subtract its capacity, apply the same rule to the remaining line and add
the completed blocks. Unavailability is checked before capping. A guest
served in the first phase waits at most 15 blocks.

The specialist caches the final display value by the complete record for
one job. A consecutive identical board can reuse the previous immutable
tuple. After the first frame, if at least three quarters of the entries on
a cached pass were misses, the next three changed boards use direct
calculation before trying the cache again. This choice affects cost only.
The cache can retain one entry per distinct record visited on cached passes.

A general runtime can cache the composition of pure stages at the boundary
where results are observed. It can also use batch miss counts to decide
when to bypass that cache. Removing the intermediate rounding requires the
extra proof above. Short streams can spend more on setup than they save.
A burst of new records can also postpone useful caching for three frames.

## Verification

Run `python3 -B check.py`. The checks cover two seeds, both streams, a
hand-computed example, and boundary cases around service changes and the
display cap. They compare every answer with direct evaluation and check the
raw seconds independently by binary search on cumulative seat counts.

Each generated stream has 36 frames and 4,748 reports. For seeds 1 and 2
respectively, the ordinary streams contain 429 and 441 distinct reports.
The adverse streams contain 4,714 and 4,703. These counts describe the
inputs only.
