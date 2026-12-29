# ISO workweek labels for equipment orders

A maintenance planner groups equipment orders by the week in which work
is due. Each input is a decimal Unix timestamp in ASCII bytes. The
planner uses whole seconds in UTC, with no leap-second adjustment or
local time conversion. Supported dates run from 1 January 1970 through
31 December 9999.

The first stage divides the timestamp by 86,400 to get a day number.
The second converts the day to a Gregorian date and formats its ISO week
year and week number. ISO weeks start on Monday and belong to the year
of their Thursday. For example, `b"1609459200"` is the start of 1 January
2021, day 18628. Its Thursday was 31 December 2020, so the label is
`2020-W53`. The label changes to `2021-W01` on Monday, 4 January.

## Sharing work

Two orders due seconds apart can share a day number. A general two-stage
mapper can reuse the calendar conversion and formatting for repeated
day numbers.

The handwritten version goes further. The Unix epoch was a Thursday.
Adding three days before dividing by the number of seconds in a week
places every boundary at Monday midnight. Week zero contains day zero,
so week number w in this continuous count has its Thursday on day 7w.
Using that day for the calendar conversion gives the same label as any
other day in the week, including across a year boundary.

Each call starts with an empty dictionary. It computes a label once per
encountered week and appends a result for every input position. The
method works in any order and needs one lookup per timestamp plus space
for the distinct weeks and the output. If every order falls in a
different week, the dictionary adds work without saving conversions.
A very short batch may also favor direct evaluation.

## Synthetic orders and checks

The seed selects a starting day and a shift offset. Order i uses the
starting day plus the remainder of i divided by k. Its time of day
advances by three seconds per order modulo one day. This repeats only
after 28,800 positions, so all timestamps in a batch of at most 8192
are distinct. The day still depends only on the seed and remainder.
The first k positions cover every remainder once, giving exactly k
distinct days in each nonempty batch.

Run `python3 -B -bb check.py` to check the generator, explicit labels,
permutations, repetitions and mixed batches. The independent calculation
counts Thursdays from the start of their calendar year. Boundary cases
cover both ends of each day around New Year over a 400-year cycle.
