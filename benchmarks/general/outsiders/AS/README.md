# Meeting room calendars for AS

The bitmap operation also describes a day of reservations. One row represents one room. Bit zero is the first quarter hour after midnight, and each set bit reserves that interval. Mode 0 reports occupied quarter hours. Mode 1 reports the end of the last booking in quarter hours since midnight, or zero for an empty day. For example, a room booked only from 09:00 to 10:30 has six set bits, numbered 36 through 41. Its replies are 6 and 42.

## Two ways to use the same calendar

Both jobs start with the same synthetic rooms, ordered by building and floor. Eight buildings have three to five floors each and six to eleven rooms per floor. Reservations start between 08:00 and 18:00 and last up to two hours. Within a room they never overlap. Each update supplies the new mask for every room it covers. Repeated writes to a room take effect in order.

* A planner revisits building summaries, switches between occupancy and closing time, and occasionally opens a campus overview. Each refresh carries up to three individual room reports.
* A wall panel displays occupancy for a single floor. Each refresh imports two to five complete floor snapshots from across campus after local reservation changes. Some snapshots include unchanged rooms. This is adverse for caches that track changes throughout the campus while the display needs only a few rows.

These are fixed room groups with clustered changes. The panel can receive many writes outside its window, unlike a full bitmap replacement. Both jobs assume one fixed day of 96 slots, no changes to room order and no bookings crossing midnight.

## Specialist

The specialist copies the initial row references, applies each patch and keeps the latest immutable reply for each mode of the current window. A move or an intersecting write invalidates both replies. Other updates leave the displayed rooms unchanged. The method processes requests in order, including edits attached to empty displays.

Initialization takes linear work in the number of rooms. Each patch costs its length plus a range check. A cached reply can be shared directly. A miss maps the requested view over the entire visible slice, even for a single changed room. Frequent moves or changes inside a large window can therefore discard useful work. The two cached replies need at most twice the window width in bytes, in addition to row references and the returned answers.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or newer to check both seeds, ordered and overlapping updates, empty windows, saved replies and boundary values against an independent replay.
