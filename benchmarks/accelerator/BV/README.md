# Paper packs for book collections

A publisher orders one copy of each volume per complete set. An editor
can change the order for a whole series or adjust the paper allowance
on a press. The planning sheet shows how many 500-sheet packs to order
for each volume, in worksheet order. Each volume is quoted separately.
The model excludes covers and sharing leftover sheets between volumes.

## Calculation

An item is `10000 * series + pages`, with both numbers from 1 to 9,999.
A series has one `run_N` field, where N is its decimal number without
leading zeros. Multiple titles can have the same pagination. All their
positions remain in the answer.

Apply every field replacement before quoting the current list. A run of
zero means the series is on hold and needs no paper. A positive run below
`offset_at` uses the digital press. A run at or above it uses offset.
Both press profiles have three fields beginning with `digital_` or
`offset_`.

| Suffix | Meaning | Range |
| --- | --- | --- |
| `pages` | Interior pages printed per sheet, both sides combined | 1–256 |
| `setup` | Extra sheets for setting up each printing form | 0–100,000 |
| `bp` | Additional copies allowed for spoilage, in basis points | 0–10,000 |

Runs range from 0 to 1,000,000 sets and the crossover from 1 to 1,000,000.
Divide the page count by the press capacity and round up to get the
number of forms. Each form requires one sheet per copy, plus the
percentage allowance rounded up to a whole sheet, plus setup sheets.
The score is the total sheets. The second stage divides by 500 and
rounds up to whole packs.

For example, a 112-page book at 16 pages per sheet needs seven forms.
At 1,200 copies, 180 basis points and 55 setup sheets, each form needs
1,277 sheets. The total is 8,939 sheets, or 18 packs. One more set raises
the total to 8,946 sheets. The order still calls for 18 packs.

## Two planning sessions

Each session has 32 frames and ten series of 12 to 17 books. The ordinary
session follows confirmed orders, small press adjustments, one release
from hold and two pagination corrections. One shared press edit can
affect several series. The adverse session compares competing bids and
draft layouts. Run sizes cluster near the crossover. Each bid updates
the crossover, offset setup and one quantity, with revised pagination
throughout the list.

## Reuse and limits

The specialist calculates pages and required sheets per form once per
series. On a new list it makes a direct pass and remembers the exact
parameters. Only a repeated list with edits needs an index of positions
by series. Local order edits then revisit only the named series. A shared
press edit rechecks the effective parameters for every visible series.

For fixed pagination and press capacity, let f be the positive number
of forms, u the sheets per form and q the displayed packs. The result
remains q exactly when `500 * (q - 1) < f * u <= 500 * q`. Intersecting
these integer ranges over the series gives a safe range for u. A change
inside it preserves every displayed value. Changing the page capacity
requires rechecking the group. The specialist copies the previous reply
only when a displayed value changes.

A general runtime could share one calculation of the press parameters
among dependent titles. If the rounding rule supplies exact input bounds,
the runtime could check their intersection before notifying each title.
For an arbitrary transformation, equal samples alone cannot establish
such a range. List comparisons, position indexing and computing bounds
also cost work. Changing lists can defeat reuse, and a long volume can
narrow a series' range to one value.

Run `python3 -B check.py` to compare both seeds against fresh calculations.
Checks include an example worked by hand, exact field reads, simultaneous
edits, changes of press, repeated and reordered items, empty edits,
integer limits, shorter sessions and retained replies.
