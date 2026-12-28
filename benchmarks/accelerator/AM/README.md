# Print farm pickup board

A dispatch board previews the eight bundles that could finish soonest
if sent next to their assigned presses. Each estimate includes the
committed queue and any paper change. The estimates are independent.
Previewing a bundle neither reserves the press nor changes its cassette.

## Tickets and forecasts

Six presses A through F each have five integer readings. For press A,
`A_ready` is the committed delay in seconds, `A_stock` the loaded stock
number from 0 to 3, and `A_swap` the seconds needed to swap cassettes.
The two positive rates `A_single` and `A_duplex` are finished sheets per
minute for the respective modes. The other presses follow the same
convention. The board expects all 30 readings. Delays are nonnegative
and forecasts in seconds must be less than 2 to the power of 63.

A ticket is a recipe number from 0 through 191. Each press has 32
consecutive codes. Within that range, each stock has eight codes, four
for single-sided printing followed by four for duplex. Each group of
four represents 25, 50, 100 or 250 sheets in that order. For example,
code 12 selects press A, stock 1, duplex and 25 sheets.

Each frame replaces the supplied readings before forecasting. Add a
swap only for a mismatch. Divide 60 times the sheet count by the selected
rate, rounding up to whole seconds, then add the delays. Round the
total up to minutes. The screen shows minutes 1 through 120 and a single
later category numbered 121. Negating the category puts earlier times
first under descending ranking. Ties use the lower current queue
position. Identical bundles at different positions remain separate.

The ordinary queue receives local press updates, new orders, departures
at the front and moves of rush bundles. Some polls bring no changes.
At a shift change the planner instead compares alternative allocations
of the same bulk orders. These plans change the press assignments,
order sequence, release delays and cassette choices together.

## Reusing the work

The specialist keeps a byte lookup table for the duration of one job.
A changed press rebuilds only its own 32 entries. The four stocks have
just two possible setup costs, loaded or swapped. For each setup, eight
mode and quantity combinations suffice. The swapped values apply to
all three unloaded stocks. Printing durations can also be shared across
presses with the same rate. This gives 16 minute calculations per press
rebuild, including presses first initialized on the opening frame.

Translating the ticket bytes through this table gives one category per
position. To rank them, visit distinct minutes in ascending order and
find occurrences from left to right until eight positions are collected.

The previous eighth-place forecast provides a cutoff. Preserve every minute
at least as early as that cutoff and replace all later minutes by one
sentinel. Strip only trailing sentinels. If the resulting bytes agree
with the previous view, the positions and categories of all contenders
are identical. There are at least eight of them. Later jobs cannot win,
so the saved tuple is exact even if the queue length changed. Keeping
interior sentinels preserves offsets. Keeping every tie at the cutoff
protects the position rule.

A general runtime could use the same test for a pure score and a fixed
top count. Retain the positions and transformed scores of all items
meeting the previous cutoff. A finite recipe domain also allows a dense
lookup table whose entries are invalidated by affected settings.

## Checks and limits

Run `check.py` without arguments. It verifies each score, conditional
field reads, rounding, ordering, complete saved replies and input bounds.
The hand example includes a cassette change and a tie across the cutoff.
Other checks exercise all recipes, an eight-entry queue and late jobs.

| Stream | Tickets | Press rebuilds including setup | Later frames satisfying the shortcut |
| --- | ---: | ---: | ---: |
| Ordinary 1 | 5,545 | 31 | 17 of 31 |
| Ordinary 2 | 5,123 | 30 | 26 of 31 |
| Shift change 1 | 5,760 | 192 | 0 of 31 |
| Shift change 2 | 5,248 | 192 | 0 of 31 |

The counts include unchanged polls. A changed order can require reading
and translating the entire queue. The cutoff test also scans bytes and
can fail even if the final positions happen to agree. A wider recipe
domain would increase table construction costs, and the two setup cases
rely on every unloaded stock taking the same swap time at a given press.
