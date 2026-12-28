# Project quotas for a shared rendering pool

A rendering service rebuilds each project's remaining allowance from an
opening balance and a chronological event log. A credit buys a quarter
hour of machine time. Each balance is an integer from 0 to 48. Projects
share machines but have independent quotas. The only output is the final
credit balance for each history, in the original order.

Event 0 grants four credits up to the cap. Events 1 through 5 request
1, 2, 4, 8 or 16 credits respectively. A job spends its full price if
affordable. Otherwise the balance stays unchanged. For example, starting
at 3, an eight-credit request is denied. An hourly grant raises the balance
to 7 and a four-credit request leaves 3. The model omits dispatch and
waiting times.

## Workload

Each seed produces 12 independent histories of 120 days. An hour starts
with a grant. From 8 am until 6 pm on weekdays the job count is uniform from zero
to a project-specific maximum of two, three or four. At other hours a
project submits at most one background job, with probability 10–60 percent
in ten-point increments. All five job prices are equally likely. Opening
balances and weekly starting hours vary. No individual event resets the
balance. A long sequence of four-credit grants alternating with four-credit
requests can preserve different starting balances.

## Manual implementation

The specialist finds the last run of twelve grants. Even an empty account
is full at its end. If no such run exists, the opening balance remains the
starting point.

A second check looks backward through at most one eighth of the remaining
events. It counts grants at face value and subtracts every requested price.
Whenever this sum turns negative, the scan discards that interval and moves
its candidate endpoint earlier. If the sum reaches 48, the account must be
full at that endpoint. Every suffix of the retained interval has nonnegative
nominal gain. Without a capped grant, the actual gain is at least 48 because
denials can only reduce spending. After the last capped grant, the remaining
gain is at least zero. Either way the final balance of that interval is 48.

The remaining events run through the supplied table. Busy histories may
require complete replay plus the searches. Worst-case work is linear in
the event count plus the number of histories. Slicing can copy the remaining
event bytes. The shortcut depends on the specified credit and denial rules.

Run `python3 -B check.py` here on Python 3.10 or newer to compare the
results with chronological replay.
