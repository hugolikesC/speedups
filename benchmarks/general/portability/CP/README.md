# Live quotes for a roll of printed labels

A buyer configures a run of 1,000 labels. After each edit the form needs
the first approved quote for those exact options. A missing quote sends
the design for a custom estimate. All prices and press rules are synthetic.

## Data and selection

Each immutable row contains eight integers in order.

| Position | Meaning |
| --- | --- |
| 0, 1 | Width and height in millimetres, each from 1 to 999. Orientation matters. |
| 2 | Stock, with 1 for paper, 2 for white film and 3 for clear film |
| 3 | Number of inks, either 1, 2 or 4 |
| 4 | Finish, with 0 for none, 1 for gloss and 2 for matte |
| 5 | Press number |
| 6 | Days until dispatch |
| 7 | Price in cents for the run |

The input already lists quotes by earliest dispatch, then lowest price,
then press number. `project(row)` encodes width and height as three decimal
digits each followed by one digit each for stock, inks and finish. The
result is an integer, so leading zeros drop out. For example, 30 by 40 mm
on paper with two inks and no finish gives 30040120. A request returns the
first matching zero-based row index or −1. Repeated requests keep their order.

## Sessions

`cases(seed)` generates a single rate sheet for both sessions using a local
random stream for press backlogs, quote details and option choices. Widths
range from 30 to 100 mm in 10 mm steps. Heights are 20, 30 and 40 mm. One
press handles all 648 combinations. A second offers 96 alternative quotes
for widths up to 60 mm, excluding clear film, four inks and matte finish.

Each session contains 33 previews. In the ordinary session the buyer changes
one menu at a time, tries one custom width and undoes that edit. In the
adverse session the buyer drags the width control in 1 mm steps. Only four
positions land on standard cuts.

## Baseline and checks

`special(rows, requests)` builds a dictionary from each five-field option
tuple to its first row index. It decodes each requested integer by decimal
place and looks up the resulting tuple. For N quotes and Q requests, expected
work is O(N + Q) with bounded keys and ordinary hashing. Storage beyond the
answer is proportional to the number of distinct designs. Every call builds
its own index. A different quantity or a changed rate sheet requires a fresh
input. The preview does not reserve capacity or estimate custom cuts.

Run `python3 -B check.py` here with Python 3.10 or later. The checks compare
both seeds against a linear search and cover duplicate quotes, reversed
dimensions, missing options, order and exact integer types.
