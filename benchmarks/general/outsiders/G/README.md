# Parcel locker occupancy over rolling windows

This application uses trial G's `ink` operation to count occupied compartments.
One integer records the state of 144 lockers at the end of each quarter hour.
A request returns every occupancy count in a slice, in chronological order.
The outer tuple preserves the order of the requests, including duplicates.

Both jobs use the same four weeks of synthetic readings. Each compartment starts
full with probability one half. In each interval at most one randomly chosen
compartment changes state. The chance of a change is three quarters between
06:00 and 22:00 and one quarter overnight. This simple model leaves runs of
identical readings and occasional returns to earlier states.

* **Ordinary** opens a chart archive with the newest complete seven days first.
  Each earlier chart moves back one day. Together the 22 windows cover the
  entire history, with six days shared by consecutive windows.
* **Adverse** draws 168 inventory checks with replacement. Each asks for two
  successive counts in the order needed to check a possible change. The checks
  arrive in sample order. Sorting and merging many small windows may cost more
  than the few bit counts it avoids.

These patterns test a continuous chain of windows and scattered short pairs.
They differ from nested crops around two marks. Repeated masks also make the
number of distinct values smaller than the number of covered positions.

## Specialist

A single dashboard view normally uses one window width. For multiple requests
`special` multiplies the first clipped width by the request count. A slice of a
Python range gives that width without reading any records. If the estimate
reaches the history length, it converts the whole history once and slices that
tuple. Otherwise it converts on demand. When the first window has two readings
the on-demand path checks each pair's bounds before indexing both rows directly.
Other requests use ordinary slicing. All setup and result construction happen
inside the call. No cache survives the job.

Uniform width is a cost assumption only. Mixed widths can make the estimate
poor in either direction. A full table needs temporary storage for every row
and may convert many unused rows when requests cluster. Individual slices may
redo work. As in trial G, all rows must be valid for the conversion, and the
input and results must be immutable. The specialist also accepts `tabs` and
`packets` for compatibility.

## Checks

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later. The check
compares all four methods with an independent reference, including exact types
and order. It also exercises empty, clipped, mixed and repeated windows.

| Job | Seed | Output entries | Covered positions | Enclosing span | Distinct requested masks |
| --- | --- | --- | --- | --- | --- |
| Charts | 1 | 14,784 | 2,688 | 2,688 | 1,549 |
| Charts | 2 | 14,784 | 2,688 | 2,688 | 1,544 |
| Checks | 1 | 336 | 321 | 2,660 | 250 |
| Checks | 2 | 336 | 319 | 2,660 | 237 |

Direct conversion handles every output entry. The interval method converts
each covered position once. The span control converts the full history for
charts and memoizes by mask for checks. The specialist converts 2,688 rows
for charts and 336 for checks. These counts omit planning, dictionary lookups,
tuple creation and copying references, so they cannot establish elapsed cost.
