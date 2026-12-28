# Rolling credits for a shared render farm

A project earns two worker credits every 15 minutes. Each worker used in
that interval costs one credit. The service settles the **net** change
once per interval. Up to 48 unused credits carry forward. Consumption
beyond the available balance is billed separately and creates no debt.
There is no scheduled reset.

Each event byte is the number of workers used, from zero through eight.
Zero therefore earns two credits. The state is the integer balance from
0 through 48. The table adds two, subtracts the event value and clips the
result to that range. Return the final balances in project order. An
empty history keeps its initial balance.

For example, a project starts with three credits, runs seven workers for
one interval, idles for the next, then runs one worker. The balances are
zero, two and three. Clipping only at the end would give one.

## Workload

Each seed produces 32 independent project histories covering at least
14 days and less than 28 days each. Each project has an initial balance
and a maximum idle gap of 4 to 28 intervals. Each job follows a gap
drawn uniformly from zero to that maximum. Jobs use one to eight workers for
one to twelve intervals. The reporting cutoff can interrupt a job or
a gap. Usage records already reflect scheduling decisions. The report
does not allocate workers or compute invoices.

## Manual implementation

The event codes give the debit directly. The specialist reads the grant
and capacity from the supplied table and scans each history backward.
It tracks the sum of the changes seen so far and the smallest and largest
such sums, including zero.

Before the answer becomes independent of the starting balance, the
processed suffix adds its sum and clips between the largest sum and
capacity plus the smallest sum. Prepending an interval adds its change
to the sum. The possible entering balances range from zero to capacity,
so the new sum can raise the lower limit and capacity plus that sum can
lower the upper limit. If either reaches or crosses the opposite limit,
every earlier balance gives that opposite limit. For example, eight
intervals at eight workers exhaust even a full balance. Two subsequent
idle intervals then leave four credits.

The scan uses constant working space per project. It may read every
event, as when usage always equals the grant. The shortcut depends on
additive changes with fixed limits, independent accounts and a request
for final balances only. It does not apply to arbitrary transition tables.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use
forward table replay for both seeds, every initial balance and event
sequence through length three, and longer boundary cases.
