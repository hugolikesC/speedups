# Tool rental pickup queue

A depot prepares rented tools in scheduled pickup order. After a desk
update, the staging screen lists the next k reservation IDs. A reservation's
ID is its position in the original roster. Earlier IDs take priority when
several pickups share an appointment.

## Data and rules

`cases(seed)` returns one job containing the initial scores, k and an
ordered tuple of batches. A pending reservation scores the negative of its
appointment minute from the start of the ten-day calendar. Collected and
cancelled bookings both score −10¹². The roster stays fixed. A batch holds
distinct IDs paired with absolute replacement scores. Apply all changes
before returning the k IDs in descending score order, breaking ties by
smaller ID. Empty batches request a refresh. Closed bookings can appear
at the end if fewer than k remain pending.

The synthetic calendar starts with 2,000–3,000 reservations and a screen
capacity of 12–32. Each day has quarter-hour appointments from 07:00
through 17:45. Half of the booking probability falls in the first two
hours and 30 percent in the last two. Six days of updates include opening
reviews, pickups, deferrals, a midday refresh and closing reviews of the
next day's bookings. A review may confirm a time without changing it.
The remaining calendar supplies later pickups and room for deferrals.

## Manual implementation

`special(initial, k)` groups IDs by score and sorts the distinct scores
once. Each `apply(batch)` moves changed IDs between sets. Binary search
locates a score for insertion or removal when a group appears or disappears.
To fill the screen, visit groups from highest score down and sort each
visited set by ID. The last group can straddle the cutoff.

The previous reply remains valid if every changed ID ranks strictly behind
its last entry both before and after the change. In that case none of the
displayed bookings moved and no other booking can enter. The implementation
still records every change for later requests.

For example, scores −450, −420 and −420 give IDs 1 and 2 for a two-place
screen. Moving ID 0 to minute 420 makes all three appointments equal, so
the next reply is IDs 0 and 1.

For n reservations and d distinct scores, setup costs O(n + d log d) with
ordinary set costs. Moving a booking between existing groups takes expected
constant work. Changing the sorted score list can shift O(d) entries. A
refresh that visits m bookings can cost O(m log m) even for small k if
many bookings tie. The calendar retains O(n) storage plus replies held
by callers. No later batches are consulted.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
each update against stable full sorting and retain old replies across
interleaved calendars.
