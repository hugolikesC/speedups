# Park attraction wait forecasts

A sign service combines requests from entrance boards and walking routes.
Each card asks how long someone arriving at an attraction in 0, 5, 10,
15, 20, 25, 30 or 35 minutes should expect to wait. Identical cards
can appear on several panels. Each refresh returns every card in the
requested order.

## Model

The park has six areas of four attractions. For attraction r and lead h
in five-minute periods, the card number is 8r + h. All counts are
nonnegative integers. Each snapshot contains three fields per attraction
and one per area, for 78 fields in total.

* `capacity_r` is the number of guests served in five minutes. Zero
  suspends service and returns −1.
* `queue_r` is the current number waiting.
* `arrivals_r` is the baseline number arriving per five minutes.
* `load_z` is the demand percentage in area z. Multiply baseline arrivals
  by this percentage, divide by 100 and round to nearest, with halves up.

Apply every replacement before answering. With current queue q, adjusted
arrivals a and positive capacity c, the projected queue is the greater
of zero and q + h(a − c). The raw wait is 300 times this queue divided
by c, rounded up to whole seconds. The display rounds up to five-minute
bands and caps the result at 120 minutes. A closed ride stays at −1.

For example, 11 people waiting, service for 10 and seven arrivals per
period give 330 seconds now and 240 seconds one period later. The two
cards show 10 and 5 minutes. This simplified forecast assumes constant
rates over the requested horizon.

## Traffic

Both streams have 32 refreshes. Ordinary traffic combines the entrance
board with neighbourhood panels that can join, leave, move or change
their walking times. Most corrections affect a few queues. One attraction
pauses service while its queue and arrival rate are revised, then reopens.

The adverse stream models an operations display after crowds shift.
It shows all eight arrival times for every attraction. Each refresh after
the first revises the queue and arrival estimates across the park. Service
changes and rotation of the area shown first add further variation.

## Specialist and transfer

The specialist builds a bit mask of dependent attractions for each field.
It combines the masks of changed fields before rebuilding any forecasts.
This covers every possible read even while an attraction is closed.
Immediate queries require no demand estimate, and zero baseline arrivals
make the area percentage irrelevant. A conservative mask can therefore
rebuild some unaffected values.

One calculation produces eight display values for a ride. For a
nonnegative projected queue Q, the band count before capping is the
ceiling of Q divided by c. An integer band b covers the rounded seconds
exactly when 300b is at least 300Q divided by c. This removes the
intermediate rounding. The forecast is monotone in the lead, so equal
display values at both ends certify the entire row.

The result table is indexed by card number. An `itemgetter` retains the
current selection order, including duplicates. A changed order only
requires a new selection from this table. When both the table and request
sequence are unchanged, the previous immutable reply remains valid.

A general runtime can similarly keep computed values by item, separately
from the positions that display them. It can combine invalidations across
a batch and stop propagation when postprocessing hides a change. If it
tracks only observed reads, it must refresh those dependencies even when
the output stays equal. Here a dense table is practical because there
are only 192 possible cards. Large sparse domains would waste work on
unrequested items. Frequent changes can require rebuilding every row.

Run `check.py` without arguments to compare the complete output with fresh
evaluation and an independent stepwise model. Cases include changes while
closed, repeated cards, reordered panels and rounding boundaries.
