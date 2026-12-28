# Material dispatch before tool bookings

Before the first cart leaves, a workshop needs k material requests to review. Four urgency levels reflect how many departures could still serve each request. Each frame updates counts and booking times, then provides the current board in tie-breaking order. The result contains one tuple of k cards per frame. Each card gives the ticket, pickup bin, piece count, tool, latest possible departure, last feasible scheduled run and urgency level.

This is a triage board. Each ticket is assessed independently. A recommendation neither reserves stock nor guarantees that all selected jobs fit on one cart.

## Inputs and rules

A payload holds setup and a tuple of frames. IDs are zero-based positions in the setup tables. Setup contains bins, kit definitions, tool locations, bookings, an increasing schedule of cart departures and a positive k. Coordinates are nonnegative metres from the desk. Times are integer minutes from opening.

* A bin has x, y, stock and held units. Free stock is the nonnegative remainder after holds. A kit specifies primary bin, reserve bin and pieces needed. Use the first bin that can fill the entire kit. If neither can, a special issue at the desk takes 15 extra minutes and the card shows a pickup bin of `None`.
* A booking gives a kit, tool and start time. The cart goes from the desk to pickup and then to the tool along grid aisles. Allow one minute per started 30 metres of total travel and one per started four pieces packed. Subtract this lead time from the booking start to obtain the deadline.
* Each frame contains absolute (bin, stock, held) updates, absolute (ticket, start) updates and at least k ticket IDs. Updates persist. Count runs up to and including the deadline. Zero, one, two to three and four or more runs receive levels 3, 2, 1 and 0 respectively. Higher levels come first. A missed schedule gives a last run of `None`.

## Two implementations

The direct version maintains free counts and start times. It scans the current board into four bounded lists. As soon as k tickets have the highest level, no later ticket can displace them.

The integrated version asks a booking query for its deadline. It asks the kit query for a pickup bin, which asks the free-stock query for the primary bin and consults the reserve only if needed. These nested reads let several bookings share an answer and let a change to an unused reserve leave the primary path alone.

The deadline tuple feeds `map` for a binary search of the timetable, `then` for the urgency level and `top(k)` for board positions. Separate tickets can share a deadline, and different deadlines can permit the same number of runs. The selected tickets request their current bins from the same query engine. A bin change can leave the deadline unchanged, so a repeated ranking still needs fresh card details.

The local stream keeps much of the board while a few edits arrive. Turnover replaces the view and changes many counts and bookings. Tracking reads, forming query batches and maintaining rankings may cost more than the simple arithmetic and four lists, particularly with broad edits.

Run `python3 -B -S check.py` with the package root on `PYTHONPATH`. The checks cover two hand-calculated examples and both generated streams on seeds 1 and 2, including verification and a three-entry cache.
