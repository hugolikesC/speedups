# Rental car turnaround slots

A rental desk previews the first bookable quarter-hour after each vehicle
returns. Each frame lists the current reservations in display order.
Positions are independent estimates. They do not allocate charging bays
or reserve pickup slots. The model uses synthetic service times.

## Work orders

Each item is `256 * minute + order`. The signed minute is relative to the
start of the schedule. The low byte describes one work order. Conditions
can change on the next preview by replacing the item. There are no shared
settings outside the item.

| Bits | Meaning |
| --- | --- |
| 0–1 | Cleaning grade, from 0 through 3 |
| 2 | Large vehicle when set |
| 3 | Electric vehicle when set |
| 4–6 | Gauge in eighths, capped at 7 |
| 7 | Powered service bay available when set |

Intake takes 6 minutes for a standard car and 9 for a large vehicle.
Cleaning takes 0, 10, 22 or 50 minutes by grade for standard cars and
0, 14, 32 or 65 for large vehicles.

* Fuel vehicles below level 7 need a pump visit after cleaning. Allow
  5 minutes plus 1 minute per missing eighth, or 2 per eighth for a
  large vehicle.
* Electric vehicles below level 6 need 4 minutes plus 7 per missing
  eighth, or 9 per eighth for a large vehicle. In a powered bay the
  charge and cleaning begin together after intake. Otherwise charging
  starts after cleaning and a 14-minute transfer.
* At or above the relevant target, only intake and cleaning apply.

The score is the ready minute. The second stage rounds up to a slot
index, with slot 0 starting at minute 0. A standard electric car arriving
at minute 600 with grade 2 cleaning and level 4 needs 22 minutes of
cleaning and 18 of charging. A powered bay gives minute 628 and slot 42.
Off site, the same car reaches minute 660 and slot 44.

## Reuse across different return times

The ordinary board starts with quarter-hour reservations. Staff change
estimated returns, cleaning grades, gauge readings, bay assignments and
vehicle choices. Reservations also enter and leave the list. The adverse
stream loads a different branch-day manifest per frame with minute-level
arrival estimates. On seed 1 those manifests contained 5,703 distinct
items but only 191 distinct work orders. On seed 2 the counts were 5,676
and 192.

The specialist builds 256 offsets once per call. For order `p` with
duration `d`, store `256 * (d + 14)`. Adding this offset to the original
item gives `256 * (minute + d + 14) + p`. Floor division by `256 * 15`
now yields the slot directly. The residual `p` lies between 0 and 255.
Even when the whole-minute remainder is 14, the scaled remainder is at
most 3,839. It cannot carry into the next slot. This also holds for
negative minutes under Python floor division.

A runtime could identify a pure branch calculation whose only input is
a small masked field, build a table over that field, then combine an
additive result with the final rounding step. This requires a bounded
field and exact arithmetic. Waiting times that depend on arrival time
or earlier bookings would break the duration table. Building every
entry can cost more work than direct evaluation on a small request.

Run `python3 -B check.py` to compare all frames with fresh scoring and a
separate schedule calculation. The checks include every work order at
all minute remainders, signed limits, repeated items and retained replies.
