# Rebuilding a transit ticket board

A station ticket machine recovers a saved board and the subsequent
availability reports for eight routes. Each route has its own feed for
the next ticketed departure. The machine needs the final set of routes
open for sale. A silent feed leaves the saved setting in effect.

## Inputs and result

Bit r of the initial integer represents route r, numbered 0 through 7.
A set bit means tickets are available. Event 2r closes sales on that
route and event 2r + 1 opens them. Each report changes at most one bit.
The table contains sixteen rows of 256 successor states. Every row has
128 distinct outputs.

For example, state 12 starts with routes 2 and 3 open. Reports 1, 6, 0
and 3 open route 0, close route 3, close route 0 and open route 1.
The answer is 6, representing routes 1 and 2. Each history has its own
starting board. Answers follow input order.

## Traffic

Each seed generates sixteen independent synthetic station histories.
Each spans 12 through 16 complete service days plus a partial day.
A service day has 72 quarter hours. Feeds report every 15 to 120 minutes
with individual offsets. Each feed has a simulated availability probability
of 65 to 95 percent, reduced by 30 percentage points during two commuter
peaks. A report can repeat the previous status. At some stations route 7
stays under local control and sends no reports during the interval.

## Manual implementation

For up to sixteen events, replay the table directly. For longer histories,
find the last open report for each route using a backward byte search.
A close after that report wins. If there was no open report, search the
entire history for a close. Apply the selected event through the supplied
table and leave the bit alone if neither event occurred.

Reports for different routes affect disjoint bits, so these final writes
can be applied in route order. The initial board is irrelevant exactly
when every route has reported. No single event resets the board.

There are at most sixteen byte searches and eight table lookups on the
long path. A missing event can force a search of the entire history.
The method uses constant scratch space per history and builds no index.
Its assumptions exclude relative changes, cross-route rules and requests
for intermediate boards.

Run `python3 -B check.py` with Python 3.10 or later to compare with
chronological replay on both seeds, every single transition, empty and
long histories, and repeated and reordered batches.
