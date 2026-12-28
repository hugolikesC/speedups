# Preview the oldest waiting support ticket

A support supervisor edits three routing options. After each edit the preview
shows the first unassigned ticket matching the chosen topic, channel and
response deadline band. The queue is a fixed snapshot for the whole editing
session. Time does not advance and previewing a ticket leaves it in the queue.

Rows are integer tuples `(topic, channel, age, target)`. Topic codes range
from 0 to 7. Channels 0, 1 and 2 mean email, chat and callback. Age is the
nonnegative number of minutes already waiting and target is the positive
number allowed for a first response. Older tickets come first. Ties keep
their input order.

The deadline band is 0 when the ticket is due now or overdue, 1 with 1 to
10 minutes left and 2 with more than 10 minutes left. A request encodes the
three menu choices as `9 * topic + 3 * channel + band`. The projection derives
the same key from a ticket. Each reply is a zero-based row index or -1 if
nothing matches, including keys outside 0 through 71.

For example, the three callback tickets `(1, 2, 60, 60)`, `(1, 2, 50, 60)`
and `(1, 2, 20, 30)` give replies `(0, 1, -1, 1)` for edits
`(15, 16, 17, 16)`. Both tickets with ten minutes left match the second
preview. The older one appears first.

## Synthetic sessions

The ordinary queue has 600–839 tickets. The channel mix is 55% email, 25%
chat and 20% callback in expectation. One topic's callback desk just reopened.
A surge produces 1,440–1,759 tickets with an 80%, 15%, 5% mix and all
callback desks newly reopened. These desks have waits of 0–4 minutes and
targets of at least 15 minutes, so a search for overdue callbacks can miss
across the entire queue.

Topics are sampled uniformly. Targets in minutes are drawn from 60, 120 or
240 for email, 5, 10 or 15 for chat and 15, 30 or 60 for callbacks. Other
waits favor recent arrivals by taking the smaller of two draws. Their upper
bounds are 299 minutes for ordinary email, 479 for surge email, 25 for chat
and 89 for callbacks.

The supervisor checks due callbacks across all topics, then switches to
each other deadline band on the last topic. Another 16–28 edits change one
menu choice at a time. These are synthetic traffic assumptions.

## Baseline and checks

`special` builds a 72-entry table inside each call. Traversing tickets in
reverse lets earlier positions overwrite later matches. The table answers
requests in order with no need to know future selections. For N rows and Q
requests, setup and lookup cost O(N + Q) time and constant table space plus
the output. Even a brief session pays for a full scan. Changing the snapshot
requires rebuilding the table.

Run `python3 -B check.py` here with Python 3.10 or later. The reference
decodes each request and scans from the front using raw age comparisons.
Checks include both seeds, all menu combinations, boundary minutes, repeated
keys, missing keys and first matches at either end of the queue.
