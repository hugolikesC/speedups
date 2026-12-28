# Overnight departures for ASCII route boards

A transit interchange receives one timetable row per departure. Its signs
show a 24-hour clock, a route number, the destination, a stop on the way
and a boarding bay. The signs support uppercase ASCII. For example, the
export row `24:00|007|Marché|Gare Sud|03` becomes
`00:00+1 R7 TO MARCHE VIA GARE SUD / BAY 3`. The suffix marks the next
calendar day of the same service.

## Input contract

The opening clock has two digits for the hour from 00 to 47 and two for
the minute from 00 to 59, separated by a colon. Vertical bars separate
the five fields. Routes and bays are positive decimal numbers padded to
three and two digits respectively. Each stop name uses up to 24 Latin
letters and spaces, with accents that decompose into an ASCII letter and
a combining mark. Uppercasing, Unicode NFKD normalization and removal of
non-ASCII marks give the spelling used on the sign. Names requiring other
transliteration rules would need a separate policy.

The synthetic timetable has 16 bays with four staggered departures per
bay in each ten-minute wave. Bay assignments rotate every six hours.
The seed chooses the opening time and route, bay and stop assignments.
The 64 line indices in a wave yield different route numbers because their
largest separation times seven is 441, below the modulus of 999. Each
return of a route advances its service clock by ten minutes. Even with
8,192 departures the latest possible clock is 31:16, so all rows remain
distinct without an extra identifier.

## Reusing parts of a sign

`convert` renders one row and normalizes its complete title. `fast` uses
the part after the clock as a key for the title. Two departures can share
the entire title even if their times are on opposite sides of midnight.
A different bay creates a new title. Stop names still share their ASCII
spellings across titles because spaces and fixed ASCII labels separate
them. The clock has fixed width, so comparison with `24:00` identifies
exactly the entries that need a day adjustment.

All dictionaries are local to the batch. The first preserves first-seen
row order. With repeated rows, looking up each original input restores
every occurrence. Storage grows with the distinct rows, titles and stop
names. Slicing and hashing can outweigh the saved work for short lists
or for routes with few shared stops and titles.

Run `python3 -B -bb check.py` to check individual signs, mixed and repeated
inputs, and two full timetables against a separate spelling and clock
calculation.
