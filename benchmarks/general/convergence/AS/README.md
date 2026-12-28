# Continuing a two-column document

After laying out a fragment, a compositor needs to know which column is
active and how much of it is occupied before appending the next fragment.
Each history is independent. The result is a tuple of final cursor codes
in input order, including the starting cursor for an empty fragment.

## Format

Each page has two columns of 56 lines. States 0 through 56 give the number
of occupied lines in the left column. Add 57 for the right column. A full
column stays current until another block arrives or a break is requested.

| Event | Layout operation |
| --- | --- |
| 0 | Append one wrapped body line |
| 1 | Keep the first two lines of a paragraph together |
| 2 | Keep a two-line heading and two lines of copy together |
| 3 | Place a six-line table |
| 4 | Place a twelve-line figure |
| 5 | Begin the next column |
| 6 | Begin the next page in the left column |

Events 1 through 4 include one blank line above the block when the column
already contains text. If the block and gap do not fit, place the entire
block at the top of the next column without the gap. The column after a
right column is the left column on the next page. Explicit breaks always
advance, even from an empty column.

For example, start with 53 lines used on the left. A paragraph opener
fills that column exactly. A body line then occupies the first line on the
right. The events 1 and 0 therefore take state 53 to state 58.

## Inputs and evaluation

The generator builds a seven-row transition table with 114 entries per
row and shuffles 64 independent fragments into a single batch. There are
48 short inserts of 0 to 15 events, 13 section drafts of 64 to 543 events,
and three long flows of 11,520 to 19,519 events. Two long flows allow
chapter breaks and one runs continuously across pages. The starting
distribution gives 50 percent probability to an empty left column, 20
percent to an empty right column and the rest to occupied columns.
Ordinary sections mix headings, wrapped paragraphs, tables and figures.
The generator may cut a fragment between any two events.

The specialist searches each byte string backwards for the last explicit
page break. All preceding layouts reach state zero at that event. A column
break alone still depends on which column was active. The specialist
replays the remaining events with the supplied table. Without a page break
it replays the whole history from its original state. Search, optional
suffix copying and replay are linear in the worst case. Temporary storage
can include one copied suffix in addition to the answers.

This model assumes text has already been wrapped to a fixed column width.
It does not retain page numbers, balance the final spread or move earlier
blocks after seeing later text. Counting pages would require preserving
information from before the last break.

Run `python3 -B check.py` from this directory on Python 3.10 or newer.
The checks include independent pagination by remaining space, chronological
table replay and every single event and event pair from every state.
