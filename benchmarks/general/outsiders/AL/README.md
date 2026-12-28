# Finding start dates and times for a workshop series

This application uses the `floor` interface of target AL. Each calendar row
is a day with 18 half-hour slots from 08:00 to 17:00. A dot is available
and a hash mark is reserved. A plan lists every required slot as an integer
pair giving its clock offset and day offset. Both minima are zero, possibly
on different days.

Count every start date and time that fits the entire series. A translation
moves all sessions together. No session can cross closing time. Overlapping
alternatives count separately because this is an availability search.
Queries share one calendar and do not make bookings. Return one count per
plan in request order.

The clock origin is the earliest time of day across the series. For example,
if a finishing visit starts an hour earlier than the first class, the first
class has clock offset two and the visit has offset zero. The count still
corresponds one to one with possible starts of the first class.

## Traffic

The ordinary job covers 28 days of existing bookings and setup holds.
Weekends have an extra hold. Six weekly series of two to four sessions
alternate with six projects requiring a shorter finishing visit two to
seven days later. Visit times can differ by up to an hour. These plans
contain long gaps and adjacent runs of required slots within a session.

The adverse job compares three lengths for a five-session intensive course
in a 31-day month with occasional maintenance at opening or closing. One
session needs extra cleanup time. The fifth class falls 28 days after the
first. Only three start dates and at most five start times per date remain
before checking availability. With so few alternatives, building an index
can cost more work than checking them directly.

## Specialist

The specialist packs available slots into one integer in day order without
padding. It groups consecutive offsets on the same day into sessions.
An unordered plan can split a session into smaller tests without changing
which cells it requires.

A mask for duration one is the availability map. To extend a duration by
one slot, intersect its mask with the availability map shifted right by
the current duration. Each duration is built once as needed within a job.
A separate mask limits the starting day and time using the plan's largest
offsets. This prevents adjacent days in storage from creating false matches.
Shift each session mask back by its starting offset, intersect the masks
and count the surviving bits.

For N calendar slots and longest tested session L, the duration table
occupies up to O(NL) bits. Every plan still needs a pass over its offsets.
Long sessions increase setup and scattered slots limit grouping. The method
assumes a fixed daily schedule with no overnight bookings or flexible gaps.

Run `python3 -B check.py PATH_TO_TRIAL_PY` with Python 3.10 or newer.
The check uses an independent set of free slots, both seeds, all 64
two-day calendars with three slots per day and explicit boundary examples.
