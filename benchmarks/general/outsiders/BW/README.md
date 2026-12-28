# Finding one room for an entire booking proposal

This application uses the BW stations interface. A rule represents one
room's weekly availability. Each bit covers a quarter hour. The low 160
bits cover five eight-hour weekdays, with the first slot of the first
day at bit zero. A set bit means the room is free. Each request asks
whether at least one room can cover every proposed slot. Return one
Boolean per request in order. Searches leave the timetable unchanged.

## Workloads

Both jobs use the same 32 synthetic room calendars. Existing bookings
alternate with gaps of varying length. Each stream interleaves 288
proposals from 36 open booking forms. The source identifier names the
form. Proposals are generated independently of the calendars.

* **Ordinary** searches for one meeting lasting 30 to 120 minutes.
  A form moves the start by 15 or 30 minutes or tries the same time on
  a different weekday.
* **Adverse** searches for two workshop sessions on different weekdays.
  Each lasts 60, 90 or 120 minutes. A form resamples the start of one
  session at a time. Both sessions must fit the same room. A change to
  either session can rule out a previously suitable room.

Time slots occur in consecutive runs. Source continuity comes from
editing a proposal, with no particular room chosen in advance. This
differs from drawing arbitrary subsets of an assigned capability mask.

## Specialist

Pack the room calendars into one integer with 256 bits per room. A
second integer marks the first bit of each room. For a one-slot booking,
the packed calendar already marks all possible start positions. To
extend a run by one slot, intersect the previous start mask with itself
shifted right by one. Build and retain these masks only as longer runs
are requested during this call.

Split each request into consecutive runs. Shift the appropriate start
mask by the run's starting slot and intersect it with the surviving
room markers. A marker remains set exactly when its room covers all
runs checked so far. This intersection prevents combining availability
from different rooms. The calculation may produce stray bits across
packed boundaries, but each tested start plus its run stays within
the room's 256 slots. Empty requests match if any room exists.

Packing costs 32 bytes per room plus construction of the marker mask.
Each extra run length and each run examined takes a shift and an
intersection across up to 256 bits per room. Storage includes one
packed integer per length up to the longest run examined and the
ordered answers. Large room sets, long runs and fragmented requests
can make this work costly. Changes to room availability would require
updating or rebuilding the masks.

Run `python3 -B check.py path/to/trial.py` with the reviewed BW file
and Python 3.10 or newer. The checks cover both seeds, full output
types and order, empty inputs, disjoint sessions and bit 255.
