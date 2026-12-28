# Planning print runs on a sheet press

A print desk receives tickets for notices, duplex handouts and folded
programs. Each ticket names a press sheet, its unusable margins and the
finished page size. The desk needs a cut plan and a sheet count before
accepting the job. A ticket that cannot fit goes back for reassignment.

Use Python 3.10 or later with the standard library. Run
`python3 -B check.py` for the two generated streams at seeds 1 and 2,
worked tickets and independent placement checks.

## Ticket format

`cases(seed)` returns `ordinary` and `adverse` in that order. Each value
is a pair of a tuple of tickets and an empty request tuple. The fields
below are plain signed 31-bit integers. All distances are whole millimetres.

| Positions | Meaning |
| --- | --- |
| 0, 1 | Positive sheet width and height |
| 2, 3 | Nonnegative margins on each side and each end, leaving positive usable dimensions |
| 4, 5 | Positive finished page width and height |
| 6, 7 | Nonnegative bleed on each outer edge and gap between adjacent bleed boxes |
| 8 | 1 permits rotating all pieces by a quarter turn, 0 locks their orientation |
| 9 | 0 for single-sided sheets, 1 for duplex sheets, 2 for duplex folded spreads |
| 10, 11 | Positive logical page count per copy and positive number of copies |

Each piece is one loose leaf or one unfolded spread. A spread is twice
the finished page width with no bleed at the fold. For each permitted
orientation, fit a uniform grid inside the margins. Adding one gap to
both the usable span and the bleed box dimension before floor division
accounts for gaps only between pieces. Choose the grid fitting more copies, keeping
the original orientation on a tie.

`compute(row)` returns six integers in order.

1. Pieces across the sheet
2. Pieces down the sheet
3. Rotation flag, 1 for a quarter turn
4. Blank page positions per completed copy
5. Total press sheets required
6. Unused piece slots across all press sheets

Six zeros signal reassignment. Each grid slot holds one copy of the same
piece. The press repeats this layout for successive pieces. A loose leaf
holds one or two logical pages and a folded spread holds four. Round the
page count up to complete pieces, then round the copy quantity up to full
grids. Empty slots in the last grid are separate from blank pages inside
each copy.

For example, a 320 by 450 sheet with side margins of 5 and end margins
of 8 has a usable area of 310 by 434. Folded 148 by 210 pages with bleed
of 3 need a 302 by 216 box. With a gap of 2 and rotation locked, two
boxes fit vertically. Five copies of a nine-page program require three
spreads each and three grids of copies. The answer is
`(1, 2, 0, 3, 9, 3)`.

## Traffic and comparison

The ordinary stream covers twelve days with 16 to 24 routine tickets per
day on standard formats. The adverse stream keeps those tickets in order
and adds 88 to 142 custom tickets after each of the last two daily queues.
These jobs vary trim dimensions, paper, margins, bleed, finishing and
quantities. The local seeded generator supplies all records.

`special(rows, requests)` builds a dictionary of cut plans from the first
ten fields as the tickets arrive. It calculates padding, sheet count and
empty slots separately for every ticket. Setup and storage for distinct
formats belong to that call. Custom tickets can require a new plan almost
every time. The checker also places pieces one by one along each axis
and compares complete ordered answers and types.

This model assumes uniform cuts and independent jobs. It excludes mixed
orientations, sharing sheets across jobs, spoilage, binding thickness and
press-specific finishing constraints beyond the ticket margins and flags.
