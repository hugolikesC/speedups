# Empty pallets at a loading dock

This workload uses the **text** operation of target CJ. Each position is a
five-minute booking slot. A left parenthesis returns one empty pallet to the
dock, a right parenthesis requests one for an outbound load, and a period
leaves the slot idle. The day starts with no pallets. A pickup with no stock
requires an immediate outside purchase, consumed on the spot. There is no
storage cap or backlog.

After each absolute slot edit, report the pair **(outside purchases, final
stock)** for the revised day. For example, a pickup followed by a return
needs one purchase and leaves one pallet. Swapping their order leaves both
counts at zero. This interpretation matches unmatched closing and opening
counts, respectively.

## Booking traffic

Each seed generates a 12-hour plan of 144 slots with seven to nine bookings
per hour. Pickups are more likely near opening, returns near closing. Both
streams start from the same plan and reschedule 36 bookings. The dashboard
updates on cancellation and again on confirmation at a vacant slot, giving
72 ordered answers. Each move preserves the type of booking.

- **Ordinary** processes three changes within each hourly manifest before
  moving to the next hour. The edit positions can jump within that hour.
- **Adverse** models messages arriving from different carriers throughout
  the day. Both the old and new slot can be anywhere in the plan.

These edits relocate existing events and preserve the daily mix after each
pair. The source editor models individual character substitutions. Long
moves can force a moving split to rebuild or switch to a tree.

## Specialist

For each cut between slots, including both ends, count the returns before
the cut plus the pickups after it. The first cut counts all pickups, the
last all returns. Subtracting the first count from each cut gives the running
net balance. Its most negative excursion determines the purchases required.
Consequently, subtracting the minimum cut count from the first and last
counts gives the two answers.

An edit changes earlier cuts only if pickup status changes and later cuts
only if return status changes. Each cut changes by at most one. The specialist
translates the affected byte ranges and checks for the old minimum and its
predecessor. It partitions longer plans into blocks of at most 255 slots so
every count fits in a byte. In chronological order, leftover pallets in one
block offset purchases in the next. The implementation reads one edit at a
time and builds all tables within the call.

Setup and working space are linear in the number of slots. A changed slot
can require copying and scanning a whole block plus combining one summary
per block. This method relies on unit events and unbounded storage. It does
not generalize to arbitrary ordered summaries.

## Checks

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or newer.
The check compares all four methods with an independent chronological
simulation on both seeds, small exhaustive plans and boundary cases.
