# Place itinerary events on a quarter-hour grid

An itinerary viewer receives each event's elapsed milliseconds from the
start of a trip. Its timeline has one cell per 15 minutes, starting at
zero. An event at 899,999 milliseconds belongs in cell zero. At 900,000
milliseconds it belongs in cell one. The calculation uses elapsed time
throughout, so the grid continues across midnight.

Each input is a plain nonnegative integer through 10^12. The synthetic
inputs sample a two-week planning window at two-minute intervals. The
seed shifts the first sample by a quarter hour plus one millisecond per
seed step. Wrapping around the window preserves distinct offsets because
there are 10,080 two-minute intervals and at most 8,192 samples.

Integer division by 900,000 gives the cell containing the event. The
batch function passes the built-in floor division operation to `map`
with a repeating divisor. The input tuple determines how many results
are collected. This preserves order and duplicates without a Python
function call for each event or a separate array of divisors.

Work is linear in the number of events. The iterators take constant space
apart from the required result. Setting them up can cost more than a
simple loop for short lists. Every occurrence still pays for a division,
even if a long list contains only a handful of different offsets.
