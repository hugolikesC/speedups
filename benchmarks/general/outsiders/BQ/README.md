# Reusable tote occupancy at a parcel depot

This application uses the `motion` operation from trial BQ. A depot tracks
how many reusable totes are away and their cumulative use in tote-minutes.
Every minute records dispatches minus returns, offset by 128 to fit in one
byte. Start with no totes away. Apply the change before charging the minute.
A day ends with a pair of integers giving the current balance and the sum
of all minute-end balances since the start. Both carry over at midnight.

For example, bytes 130, 128 and 127 produce balances of 2, 2 and 1, so the
reply is (1, 5). Simultaneous movements cancel. The stream cannot identify
individual totes or reveal changes within a minute.

## Traffic

Both cases contain 14 daily frames of 1,440 bytes. The weekly schedule
can repeat entire days, with long idle periods inside each day. This differs
from a repeating sequence of acceleration commands between two ramps.

* **Ordinary.** Every weekday has one dispatch of 4 to 24 totes per half
  hour from 6 am to 10 pm. Each batch returns the following day in the
  second half of its original slot. Routes and quantities stay fixed for
  a week. Saturday has returns only and Sunday has no movements.
* **Adverse.** During a peak fortnight the depot sends 0 to 3 totes each
  operating minute, including weekends. Each batch returns the next day
  at the same minute or up to 30 minutes later. At most 31 batches of
  three can return together. The final day's dispatches remain outstanding.
  Frequent irregular movements challenge both repetition and sparse scans.

## Specialist

The specialist compares consecutive frames by value. Equal frames reuse
their net change and their contribution from a zero opening balance. For
a frame of length n, the actual contribution also includes n times the
opening balance. Repeating a day can therefore yield a different reply.

On a new frame, count the neutral bytes. If at least seven eighths are
neutral, translate the bytes into a temporary event mask and find the
marked positions. A change at zero-based position i affects the final
(n − i) minute-end balances, including the balance for its own minute.
Otherwise sum the raw bytes and their prefix sums, correcting both for
the offset. The density threshold is a heuristic.

Comparison, counting and translation each can scan the frame. The mask
uses one byte per minute. Dense traffic can pay for the detection pass
without finding any reusable work. State is local to one call.

Run `python3 -B check.py path/to/trial.py` on Python 3.10 or later.
