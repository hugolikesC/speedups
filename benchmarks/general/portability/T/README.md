# First unfilled rental demand

An event equipment rental company reviews the first day each depot had
to turn away demand for a class of equipment. The report points back to
the daily record so the planner can inspect available stock and requests.

## Data and answers

Each row contains seven integers in order.

| Field | Meaning |
|---|---|
| Day | Day of the reporting period, starting at 1 |
| Depot | Positive depot number |
| Item | Equipment class from 1 through 99 |
| Owned | Number of units in the local fleet |
| On hire | Units still out from the previous day |
| Workshop | Other units unavailable for service that day |
| Requested | New units requested that day |

All quantities are nonnegative. On hire and workshop stock are disjoint
and together cannot exceed owned stock. A shortage occurs when requests
exceed owned stock minus the two unavailable quantities. An exact fit
fills every request.

For a shortage, the key is 100 times the depot number plus the item
number. All fully served rows have key zero. For each requested key,
return the first matching **zero-based row index** in supplied order or
−1 if absent. For example, key 204 asks for the first shortage of class
4 at depot 2. The result preserves duplicate requests. Looking up a
record never allocates stock.

## Generated month

Both cases use the same seeded fleet and background demand for four
depots, 12 stocked classes and 28 days starting on Monday. Rows are
ordered by day, depot and class. Each fleet has 18 to 50 units. All
start on site. Up to two available units enter the workshop each day.
Rentals last two days including pickup day. The company fills as many
requests as possible, with no waitlist or interdepot transfers.

Each depot and class has a base daily demand of 12 to 30 percent of
stock. Daily variation adds 0 to 12 percentage points and weekends add
11 more. Event demand adds 85 to 150 percentage points. Totals round to
the nearest unit with halves rounded up.

* Ordinary traffic ends with a local event on days 26 through 28 for
  classes 1 through 6 at depots 1 and 2.
* The adverse scenario has a regional surge across every stocked class
  and depot for the last seven days.

Each depot asks about one priority class before the complete catalog
review. The catalog includes seasonal class 13, absent from the fleet.
Each case has 1,344 records and 56 lookups.

## Baseline and checks

The baseline builds a dictionary of the first shortage per key and
records the first fully served row separately. Each call includes this
scan and all lookups. Expected work is linear in rows plus requests,
with one index entry per distinct key. The report records neither the
amount of lost demand nor the first individual customer affected.

Run `python3 -B check.py` here on Python 3.10 or later. The checks compare
both cases at seeds 1 and 2 with a separate first-match search, validate
rental carryover and cover exact fits, zero availability, repeated
shortages, missing keys and empty inputs.
