# Service desk rotation at shift handoff

A service desk assigns new messages to eight seats and callbacks to five.
Each team works in round-robin order. Some cases need one seat from each
team. When a new shift starts, only that team's rotation returns to seat
zero. A log starts with the next seat for each team. The result gives the
next seats after the last event, ready for the next dispatch.

Seats are zero-based. The state is five times the message seat plus the
callback seat, giving 40 possible states.

| Event byte | Effect |
|---|---|
| 0 | Advance the message rotation by one |
| 1 | Advance the callback rotation by one |
| 2 | Advance both rotations by one |
| 3 | Start a message shift at seat zero |
| 4 | Start a callback shift at seat zero |

For example, state 17 means seats 3 and 2. Events 0 and 2 move them to
5 and 3. Event 3 changes them to 0 and 3. Events 1 and 0 leave seats 1
and 4, so the final state is 9. No single event resets the whole desk.

## Generated logs

Each seed generates 32 to 48 independent histories. Each contains 1,024
to 2,048 assignments plus handoffs. Each assignment has a 2 to 6 percent
chance of needing both teams and a 48 to 70 percent chance of needing only
the message team. The remaining cases are callbacks. Each log begins with
both shifts in progress. The generator models staggered staffing changes with
separate assignment budgets, counting paired cases toward both. These
budgets only generate events and are never needed to interpret a log.

## Specialist and limits

For each team, find its last shift change in the raw event bytes. Count
its individual and paired assignments after that change. Without a change,
count the whole log and add the initial seat. Taking the remainder by team
size gives the next seat because each qualifying assignment advances exactly
one place. Two reverse searches and four counts use constant extra space
per history and linear worst-case work. Empty histories keep their initial
state. The result tuple follows input order.

This implementation requires the stated transition table. It does not
track availability, seat-specific exceptions or individual assignments.
Those rules could make assignment order matter within a shift.

Run `python3 -B check.py` here with Python 3.10 or later to compare with
event-by-event replay on both seeds, all histories of up to three events
from every initial state, and additional ordering and length checks.
