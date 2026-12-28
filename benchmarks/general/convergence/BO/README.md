# Pagination across facing pages

A reference manual uses two columns of 60 lines on each page. After laying out an edited fragment, the compositor needs to know where the following material starts. Each history begins at an independent saved cursor and returns its final cursor. The caller needs the side of the spread, column and fill level. Absolute page numbers and intermediate line breaks are outside this operation.

## Encoding and rules

Number the four columns from 0 through 3 in reading order, starting on the left page. A cursor is 61 times the column number plus the occupied line count from 0 through 60. A full column stays full until more content arrives or an explicit break advances the cursor. Moving past column 3 wraps to column 0 of the next spread.

| Event | Layout rule |
|---|---|
| 0 through 59 | A paragraph of one more line than the event number. |
| 60 through 119 | An indivisible block of the event number minus 59 lines. |
| 120 | Advance to the next column. |
| 121 | Advance to the first column of the next page. |
| 122 | Start a chapter at the top of the next right page. |

Place a fitting item in the current column. On overflow, move an indivisible block intact. For a paragraph, keep the longest first part that fits while leaving at least two lines on both sides of the break. Move the entire paragraph if no such split exists. Each item fits in one empty column.

For example, start at cursor 57 and apply events 3 and 119. The four-line paragraph splits two and two, leaving cursor 63. The 60-line block moves to the right page, filling its first column. The final answer is 182.

## Traffic and implementation

Each seed gives 112 distinct starting positions, including the first two and last two fill levels of every column. Forty short passages, 48 sections and 24 longer fragments appear in shuffled order. Body paragraphs alternate irregularly with checklist runs, boxed notes, diagrams and breaks. The first chapter may already be in progress. Subsequent chapters span 160 to 720 content and layout events before another opener.

The table has 123 events and 244 cursor states. The specialist searches each raw byte stream backward for the last chapter opener. From there the cursor is independent of all prior text. It takes the opener's successor from the supplied table and replays the remaining events in order. With no opener it replays the entire history. Ordinary page breaks still require the previous page side. In fact, swapping the initial page side swaps the final side for every stream without a chapter opener.

The reverse search, suffix copy and replay all occur within the call. Work is linear in the history length in the worst case. A copied suffix can require linear temporary space. The shortcut assumes the specified layout table and computes only the final cursor. It does not provide a page count or a rendered document.

Run `python3 -B check.py` with Python 3.10 or later. The checks replay both seeds, independently enumerate legal paragraph splits, verify every transition and cover empty input, saved answers and page boundaries.
