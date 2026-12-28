# Continuing a two-column catalog

A compositor has already wrapped product descriptions into lines. After
replaying a batch of layout events it needs the next free slot to place
the following section. Each history is independent. The answer for each
history is one integer, in input order.

A facing pair of pages has four columns of 56 lines, filled top to bottom
and then left to right. Slots 0 through 111 are on the left page, 112
through 223 on the right. The next slot after 223 is 0 on the next spread.
The state stores the position within a spread. It cannot recover the
absolute page number.

| Code | Layout event |
|---|---|
| 0 | Start at the top of a column |
| 1, 2, 3 | Flow that many body lines, crossing boundaries if needed |
| 4 | Start at the top of a page |
| 5 | Start at the top of a spread |
| 6 | Keep a heading and its first line together, consuming two lines |

Alignment uses the current slot if it already meets the requirement.
A heading skips the last slot of a column when only one line remains.
For example, from slot 53 the events 2, 6, 1, 4, 3 visit slots 55, 58,
59, 112 and 115. The result is 115.

## Inputs and implementation

Each generated batch has 40 histories starting at independently chosen
slots. A history contains 30 to 49 sections. Each section starts inline
or aligns to a column, page or spread with respective probabilities
16/24, 4/24, 3/24 and 1/24. A heading precedes 27 to 52 runs of body text.
Run lengths of one, two and three lines have probabilities 60%, 30% and
10%. These are synthetic layout choices.

The specialist accepts any valid event sequence for this table. It finds
the last spread alignment in the supplied bytes because that event sends
every position to slot 0. Column and page alignments retain some state.
The specialist extracts the remaining control codes in order and locates
them with a forward cursor. Between controls it sums the body codes and
reduces the advance modulo 224. It applies each control through the table.
If controls occupy at least one eighth of the remaining events, it uses
direct replay of that suffix. This threshold is a heuristic.

Work is linear in the input size in the worst case. Filtering, slicing
and summation all carry costs. Temporary storage is linear in the longest
remaining history, plus one answer per history. The shortcut depends on
fixed line heights, the additive body codes and the spread alignment rule.

Run `python3 -B check.py` here for independent transition checks and
comparisons against chronological replay on both seeds and edge cases.
