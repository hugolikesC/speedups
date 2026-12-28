# Largest print runs over rolling booking periods

This application uses the BR `peak` operation. A print shop reviews the
largest single order it accepted during each possible booking period.
The measure is copies in one run. An order belongs entirely to the day
it was booked. The report says nothing about total production or capacity.

The ledger is a tuple of nonnegative order sizes. Cumulative offsets mark
calendar days beginning on Monday. Equal offsets preserve empty days. For
each requested duration, the answer lists every fully observed window in
start order, with zero for an empty window. Durations retain their input
order and duplicates.

## Traffic

The synthetic shop books 18 to 40 runs per weekday, 4 to 12 on Saturday
and none on Sunday. Orders mix small proofs of 1 to 25 copies, six common
quantities and bulk campaigns in multiples of 250. This produces variable
bin sizes, repeated peaks and regular gaps. The original peak workload
uses groups of audio samples with elevated levels toward both ends.

* **Ordinary** compares four-week and 30-day planning periods across the
  most recent six weeks. The windows share some days.
* **Adverse** uses the same ledger over 13 weeks for daily, three-day,
  weekly and fortnightly reports. No single day belongs to every window.
  Empty Sundays still occupy calendar positions.

## Independent control

`special` accepts any valid BR peak payload. It finds the maximum of each
day once. As the window slides, a new day at least as large as the old
maximum establishes the next answer. Otherwise the maximum survives
unless a day attaining it left the window. In that case the control scans
the new window of daily peaks. A tie can cause an unnecessary rescan.

For N orders and D days, daily aggregation takes O(N + D) work, including
slicing. Each duration w requires an initial scan of w days and constant
work per slide plus O(w) per rescan. Strictly decreasing daily peaks
force a rescan at every slide. Storage includes D daily results, temporary
slices and the full requested output. Each call builds its own state.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
The check compares all four methods with a separate order-by-order scan,
including tied peaks, empty days, repeated widths and falling maxima.
