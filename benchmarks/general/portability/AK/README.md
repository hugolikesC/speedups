# Refreshing a customer support worklist

A support team reviews all unresolved tickets, including those waiting for
a customer. Each row contains six integers in order.

1. Ticket number
2. Team number
3. Assigned agent slot within the team, or zero for unassigned
4. Plan, with zero for standard and one for priority
5. Minute when the latest customer turn began
6. Minute of the last public agent reply, or zero if there has been none

Ticket and team numbers are positive. Timestamps are positive whole minutes
through the review at minute 43,200, except for the zero sentinel. Additional
messages in the same customer turn do not restart the clock. A timestamp tie
means the agent has answered.

A reply is due within four hours on the standard plan and one hour on the
priority plan. Later turns get twice that allowance. When the agent has
already answered, the only task is a reminder after 72 hours of silence.
The rules use elapsed minutes with no business calendar.

Each answer is an ordered tuple of action, ticket, team, assigned slot and
minutes remaining. Negative minutes mean late. An idle ticket gets five
zeros. Action 1 means a due reminder, 2 a routine reply, 3 a reply due in
0 through 15 minutes and 4 an overdue reply. A reminder keeps code 1 even
when late. For example, an unassigned priority ticket 27 in team 3 opened
at minute 43,150 with no reply yields `(3, 27, 3, 0, 10)`.

## Inputs and comparison

Each seeded pair has 640 synthetic tickets in ticket order and an empty
request tuple. In the ordinary snapshot, each ticket has a 1 in 32 chance
of needing its first reply and a 1 in 32 chance of needing a later reply.
The rest have waited for customers for 1 minute through 75 hours. In the
adverse snapshot a service notice prompts roughly four in five of those
waiting customers to reply within the last three hours, after the agent's
message. Routing, plan and prior agent reply stay fixed. The distributions
are illustrative.

`compute` decides one ticket. The independent batch implementation
`special` computes deadline cutoffs once per call and makes a single
ordered pass. It needs constant working storage apart from the answer
buffer and returned tuple. Neither function sends messages, updates tickets
or tracks previously delivered reminders.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks cover both seeds, complete typed answers in both orders,
deadline boundaries, tied timestamps and stability of earlier replies.
