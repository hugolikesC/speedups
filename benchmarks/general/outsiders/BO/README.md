# Finding a print run between existing bookings

The BO trial's `jump` operation can answer a scheduling question. A print
line has a twelve-hour shift divided into 144 five-minute slots. Each short
order takes one slot. A planner wants the earliest place to add a 20-minute
run between two existing orders, leaving the opening and closing margins
alone. The planner needs a new answer after every edit.

## Representation

The sequence lists occupied slot numbers in strictly increasing order. Two
adjacent starts five slots apart leave four free slots because the first
order occupies one slot. The answer is the zero-based index of the earlier
booking, or −1 if there is no such pair. For starts 0, 4, 9 and 143 the
first opening follows booking index 1. Canceling the order at slot 4
creates an opening after index 0.

Each splice replaces a half-open range of current booking indices. The
output includes the initial answer and every subsequent answer in order.
The generator uses local randomness to produce the following traffic.

- **Ordinary** starts with groups of 6 through 15 consecutive orders,
  separated by up to five free slots. The final group can be shorter.
  The planner makes 32 edits, canceling consecutive orders, inserting new
  ones into gaps or moving a neighboring booking.
- **Adverse** starts with lighter demand, groups of 2 through 6 and up
  to eight free slots between groups. A planning tool supplies 24 complete
  replacement proposals. The first opening can be early and a replacement
  can invalidate the entire previous schedule. Maintaining an index can
  cost more work than checking just the first few bookings.

The source application tests absolute differences between adjacent pressure
readings. Here time moves forward, and cancellations or insertions can
change both the available space and the index of a later opening.

## Calendar specialist

The specialist copies the ordered starts and marks occupied positions in
a 144-byte calendar. It clears removed bookings and marks inserted ones.
A whole replacement starts with a fresh calendar. A byte search finds the
first run of four zeros strictly between the first and last starts. Binary
search in the ordered starts finds the booking immediately before the run.
No later edit is consulted.

For N bookings and H slots, setup takes O(N + H) work and storage.
Each edit updates the affected marks and can move a suffix of the list.
A search for the fixed run can inspect O(H) bytes and the index lookup
takes O(log N) comparisons. This design depends on a short, regular time
grid, unit bookings and unique, increasing starts within the shift.
An extensive sparse calendar could make the occupancy array impractical.

Run `python3 -B check.py PATH_TO_TRIAL_PY` with the BO module as the
argument. The checks compare complete ordered answers and exact types
against independent replay for seeds 1 and 2, boundaries, and every pair
of subsets of a five-position grid with the reverse edit.
