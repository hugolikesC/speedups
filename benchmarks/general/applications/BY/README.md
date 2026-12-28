# Rental reservation preparation queue

A vehicle rental depot displays the next 40 reservations to prepare.
Its board has 1,280 occupied slots. A slot number is a stable position on
the board. The reservation occupying it can change on any import.

Times use quarter-hour blocks from midnight. A reservation's score is
96 minus its pickup block plus its preparation lead time in blocks. The
score counts how many blocks remain in the day when preparation must
begin. An earlier deadline gives a higher score. Equal deadlines go to
the smaller slot number first.

For example, a 09:30 pickup with an hour of preparation and a 09:00
pickup with half an hour of preparation both require an 08:30 start.
Both score 62. If their slots are 17 and 4, slot 4 appears first.

## Synthetic imports

Each job starts with a complete board and spans five pickup days. Each
pickup has an 80% chance of being sampled near an arrival wave. Other
pickups are drawn from 05:00 onward. Lead times range from 15 to 90 minutes.
Each day has four partner imports replacing 160 to 480 distinct slots
apiece and one display refresh with no writes. Each new day replaces all
slots, giving four full replacements and 29 requests overall. Replacement
reservations can have the same score as their predecessors.

## Online implementation

Call `special(initial, k)` once, then call the returned board's
`apply(batch)` for each tuple of distinct slot and score pairs. Each
reply is a tuple of the leading k slot numbers after all writes.
The board stores its own scores and the last immutable reply. Empty
refreshes can reuse that reply.

For a short list of leaders, the board tries to store one byte per score.
It captures the old maximum before writing, using the previous leader
when available. The greater of that bound and the incoming scores covers
every possible new leader, even if the previous leader was demoted.
The board searches score levels in descending order. Each byte search
resumes just beyond the previous match, preserving ascending slot order
within a tie. It stops at the requested number of IDs.

Initialization takes linear space and work. After b replacements, checking
d levels on n slots takes at most b writes, d scans of n bytes and k
successful searches, with d at most 256. A large gap between successive
scores can cause many unsuccessful scans. The first request also needs
the initial maximum.

When k exceeds half the board or a score falls outside 0 through 255, the
implementation uses a list and stable full sorting, with a maximum search
for a single leader. If a wide value appears mid-import, it copies the
current scores and replays the replacements. Assigning the same values
again leaves the final board unchanged. The board stays in this general
mode for later imports.

Run `python3 -B check.py` with Python 3.10 or newer. It compares each
reply with a stable full sort and checks ties, full replacements, empty
refreshes, wide scores, independent boards and retained answers.
