# Peak packing queues before dispatch

These workloads use the `peak` operation from trial BJ for parcel dispatch
planning. The input is the number of new orders minus available packing
slots in each ten-minute period. Orders arrive before service, one order
takes one slot, and unused slots expire. Each proposed shift starts with
an empty queue. Orders outside the interval belong to another shift.

The answer is the largest number of orders still waiting **after** service
in any period of the shift. With net counts of 6, −9, 4 and 3, the queue
closes at 6, 0, 4 and 7. The peak is 7. An empty queue discards unused
capacity, so at any close the queue equals the largest nonnegative sum
ending there, allowing an empty sum. Taking the maximum over all closes
gives the maximum contiguous sum requested by BJ.

## Two reports from the same operation

Both reports use two synthetic twelve-hour days, each with 72 periods.
Orders arrive in a regular stream with three bulk releases per day.
Staffing changes during the day and one packer takes a break. Each packer
can process five orders per period. No interval crosses the overnight gap.

* **Ordinary** compares possible shift openings for six scheduled truck
  departures per day. Each opening is paired with all later departures
  within eight hours. The matrix has many windows with the same deadline.
* **Adverse** audits every close over the latest 30, 60, 90 or 120 minutes,
  clipped at opening. These rolling windows have distinct deadlines. Their
  short spans leave little work to share.

These reports use operational deadlines and lookback periods in place of
independently sampled endpoints. Each request has inclusive zero-based
endpoints and a `None` context. The final period ends at departure.

## Specialist

`special` accepts any static BJ peak batch. It groups requests by inclusive
end and records their original positions. A group with a single request
uses a forward queue scan. For a repeated end, scan backwards once to the
earliest requested opening. At each position, the best sum starting there
is the current net count plus the best sum starting one period later,
clamped at zero. Record the largest such sum seen so far. This gives the
answer for every opening in that group. Scatter results back to their
original positions, preserving duplicates.

For Q queries the work is linear in Q plus the sum of the longest spans
per distinct deadline, assuming ordinary dictionary costs. Extra space is
linear in Q plus the single longest span. Grouping costs work even when
every end is unique. The method needs the full batch, and the queue model
does not represent work already waiting at a shift opening.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
The checks compare all four solvers with an independent prefix-sum oracle.
