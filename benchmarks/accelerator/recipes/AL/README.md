# Proofreading model railway departure signs

Before a running session, a club checks which departure signs need the
most scrolling on its 128-column display. After each edit the proofreader
gets four pairs of timetable position and complete sign text. Positions
start at zero. Longer scrolls come first and ties favor earlier positions,
including when two signs are identical. If fewer than four signs scroll,
the earliest fitting signs fill the remaining places.

For example, `08:02 CEDAR PARK VIA FOREST BRIDGE P1` occupies 194 dots.
The first 128 dots are visible. Revealing the remaining 66 takes nine
moves of eight dots each. The model font advances three dots for a space,
I or colon, seven for M or W and six otherwise. These advances include
one blank column, which is removed after the last character.

## Editing a session

The setup contains full station names, platform labels, route patterns
and at least four departures. Captions are uppercase ASCII bytes. A route
holds a destination station index and an optional via station index.
A departure holds minutes since midnight in the range 0 through 1439,
a route index and a platform index. All indices start at zero.

Each frame replaces selected station abbreviations, platform labels,
route patterns and timetable records, in that order. A station starts
with its full name and a replacement of `None` restores it. Edits use
existing indices, at most once per collection in a frame. All changes
take effect before the entire timetable is previewed.

## How the operations fit together

The direct version builds each route caption once per frame, formats the
departures and sorts positions by scroll count. The integrated version
asks one nested query per departure. Each asks its current route for a
caption. The route asks for the destination label and, if needed, a via
label. A station reads its abbreviation and falls back to the full name.
A route change can switch the relevant station even when two stations
have the same caption.

The returned signs feed `map` to measure widths, `then` to convert dots
to scroll moves and `top(4)` to select positions. The final reply takes
the text at those positions from the same query result. A shared route
can serve many departures, unchanged signs can keep their widths, and
different signs of equal width need the same scroll calculation.

Both sessions contain 20 previews of 96 departures. Local edits change
one record at a time. Turnover compares replacement timetables for
different operating sessions, with new routes and platform assignments.
When most signs change, tracking dependencies, comparing inputs and
maintaining the ranking can outweigh the short formatting and sorting
steps. The checks include equal captions with changing dependencies,
abbreviation removal, duplicate signs and tied positions.
