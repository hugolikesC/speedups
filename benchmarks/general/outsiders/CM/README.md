# Dividing render slots between previews and exports

This application uses the CM `raster` operation to replay a scheduler for
two classes of work. Both classes always have work ready. A worker handles
one equal-sized tile per slot. An input byte gives the export share in
units of 1/256 of a slot. Unused credit carries forward between slots.

The input is `("raster", credit, shares)`, with a starting credit from 0
through 255 and a byte string of shares. Add the share to the credit. When
it reaches 256, dispatch an export and subtract 256. Otherwise dispatch a
preview. Return the final credit, the total number of exports and a byte
string in slot order with 1 for export and 0 for preview. For example,
starting at 200 with shares 40, 40 and 240 gives decisions 0, 1 and 1,
two exports and final credit 8.

## Workloads

Both traces contain 3,200 to 4,000 slots. They model changes in demand
over time. The decisions depend on the recorded demand and do not feed
back into it.

* **Ordinary** switches between editing, review and idle periods. Each
  mode has an export target drawn from 8–20, 25–45 or 65–90 percent,
  respectively, rounded to the nearest share unit. The share moves up to
  three units per slot toward the new target. This produces ramps and
  plateaus of varying lengths without fixed alignment.
* **Adverse** divides capacity in proportion to the number of backlogged
  queues in each class. Counts vary independently by up to three per slot
  and stay between 1 and 64. The controller rounds the export share down.
  Small changes in demand can interrupt exact repetitions.

The accumulator that selects printer dots in CM now selects a queue.
Activity changes and queue counts determine when a share recurs. The
model assumes equal service costs and cannot account for stalls or empty
classes.

## Specialist

For each prefix, the cumulative number of exports is the accumulated
share including starting credit, divided by 256 and rounded down. A single
slot can increase this count by at most one. Its parity therefore flips
exactly when the slot goes to an export.

`special` builds unsigned long prefix sums in chunks of at most 4,096
slots. It finds the native byte containing bit 8 using the value 256.
It packs that byte from each sum in stream order, takes the exclusive OR
of adjacent bytes and masks their low bits. The result contains one
decision byte per slot. The final sum supplies the export count for the
chunk and the credit for the next chunk.

The specialist accepts all valid CM raster streams. It relies on byte
shares, a divisor of 256 and at least 32 bits per unsigned long. It makes
linear passes even for constant input. Temporary arrays and integer
conversion add work on short streams. Scratch space per chunk is bounded,
and the output pieces require linear space before the final join.

Run `python3 -B check.py path/to/trial.py` on Python 3.10 or later. The
checks compare the three CM methods and the specialist with an independent
cumulative count for every slot, including chunk boundaries.
