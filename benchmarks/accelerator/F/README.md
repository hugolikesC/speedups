# Photo catalogue shortlist

A contact sheet recommends eight positions after each change to the filters
or the sheet. The ordinary stream keeps most positions stable while the
editor changes preferences, scrolls, inserts images or moves a selection.
The adverse stream switches presets and assembles new sheets from mixed
albums. All metadata is synthetic. Pinned copies can appear twice.

## Ranking rules

Each item packs three integers. Bits 0 through 19 indicate membership in
the tags listed in `TAGS`, in order from the least significant bit. Bits
20 through 26 hold quality from 0 to 99. The remaining 36 bits hold a
catalogue number that does not influence priority.

Apply replacements before ranking. The `min_stars` field ranges from one
to five. Every 20 quality points form a grade, starting with one star for
0 through 19. A grade below the minimum rejects the photo before checking
tags. Each tag can block (−1), remain neutral (0) or feature (+1). Any
matching block wins. Otherwise, one or more featured tags add 100 points
once. A rejected photo scores −1.

The second stage adds one to the score divided by 20 with floor rounding.
This gives priority zero for rejected positions, one to five for ordinary
positions and six to ten for featured positions. Return the eight highest
priorities, breaking ties by earlier position on the current sheet.

## Specialist

Compile tag settings into two 20-bit masks. For each changed layout, group
positions by grade in input order. Reuse those groups on exact layout
equality. Scan eligible grades high to low, testing the blocked mask first.
Featured positions encountered in this order are already ranked. The first
eight finish the search. Keep at most eight ordinary positions in reserve
to fill any remaining places. With no featured filters, ordinary positions
can fill the shortlist immediately.

If fewer than eight positions qualify, all remaining positions tie at zero.
The earliest missing positions among the first eight suffice. This handles
duplicate photos without treating their catalogue numbers as tie breakers.
A reorder can require a full layout rebuild. Rare features can force a scan
of every eligible grade.

## A reserve for a general ranking stage

The independent check also tests a shortcut that needs no knowledge of
the tag rules. Start with up to twice the requested number of leaders.
Use `(priority, -position)` with larger keys first. The weakest retained
key becomes the initial cutoff. All omitted keys must be strictly below it.

In `check.py`, `advance_reserve` accepts current priorities and an iterable
covering every new or changed position, including changes caused by shifts.
Drop deleted positions. Combine survivors with the supplied positions and
keep keys at or above the cutoff. Unchanged outsiders still fall below it.
If enough keys survive, the top eight are exact. On trimming the reserve,
raise the cutoff to its new weakest retained key. Otherwise keep the old
cutoff unless too few survive, in which case rebuild from all keys.

Run `python3 -B check.py` on Python 3.10 or later. The check compares both
methods with fresh full sorting, verifies the cutoff after every frame
and includes eight hand-calculated answers.

| Stream | Seed | Frames | Positions | Layout builds | Reserve rebuilds | Candidate keys |
| --- | --- | --- | --- | --- | --- | --- |
| Ordinary | 1 | 28 | 5,332 | 8 | 1 | 1,605 |
| Ordinary | 2 | 28 | 5,332 | 8 | 3 | 2,005 |
| Adverse | 1 | 24 | 5,261 | 24 | 6 | 3,776 |
| Adverse | 2 | 24 | 5,220 | 24 | 6 | 3,758 |

Builds and rebuilds include initialization. Candidate keys count the union
of surviving reserve positions and changed positions, plus the entire sheet
on any rebuild. The check discovers changes by comparing every final score.
A runtime could supply an exact update list from dependency tracking. These
counts omit that discovery, scoring, sorting and storage costs. Broad changes
can make a full ranking preferable.
