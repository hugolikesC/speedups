# Replaying a tabletop tile game

A scorekeeper reviews a completed game and previews how changing a play
would affect the standings. The display shows every seat's points after
each turn. It also pins the final scores and, during review, the selected
turn. A shared lead counts as a tie. The display needs all scores in
request order, including repeated cells. It does not break ties or sort
the seats.

## Rules and inputs

There are two to seven seats, lettered from A, and one to sixteen turns,
numbered from zero. Every turn has a banner color from 1 through 4 and
one entry per seat. For example, `T2` holds the third banner and `B2`
holds the second seat's tile for that turn. A tile is a color or zero
for a pass. A sheet has every field in this rectangle. A frame replaces
the listed fields together before reading any results.

A play earns one token, one extra for matching the banner, and one extra
for repeating the preceding turn's color. A pass earns nothing and
breaks the repeat. Only played tiles need a banner lookup. Every three
tokens give one point, with unspent tokens carried forward. An item
encodes 16 times the zero-based seat number plus the requested turn.

For banners 1, 2, 1, a seat playing 1, 1, pass earns 2, 2, 0 tokens.
Its final four tokens give one point. Replacing the pass with 1 earns
three more tokens and lifts the score to two. Against a seat playing
2, 2, 1 that single edit creates a tie.

## Two uses of the same sheet

The ordinary stream selects each of sixteen turns in a six-seat game,
previews a single tile or banner change, then restores the original. A
new selection changes the requested cells without editing the sheet.
Each of the 48 frames has 108 positions. The adverse stream loads 40
independently played games into the same display. Each has 12 to 16
played turns. Unplayed slots contain passes. Most fields change between
games, leaving fewer previous calculations valid.

## Sharing the work

The specialist builds seat columns and a field lookup in the call. It
keeps raw token totals at each turn boundary alongside the displayed
points. Both fit in bytes because even sixteen consecutive banner
matches earn at most 47 tokens. A first frame or a batch replacing at
least half the fields gets a complete pass through the sheet.

For a smaller batch, each edited tile marks its seat. A banner edit
marks only seats matching the old or new banner. If a tile changes in
the same batch, its own mark already covers that turn in either edit
order. After installing all changes, the calculation starts at the
earliest mark in each affected seat. It can stop when the raw total
agrees with its old value at a turn strictly past the last mark. The
previous tile then also agrees, and the remaining inputs have the same
effects as before.

Equal displayed points alone cannot justify stopping. Two token totals
in the same group of three can reach the next point on different turns.
Even equal token totals at the edited turn can hide a color change that
affects the next repeat. The previous immutable reply is reusable when
the requested items and all displayed values stay unchanged. Otherwise
an ordered gather returns every requested position.

Fresh evaluation visits 46,224 tile positions in the ordinary stream.
The shared calculation visits at most 96 positions initially and 1,632
more if both edits at every turn require all six remaining seat histories.
These bounds exclude setup, checking banner dependencies and assembling
the 5,184 requested values. Short or sparse views can make maintaining
the entire sheet unnecessary.

A general runtime can track field reads and propagate changes only when
the transformed output differs. It must still update dependencies even
when a displayed value stays tied. Sharing overlapping histories also
requires a known transition rule and a complete description of the state
carried between turns.

Run `python3 -B check.py` for both seeds, the worked example, simultaneous
edits in both orders, hidden state changes and the maximum sheet size.
