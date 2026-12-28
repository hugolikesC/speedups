# First listings in a printed trade directory

A proofreader needs the first printed listing for each advertiser on a
correction ticket. An advertiser can appear under several subjects. A
secondary listing can precede the primary one in the finished book.
The first row locates the page and the position to inspect.

## Contract

Each row is a tuple of seven integers in reading order.

| Field | Meaning |
|---|---|
| Page | Page number starting at 1 |
| Column | 0 for left, 1 for right |
| Top | Offset in line units from the top of the column |
| Height | Listing height in line units |
| Advertiser | Booking number shared across subject listings |
| Subject | Section number starting at 1 |
| Tier | Listing package from 0 through 3 |

`project(row)` returns the booking number. For each requested number,
`special(rows, requests)` returns the first zero-based row index or -1
if absent. The result is a tuple in ticket order. For example, when the
booking numbers in print order are 42, 9, 8, 42 and 15, tickets for 15,
42, 70 and 42 yield indices 4, 0, -1 and 0.

## Generated editions

Each edition has 16 subjects with 16 primary advertisers each. Tiers 0,
1, 2 and 3 buy respectively 1, 2, 4 and 8 lines in each of 1, 2, 4 and
8 distinct subjects. Extra subjects are drawn without replacement.
Each subject starts in a new 32-line column. Larger listings come first,
then booking number breaks ties. A listing cannot split across columns.

* The ordinary edition has 10, 4, 1 and 1 primary bookings per subject
  across the four tiers. Its 480 rows serve 48 shuffled tickets, including
  45 active bookings and three withdrawals.
* The adverse edition has four bookings per tier per subject, producing
  960 rows. A late proof combines 24 withdrawals with the 24 single-subject
  advertisers in the last six sections. These tickets require late matches
  or a search for an absent number.

The seed changes booking assignments, cross-listings and ticket order.
The inputs contain the finished layout and booking numbers. No first
positions are stored in the layout.

## Baseline and checks

The baseline builds a dictionary on every call, retaining the first
index per booking number. With N rows, Q tickets and U distinct bookings,
expected work is O(N + Q) with O(U) extra dictionary space. It scans
the entire layout even for a short queue. Pagination and typesetting are
outside the lookup. Changes to the layout require a fresh lookup.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks validate both seeds, the column and tier rules, and full
ordered answers against a separate linear search.
