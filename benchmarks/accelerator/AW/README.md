# Average pace on checkpoint sheets

A running event rehearses its timing display with synthetic pacing
groups. Each sheet shows the average pace from the start to each
checkpoint in whole seconds per kilometre. The desk can arrange the
same crossings by timing mat or by group. Repeated readings occupy
separate positions and the answer follows the current sheet order.

Each integer is a timing record. The low 16 bits give distance in metres
and the next 32 bits give elapsed milliseconds since the group started.
A zero distance denotes the start mat and displays zero. No other state
is needed. The first calculation returns completed milliseconds per
kilometre. The display rounds this value to the nearest second with
half seconds rounded up.

## Changing sheets

The ordinary stream follows a review of one 10 km rehearsal with 16
groups. Most changes correct one crossing. A revised start offset affects
a group, a survey correction moves a mat and late reports insert
intermediate checkpoints. Switching the sheet order changes positions
without changing readings.

The adverse stream advances through separate simulated heats on the
same course. Group sizes and crossing times change. Even if two displayed
paces agree, their underlying readings may be different.

## Exact shortcut

Write elapsed milliseconds as t = qd + r, where d is a positive
distance in metres and 0 ≤ r < d. The first stage gives
1000q + floor(1000r / d). The displayed result is q + 1 exactly when
2r ≥ d and q otherwise. One integer division therefore suffices after
adding floor(d / 2) to t. For example, at 1,001 metres the readings
300,800 and 300,801 milliseconds display 300 and 301 seconds per
kilometre respectively.

The specialist memoizes this combined calculation by raw reading within
one job. Every position still maps to its own answer. After the first
sheet, if fewer than half the lookups on a cached sheet hit, the solver
processes the next sheet directly. Repeated misses double the number
of direct sheets between probes up to eight. A successful probe resets
that interval. Both paths implement the same formula, so this decision
can affect work only.

Each ordinary check used 335 distinct readings across 5,376 positions.
In the two heat streams all 4,720 and 4,870 readings respectively were
distinct. The cache can cost space proportional to the number of distinct
admitted readings and may miss the beginning of a new period of reuse.
Output assembly still visits every position.

A general runtime can cache a pure chain's final result by the inputs
that determine it, independently of display position. It needs to account
for any other dependencies before reuse. It can also vary cache admission
based on observed hits. Combining rounding steps requires a separate
proof of the exact arithmetic and tie rule.

Run `python3 -B check.py` for fresh two-stage evaluation, an independent
remainder check, hand-worked rounding boundaries and a change from new
records to reordered repeats.
