# Dispatching customer support work

A help desk refreshes its open tickets every five minutes. Each snapshot
needs a next task, destination, priority for dispatch and minutes until the
task is due. This is a synthetic policy. A preview neither performs the
task nor changes the ticket.

## Input

`cases(seed)` returns an ordinary shift and a busy handover, in that order.
Each job is a tuple of rows paired with an empty request tuple. Each row
is a complete snapshot of nine signed 31-bit integers.

| Index | Field | Meaning |
|---|---|---|
| 0 | Ticket | Synthetic number for following a ticket across refreshes |
| 1 | Now | Minutes since the first refresh |
| 2 | Mode | 0 first reply, 1 progress update, 2 waiting for customer, 3 booked call |
| 3 | Priority | 0 low, 1 normal, 2 high, 3 critical |
| 4 | Plan | 0 standard, 1 expedited |
| 5 | Desk | Product desk 0, 1 or 2 |
| 6 | Anchor | Minute of arrival or most recent outgoing contact, unused for calls |
| 7 | Appointment | Promised call minute, zero outside call mode |
| 8 | Reminders | Prior reminders sent while waiting, 0 through 2, otherwise zero |

A ticket can enter the board with prior history, so times can be negative.
The current priority applies to the original clock even after reassessment.
All times are elapsed minutes without calendar adjustments.

## Dispatch rule

`compute(row)` returns four integers in the order task, desk, rank and
signed minutes left. Rank zero holds a future task. Higher ranks go first.
Zero minutes means due now and a negative value means overdue.

- First replies and updates use their mode as the task and stay at the
  product desk. The low-priority standard targets are four and eight hours
  respectively. Each priority increase halves the allowance. The expedited
  plan halves it again. Rank starts at priority plus one, becomes 4 in
  the last 15 minutes and becomes 5 when due.
- Waiting pauses agent work. Automation desk 3 schedules a reminder
  (task 2) or closure after two prior reminders (task 4), exactly 24 hours
  after the last contact. The rank is zero until due, then 2.
- A booked call (task 3) stays at the product desk. The appointment sets
  the deadline. Rank is zero more than five minutes out, 4 during the
  final five minutes and 5 when due.

For example, a normal standard ticket at desk 2 that arrived at minute
zero needs a first reply by minute 120. At minute 105 the answer is
`(0, 2, 4, 15)`. If reassessed as high at minute 110 it was due at minute
60 and the answer is `(0, 2, 5, -50)`.

## Workloads and baseline

Each stream covers 10–15 refreshes of 32–47 slots in board order.
A vacated slot receives a different ticket. Continuing tickets can change
priority or move between workflows following contact. The adverse handover
draws from a broader backlog with more frequent replacements, reassessments
and contacts. These distributions illustrate different traffic patterns.

`special(rows, requests)` unpacks each snapshot and applies the policy in a
single loop. It builds the complete answer tuple in input order, including
repeats. Apart from the output it needs constant working space. Neither
method sorts tickets, assigns agents or looks up prior snapshots.

Run `python3 -B check.py` with Python 3.10 or later to compare both paths
with an independent reference on both seeds and on dispatch boundaries.
