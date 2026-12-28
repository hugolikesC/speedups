# Look up the latest warehouse transfer revision

A dispatcher scans a transfer ticket to see its current priority and shipping
mode. The journal holds a single shift of full records, newest first. A
priority change or rerouting appends a revision to the history. Earlier
versions stay available for audit. The query returns the first matching row
index in the supplied order, or −1 if the ticket is absent. It never sorts
by priority.

Each row contains the event number, issuing warehouse, local serial,
receiving warehouse, carton count, priority and shipping mode. Warehouse
codes range from 1 to 99, the endpoints differ and the carton count is
positive. A ticket prints the two-digit issuing code followed by the
five-digit serial, which ranges from 00000 to 99999. The integer ticket
number drops any leading zero. For example, warehouse 07 and serial 00042
give 700042. Serials may coincide across warehouses. A warehouse never
reassigns a serial within the retained journal.

Priorities 0, 1 and 2 mean routine, expedited and urgent. Modes 0, 1 and 2
mean consolidated load, direct truck and outside carrier. These fields can
change independently. All revisions keep the same source, serial,
destination and carton count.

## Inputs

`cases(seed)` produces two immutable pairs of rows and ticket requests
for twelve sites. Both include repeated ticket numbers in the journal
and requests from before the retained shift.

* Ordinary dispatch creates 600 to 700 transfers. The first receives a
  revision and each subsequent booking has a one-in-three chance of
  triggering a revision to an existing transfer. The 48 to 64 scans
  sample the shift and some older tickets.
* An end-of-shift audit creates 800 to 900 transfers. Later dispatch
  changes add 350 to 500 revisions among the second half of bookings.
  The 72 to 84 scans concern first-wave tickets from the earliest quarter
  and older tickets. A scan from the front must pass the newer revisions.

## Lookup and replay

`project(row)` combines the source and serial. `special(rows, requests)`
builds a fresh dictionary per site, retaining the first index for each
serial. It splits each requested number into site and serial and returns
the indices as a tuple, preserving repeated requests. For N records and
Q requests, expected work is O(N + Q) with ordinary dictionary costs.
Storage is proportional to distinct tickets plus the output and fixed
site tables. Building the index visits every record even if every scan
would match near the front. The snapshot must already be newest first
for the returned record to represent current dispatch instructions.

Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The check independently assembles decimal tickets and scans in order.
