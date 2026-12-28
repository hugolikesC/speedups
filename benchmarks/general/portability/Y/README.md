# Direct transit fare quotes

A ticket kiosk compares lines that serve both selected stops. A stop can
belong to several overlapping service groups. The model assumes all lines
are bidirectional and running. It ignores transfers between lines, timetables,
seat availability and travel time. All prices and stops are synthetic.

## Records and answers

Each record contains nine integers in this order.

| Fields | Meaning |
|---|---|
| 0, 1, 2 | Origin stop number, line mask and fare zone |
| 3, 4, 5 | Destination stop number, line mask and fare zone |
| 6 | Local weekday minute from 0 through 1439 |
| 7 | Valid transfer credit from 0 through 225 cents |
| 8 | Prior spending counted toward the daily cap from 0 through 1200 cents |

Stop numbers identify distinct endpoints. Bit i in a mask means line i
serves that stop. Zones run from 0 through 7 along a corridor. Peak periods
cover minutes 420 through 539 and 960 through 1079 inclusive.

| Line numbers | Service | Posted fare in cents |
|---|---|---|
| 0–7 | District loop | Free |
| 8–15 | Local bus | 225 |
| 16–19 | Metro | 150 plus 50 per zone difference and 25 at peak |
| 20–23 | Express | 325 off peak or 375 at peak |
| 24–25 | Premium coach | 900, outside both discounts |

For regular services subtract the transfer credit down to zero, then limit
the charge to the unused part of the 1200-cent daily cap. Choose the lowest
charge, breaking ties by lower posted fare and then lower line number.
Each row yields `(line, posted_cents, due_cents)`. No shared line yields
`(-1, 0, 0)`. The row carries the current credit and spending totals.
These are independent quotes and do not change a passenger balance.

For example, suppose lines 8 and 16 connect adjacent zones. Off peak the
metro costs 200 and wins. With 75 credit and 1100 spent, the result is
`(16, 200, 100)`. At peak the fares tie at 225 and line 8 wins.

## Inputs and baseline

`cases(seed)` produces two streams of 384 records with empty request tuples.
The network has ten stops per district across eight districts. Ordinary
traffic samples a boarding stop and line, usually choosing another stop on
that line. One draw in eight searches the entire network instead. The
adverse fare audit samples pairs of interchange hubs within 15 minutes of
each peak boundary, with varying transfer credit and spending in five-cent
increments. Overlapping service, zone distance and account balances can
all affect the quote.

`compute(row)` intersects the line masks and prices the available tiers.
The batch baseline `special(rows, requests)` starts at the lowest numbered
shared line. A free loop wins immediately. Otherwise, if the first line
is a bus, only a metro can beat it. If the first line is a metro, only
an express can beat it. Every regular fare is below 900.
The shared discount formula preserves posted fare order, so it can be
applied once to the winner. Both paths use constant working storage per
quote. The batch result retains one answer per row.

Run `python3 -B check.py` with Python 3.10 or later. A separate reference
prices every shared line individually and compares full ordered answers
and types on both seeds, overlapping masks, boundary minutes and ties.
