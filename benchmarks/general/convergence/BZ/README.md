# Duplex parts catalog pagination

A print job appends groups of parts to a partially filled catalog. Each
face of a sheet has 48 printable lines after fixed headers and footers.
To continue with the correct binding margin, the compositor needs the
next free line and whether it falls on the front or back.

States 0 through 47 are front positions and 48 through 95 are back
positions. The line number on a face starts at zero. Filling the last
line advances immediately to the next face. The back wraps to the front
of the next sheet. Each history starts independently and returns a
single final position. The output tuple preserves history order.

| Event | Layout rule |
|---|---|
| 0 | Place a single detail row. |
| 1, 2, 3 | Place an indivisible block of two, three or four lines respectively. |
| 4 | Keep a group title, column headings and first entry together on three lines. Precede them with a blank line away from the top margin. |
| 5 | Start on a fresh face. At the top margin stay there. |

A block that cannot fit moves to the next face. A heading moved this
way loses its preceding blank line. For example, starting at 46, events
(0, 1, 0) leave the cursor at 47, then 50, then 51. The two-line block
would have split, so it begins at the top of the back. Even a page
break depends on the current position. No event resets all states to
one position.

## Histories and manual method

Each case contains 32 to 36 histories with 9 to 13 groups apiece. A
heading introduces 116 to 275 single-line entries. One to four notes
occupy two to four lines each. A two-line subtotal closes the group.
Some groups start on a fresh face.

A single-line row advances the cursor by one modulo 96. The manual
method filters out those rows using a byte translation. The remaining
events identify the next blocks in order. At a run of detail rows,
search forward for the next block code and advance by the intervening
length. Apply the supplied table at each block. Trailing rows advance
by the remaining length. If at least a quarter of the events are blocks,
walk the table directly after filtering.

Filtering and searching still read the input. Search intervals do not
overlap. Work is linear in event count plus history count, with temporary
storage proportional to the longest history and one output per history.
The shortcut depends on the uniform line advance. This model omits sheet
counts, variable line heights and reflow of text inside blocks.

Run `python3 -B check.py` with Python 3.10 or later. Checks compare both
seeds to a direct table walk and a separate layout model that counts
whole faces. They include all single transitions, empty inputs, both
sides of the density cutoff, maximum-length streams and retained answers.
