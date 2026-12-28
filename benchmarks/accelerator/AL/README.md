# Community hall room suggestions

A booking desk previews which room to offer for a group activity. Rooms
1 through 8 are in offer order. The desk tries the first open room with
enough seats in the requested layout. A suggestion never reserves a room,
so two requests can receive the same offer. Changes to the calendar and
seating limits take effect before all requests in a frame.

## Request and reply

There are 21 sessions, morning, afternoon and evening for each of seven
days, numbered 0 through 20. The fields `open_0` through `open_20` are
eight-bit availability masks. Bit zero represents room 1. A set bit means
the room is available. Each room also has three seating limits in the
range 0 through 256, named for its layout and number, such as `rows_1`,
`tables_1` and `circle_1`. These 45 fields are the complete schema.

Layout numbers 0, 1 and 2 mean rows, tables and circle respectively.
For a party of 1 through 256 people the request code is
`256 * (21 * layout + session) + size - 1`. All codes from 0 through
16,127 are valid.

The first stage reads the session mask, then only the seating limits of
open rooms through the first fit. It returns zero for no offer, otherwise
`256 * room + spare_seats`. A successful offer has at most 255 spare
seats. The display shows the room number in the tens place and space
for additional groups of six in the units place, capped at two groups.
Zero still means no offer. For example, a party of 12 offered room 3
with 20 seats sees code 31. A party of 13 gets the same code.

## Calendar traffic

Both streams contain 32 frames with 140 to 190 requests each. A routine
week includes many repeated shortlists for 24 recurring club activities
alongside individual enquiries. Bookings and cancellations usually affect
one to three sessions. Some refreshes change no fields. A festival planner
instead revises many sessions and seating plans together. Most enquiries
then have independently chosen times, layouts and party sizes.

## Sharing work across party sizes

The specialist builds answers for ranges of sizes. A room of capacity C
can serve sizes 1 through C. Its display code changes only as the spare
seat count falls below 12 and then below 6. Three runs of bytes represent
that room's entire set of offers, including empty runs for small rooms.

Suppose an earlier group of rooms can serve the first L sizes. Its answers
are final for those sizes. For larger parties, use the later group's
answers starting at offset L. Combining the two byte strings in this way
works even if room capacities are out of order. The union of two prefixes
is again a prefix, so the same rule applies recursively.

For each layout, split the eight rooms into two groups of four. Build the
16 possible availability choices for each group by taking the first open
room and appending the uncovered part of the choice without that room.
The empty choice for rooms 5 through 8 supplies zeros for all 256 sizes.
Combining the two groups therefore gives exactly 256 answers per session
and layout. Joining the 63 pages in request-code order makes each reply
a byte lookup. Repeated and previously unseen requests follow the same
path and keep their original order.

The first frame builds six groups. A seating change invalidates the
affected four-room group and refreshes its layout's 21 pages. An
availability change alone refreshes three pages for that session. Joining
the pages copies 16,128 bytes on a frame with replacements. A frame with
no replacements reuses the preceding table. All storage is local to one
call.

A general runtime could use this shortcut for ordered fallback rules with
an explicit size threshold and a finite set of options. It could cache
the answer ranges for each group, track the fields used to construct
them and combine ranges as requests change. The prefix proof requires
every option that accepts a size to accept all smaller positive sizes.
Minimum group sizes or gaps in eligibility break that proof. Sparse use
of a much larger request space or frequent configuration changes can make
building and copying tables more work than evaluating each request.

Run `python3 -B check.py` to compare direct evaluation and complete
specialist replies. Checks include both seeds, a hand-calculated sequence,
all 256 availability masks, all party sizes, simultaneous substitutions,
empty changes, reordered initial fields and retained answers.
