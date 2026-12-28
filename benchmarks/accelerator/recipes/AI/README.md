# Proofing model railway departure cards

A club prints a card for each departure. Each timetable revision supplies
complete station sheets in print order. The operator wants to proof the
three cards that need the smallest type. Ties follow sheet order and then
line order. Identical destinations still occupy separate positions.

A departure line looks like `DEP 08:20  WIND MILL  P2A`. The time occupies
a separate column. Two spaces separate each field. The search captures an
uppercase destination with single spaces between words and a platform
number from 1 to 4 with an optional A or B. It skips headings and other
lines. Sheets use line feeds and each revision must contain at least three
matching lines in total.

The card has a 180-point window for the destination, two spaces, P and the
platform code. In the club's simplified typeface, advances are measured in
tenths of an em. Spaces, I and 1 take three units each, M and W take eight,
and other characters take six. The largest whole point size that fits is
1800 divided by the total units, rounded down. Labels must fit at one point
or larger. For example, `WIND MILL  P2A` takes 73 units and fits at 24 points.

Each reply gives the three selected cards in order. Each card contains the
zero-based sheet index, half-open character span of the full line, line
text and point size. The span lets the editor highlight the current entry
even when an earlier edit moved it.

The direct path streams regular expression matches into a three-entry
heap. The integrated path searches complete sheets and sends the captured
pairs to `map` for measurement. When two different labels have the same
width, `then` can reuse the conversion to point size. Negating the point
size lets `top(3)` select the smallest sizes.
The returned positions index this revision's matches. Only those three
sizes are recomputed for display.

Local edits replace a departure or reassign a platform on one sheet.
Unchanged sheets can reuse searches, and a time change preserves the
measurement key. Turnover replaces the timetable for every station. Even
then some destination and platform pairs recur. With cheap measurements,
materializing every match, maintaining caches and rebuilding the ordered
list can outweigh those savings.
