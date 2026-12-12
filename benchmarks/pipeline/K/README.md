# A shift board for a sign workshop

A shop has 48 bookings for a 480-minute shift. Before work begins, staff revise
orders, proof approvals, pickup times and machine opening times. Each revision
needs a complete board for the front desk, even when nothing visible changed.

## Scheduling rules

Bookings have reserved places in the queues for three printers, two lamination
rollers and three cutting and packing benches. In booking order, printers rotate
1, 2, 3 and rollers rotate 1, 2. Benches rotate 1, 1, 2, 2, 3, 3. A resource
takes one order at a time and waits for the next booked job even if a later one
could start. Each operation starts as soon as the job and its machine are ready.

All times are integer minutes from shift start. Round each division up to a
whole sheet, batch or carton. An order of `q` signs takes `s = ceil(q / 3)` sheets.

| Operation | Earliest release | Minutes |
| --- | --- | --- |
| Print | Proof approval | `3 + s`, plus 5 to change stock |
| Dry off the printer | Printing complete | 6 on matte, 10 on gloss, 14 on clear |
| Laminate | Drying complete | `2 + 2 * ceil(s / 3)` |
| Cut and pack | Lamination complete | `2 + s + ceil(q / 10)` |

A printer keeps the loaded stock after each job. Changing it can affect both
that booking and the next one on the printer. Drying occupies no machine.
Each operation runs to completion once started. Drying space is unlimited.
Travel and breaks take no time. The shop allows overtime. Pickup deadlines
measure lateness and leave the queues fixed. The model forecasts completion
under existing reservations and assumes production has yet to start.

## Inputs and results

`case(seed)` returns `(initial, nodes, targets, names, frames)`. The 203 inputs
begin with eight opening times in printer, roller, bench order, then three
initial printer stock codes. From index 11 each order has four consecutive
slots for quantity, stock (0 matte, 1 gloss, 2 clear), proof approval and
promised pickup. Initial orders range from 12 to 72 signs. Each frame replaces
zero, one or two slots. Apply all replacements together and retain the inputs.
The 112 frames start with an empty edit and include corrections, quiet
refreshes and occasional reversals of the preceding change.

Each graph step appends its function's return value using the supplied parent
indices. All resource edges run forward in booking order. There are 12 steps
per order plus four shift totals, giving 580 calculations per full evaluation.
Pair the 108 target values with their corresponding names. The board contains
each order's ready time and nonnegative minutes late, each machine's final free
time, the shift finish and overtime, the number of late orders and total minutes
late. Each bench's final free time shares a target slot with its last booking
under a distinct label.

Create one planner per shift and reuse it across the edits.

```python
from app import case, direct

initial, nodes, targets, names, frames = case(1)
planner = direct(initial, names)
for edits in frames:
    wire = planner.apply(edits)
```

The planner retains current inputs, fixed routes, label ordering and a JSON
encoder. It recomputes all times and totals in one pass per request. Every
result is a fresh ASCII JSON array of name and integer pairs sorted by name,
with compact separators and one trailing newline.

## Check

Run `python3 -B check.py` with Python 3.10 or later. Only the standard library
is needed. The check compares every byte from the direct planner with a full
graph traversal on seeds 1 and 2. It also works through four reservations
with hand-calculated times, including a stock change on a shared printer.

For example, 12 matte signs need four sheets and two cartons. If the proof
arrives at minute 7 and the printer opens with matte stock at minute 10,
printing finishes at 17. With both downstream machines idle, drying ends at
23, lamination at 29 and packing at 37. Moving the proof to minute 10 leaves
the whole board unchanged. Moving it to 11 delays this order by one minute
and can push back later jobs. The checks also cover the overtime boundary.

| Seed | Frames after the initial board | Input changed | Input changed but board identical | Most ready times changed in one frame |
| --- | ---: | ---: | ---: | ---: |
| 1 | 111 | 107 | 38 | 23 |
| 2 | 111 | 102 | 31 | 32 |

Rounding and queue waits can absorb a correction. Busy shared machines can
carry a delay across many bookings. A full rebuild does a fixed amount of
scheduling work per order. Each approach must return the complete board on
every request. These counts describe the generated shifts and give no timing
estimate.
