# Court fixture board

The board shows kickoff, expected finish and the first quarter-hour booking
available after the court has been reset. It preserves the round, division,
court and two side numbers from the ticket.

A ticket starts with the fixed-width fields `HH:MM NxPP+BB/RR`. The single
digit N counts periods. The other three numbers give minutes per period,
minutes between periods and minutes to reset the court. All times are
local. The board uses extended hours after midnight, so 24:35 means 35
minutes into the following day.

For example, the ticket
`09:00 4x08+02/07 R01 D04 C1 05 v 12` becomes
`09:00-09:38 next 09:45 R01 D04 C1 05 v 12`. Four periods include three
breaks. Resetting takes seven minutes, so the 09:45 booking is available.
An eight-minute reset would move the next booking to 10:00.

## Schedule and conversion

The synthetic schedule covers 24 divisions at separate venues. Each round
pairs 28 sides in each division. Up to four courts start together in waves
90 minutes apart. The seed varies the draw, formats, opening times and
division order. A division and round identify a block of 14 fixtures.
Within a block, kickoff identifies the wave and the court identifies the
match. This keeps the tickets distinct even in an 8,192-entry batch.

`convert` parses one valid ticket, adds the periods and intervening breaks,
then rounds the finish plus reset up to the next quarter hour, including
an exact boundary.

`fast` uses two dictionaries local to one call. It groups identical tickets,
then shares the time calculation across different fixtures. The first 16
characters determine the whole 22-character time heading. Each fixture keeps
its own suffix. Dictionary insertion order suffices when every input is
distinct. Otherwise an ordered lookup restores all repeated positions.

With ordinary hashing, the work is linear in input length, with one time
calculation per distinct booking prefix. The generator uses six formats
and 35 possible kickoff times from 08:00 through 16:30. That bounds the
number of time calculations at 210 even for 8,192 distinct tickets.
The converter also accepts other valid times and formats. Extra storage
scales with distinct tickets and prefixes. Small batches or fixtures with
different timings throughout can make the tables cost more than direct
conversion.

Run `python3 -B -bb check.py` for manual examples, an independent parser,
schedule checks, both full schedules, permutations and mixed batches.
