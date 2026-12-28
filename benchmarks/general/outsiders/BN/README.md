# Selecting snapshots from simulation steps

This application uses the `dither` operation from trial BN to decide which
simulation states to save. The downstream writer consumes a byte mask in
step order. A value of 255 requests a snapshot and 0 skips it. Saving the
snapshots themselves is outside the calculation.

## Recording policy

A positive rate contributes that many units of credit. Reaching the quota
takes one snapshot and spends the quota. A disabled step clears all credit
and emits 0, so partial credit cannot cross a mesh rebuild. Ordinary block
boundaries preserve the credit. The same sequence of rates and starting
credit always selects the same steps.

For a quota of 10 and an incoming credit of 3, rates 4, 4, 4, 0, 6, 4
produce mask bytes 0, 255, 0, 0, 0, 255 and final credit 0. Every job
returns both the final credit and the complete mask.

## Workloads

Both streams use a quota of 100. Each contains eight runs with three
successive mesh configurations. Each configuration has an initial burst
of 15 to 40 steps at a high recording rate, then 68 to 116 steps with a
lower baseline. Rebuilds take 4 to 12 disabled steps. The writer receives
32-step blocks plus a possible short tail. Block boundaries are independent
of the recording schedule.

* The ordinary policy holds its rate constant during each phase.
* The adverse policy uses the same runs, initial credits and rebuilds. A
  bounded random walk adjusts the rate by up to eight percentage points
  from the phase baseline. Active rates stay between 1 and 100.

The print example in BN assembles strips from a library of tiles. Here the
writer partitions a continuous simulation trace. Repeated bytes arise from
the recording policy. The adaptive case can change the rate on every step
while retaining the same disabled intervals.

## Specialist and limits

`special` accepts valid dither payloads with any quota from 1 to 255.
It scans mixed blocks and blocks shorter than eight bytes directly.
A constant zero block clears the credit. A constant full-rate block
emits all 255s and leaves the credit unchanged.

For another constant rate r and quota q, let g be their greatest common
divisor. The remainder of incoming credit modulo g stays fixed. Dividing
the credit by g and rounding down therefore preserves each decision when
both r and q are divided by g. The reduced step visits all q/g states in
one cycle. The specialist builds its mask and a starting offset for each
state, then copies the required interval of the repeated mask. It computes
the final credit by reducing the incoming credit plus the total contribution
modulo q.

Cycle tables are local to one call and cost O(q/g) entries per eligible
rate. Detecting constant blocks, copying repeated patterns and materializing
the returned masks all count as work. Frequent rate changes can leave
little opportunity for reuse. Even a single constant block may pay for a
long cycle it uses only partly.

Run `python3 -B check.py PATH_TO_TRIAL_PY` with Python 3.10 or later.
The check compares all four methods against a separate cumulative quota
calculation, including empty input, phase offsets, resets and split blocks.
