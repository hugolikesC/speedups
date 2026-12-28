# Restoring ticket machine settings on a ring line

An onboard machine keeps the boarding stop, travel direction and active
ticket profile. To restore a fleet after an interruption, replay each
vehicle's events since its checkpoint and return one final state per
vehicle in input order. This synthetic model contains service settings only.
It does not calculate ticket prices or record passenger activity.

## State and events

The line has 24 stops numbered clockwise from 0. State
`(2 * profile + reverse) * 24 + stop` ranges from 0 to 143. The direction
flag is 0 clockwise and 1 counterclockwise. Profiles 0, 1 and 2 mean
standard, peak and promotional service.

| Byte | Effect |
|---|---|
| 0 | Advance one stop in the current direction, wrapping around the line. |
| 1 | Pass one stop and arrive two stops ahead. |
| 2 | Turn back at the current stop. |
| 3 | Start a new block of service at stop 0 clockwise. |
| 4 | Start at stop 0 counterclockwise. |
| 5, 6, 7 | Select standard, peak or promotional service respectively. |

Dispatch preserves the ticket profile. Profile selection preserves the
route. No individual event sends all initial states to one state.

For example, start at state 23 and process `0, 6, 1, 2, 0`. The vehicle
wraps to stop 0, selects peak service, reaches stop 2, turns back and
arrives at stop 1. Its final state is 73. An empty history keeps the
checkpoint unchanged.

## Synthetic logs

Each job includes 32 longer windows of 1,100 to 2,000 arrival reports
and 12 recent windows of 60 to 240 reports. Each service block has a
25% chance of running a limited-stop service. The probability of passing
one stop is 45% in those blocks and 4% otherwise.

Windows start partway through service. The first block has 1 to 320
arrivals remaining and later blocks have 160 to 400. Dispatch chooses
a direction at each new block. Between dispatches a turnback can occur
before an arrival with probability 1 in 400. The first profile interval
has 1 to 160 arrivals remaining and later intervals have 80 to 240.
From standard service the controller selects peak with probability 90%
or promotional with probability 10%. Either returns to standard at the
next change. These are synthetic assumptions.

## Handwritten method

Search backwards for the last dispatch and the last profile selection.
Apply each through the supplied table. They affect disjoint fields, so
their relative order cannot change the result. Starting just after the
dispatch, or at the checkpoint if absent, split travel at each turnback.
In each segment count one stop per local move and two per skip. Add or
subtract that distance according to direction and reduce modulo 24.

The method uses linear worst-case work and constant scratch space per
history. It can scan the same bytes several times. Frequent reversals
increase the number of segments. The shortcut needs this fixed ring and
independent settings. Intermediate ticket states or route-dependent
profile changes would require additional processing.

Run `python3 -B check.py` here with Python 3.10 or later. The reference
applies each table entry in chronological order. Checks cover both seeds,
every state with zero to two events, ordered replies and longer edge cases.
