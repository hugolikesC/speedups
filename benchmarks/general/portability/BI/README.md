# Dispatch alerts for finishing orders

A supervisor reviews a stream of order snapshots. Each snapshot stands
alone, so a changed priority or a new machine assignment takes effect
immediately. The output preserves input order, including repeated tickets.

## Input

`cases(seed)` returns `ordinary` and `adverse`, each a pair of a tuple of
rows and an empty request tuple. A row contains twelve signed 31-bit
integers. Times in minutes share a common origin, the start of the shift.

| Position | Meaning |
|---|---|
| 0 | Ticket number for matching the reply to an order |
| 1 | Priority, 0 standard, 1 rush, 2 critical |
| 2 | Mode, 0 bench, 1 rack, 2 conveyor |
| 3–5 | Observation minute, material availability minute, due minute |
| 6–7 | Positive lot size and completed units from zero through lot size |
| 8 | Nonnegative setup seconds still needed |
| 9 | Positive seconds per unit, per rack or for conveyor transit |
| 10 | Positive rack capacity in units for rack mode, zero otherwise |
| 11 | Positive spacing in seconds between conveyor departures, zero otherwise |

## Decision

Bench work takes one cycle per unfinished unit. A rack takes one cycle
even when partly full. On a conveyor the first unit needs the full
transit time and each additional unit adds one spacing interval. Add
setup once and round the total up to whole minutes.

`compute(row)` returns four integers in order. They are the alert band,
work minutes, latest start minute and slack in minutes. The latest start
is the due minute less the work estimate. Subtract the later of observation
and material availability from that start to get slack.

- Band 0 calls for immediate review if the order is critical or slack is zero or negative.
- Band 1 covers remaining rush orders and any other order with less than 30 minutes of slack.
- Band 2 covers the remaining open orders.
- A completed order returns `(3, 0, 0, 0)` regardless of priority.

For example, nine units left at four per rack need three cycles. With
three minutes per cycle and one minute of setup, the work takes ten
minutes. If due at minute 90 and material is first available at minute
60, a standard order observed at minute 10 returns `(1, 10, 80, 20)`.

## Streams and checks

The ordinary stream refreshes 24–31 tickets ten times, five minutes
apart. Production starts after a simulated queue delay. Accepted counts
and setup time reflect progress, and some open orders change priority.
The adverse stream represents a capacity disruption. It lists 92–132
queued lots, then reassigns each to a different mode and priority
15 minutes later, before materials arrive.

`special(rows, requests)` unpacks snapshots in one pass and builds the
complete reply tuple. It uses constant working space beyond the output.
The estimates give no partial credit for units still in process. They
ignore competition for machines, interruptions and downstream work.

Run `python3 -B check.py` here with Python 3.10 or newer. The checks
compare both implementations with a unit-by-unit simulation on seeds
1 and 2 and test rounding, priority changes, complete and partial racks,
negative slack and completed orders.
