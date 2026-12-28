# Dispatching returned rental chairs

An event rental depot reconciles each cart of folding chairs with its next
outbound allocation. Reservations are already assigned to carts. A surplus
on one cart cannot fill another cart's shortage in this report.

## Record and result

Each row has eight integer fields in the following order.

| Index | Meaning |
|---|---|
| 0 | Cart reference for matching the report back to the manifest |
| 1 | Listed chair count |
| 2 | Signed count correction from the return inspection |
| 3 | Chairs set aside for repair |
| 4 | Chairs sent for washing |
| 5 | Expected wash completion in minutes from shift start, or −1 if unknown |
| 6 | Loading cutoff in minutes from the same shift start |
| 7 | Chairs required for the next dispatch |

Counts and cutoff are nonnegative. The corrected count is the listed count
plus the correction. Repair and wash groups are disjoint and together cannot
exceed that count. Repairs always miss this dispatch. Washed chairs qualify
if completion is known and at or before the cutoff. The completion field
has no effect when no chairs need washing.

The result is an ordered tuple of four integers giving the load, shortage,
unallocated ready chairs and chairs on hold. For example, row
`(19, 24, -1, 2, 5, 120, 120, 20)` yields `(20, 0, 1, 2)`. Changing the
completion minute to 121 gives `(16, 4, 0, 7)`.

## Workloads and replay

`cases(seed)` returns two pairs of rows and empty requests. Each stream
contains ten loads of 24 to 40 carts. Ordinary loads group uniform carts
under one cutoff and allocation. A cart has a one-in-twenty chance each
of a count correction, a repair exception or washing, mutually exclusive.
The adverse stream consolidates partial returns from multiple events.
Counts, condition groups, deadlines and allocations vary by cart.

`compute(row)` evaluates one cart by index. The direct baseline
`special(rows, requests)` unpacks each record in a single pass and uses
the sign of the available balance to split shortage from surplus.
It takes linear work and constant auxiliary space apart from assembling
the ordered result. It models neither shared washing capacity nor later
reallocation. Repeated references still produce separate answers.

Run `python3 -B check.py` here with Python 3.10 or newer. The checks use
a per-chair reference on seeds 1 and 2, reversed manifests, small exhaustive
count combinations and cutoff boundaries.
