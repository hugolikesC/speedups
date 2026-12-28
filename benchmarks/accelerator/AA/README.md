# Ranking overlapping home energy reports

A household energy dashboard highlights the eight entries furthest above their expected consumption for a 15-minute interval. Each panel shows individual circuits, every pair in that panel, and the panel total. Two panels can show the same subtotal in different places. A selection for the highlights links back to a particular place in the report, so both occurrences can win.

## Data and result

An item is a 12-bit selection mask. From the least significant bit, the circuits are heat, water, range, laundry, charger, tools, fridge, fans, office, media, lights and network. Each has two fields, its name followed by `_wh` for measured watt-hours and `_ref` for expected watt-hours. All 24 fields are present. Values are integers from 0 to 10000. A reading of −1 means unavailable.

Apply each frame's replacements before scoring its items. A selected circuit contributes measured minus expected watt-hours. An unavailable circuit is assumed to be on target and contributes zero without consulting its reference. The empty mask also scores zero. Add the signed contributions before rounding, so a shortfall can offset an excess in the same group.

The display clips negative totals to zero and rounds to the nearest 10 Wh, with half steps rounded up. This gives an integer count of hundredths of a kWh. A group with excesses of 14 and −5 Wh displays one unit. A separate entry with an excess of 5 Wh ties it. Rank by decreasing displayed value, then by increasing zero-based position within the frame.

## Traffic

The live report uses four overlapping saved panels. Most updates come from intermittent loads, with less frequent updates to background circuits and reference values. The panel selection rotates as the dashboard is browsed. The adverse stream models an archive review. Each new interval supplies a whole set of readings and references, and each view selects and orders its own groups. Repeated subtotals remain possible but their positions and dependencies change.

## Specialist

Split the circuits into two blocks of six. For each block build a table of 64 subset sums. Starting with the empty subset, append a copy of the existing sums with the next circuit contribution added. This preserves all subsets without the next bit and creates exactly the subsets with it. The low six bits and high six bits of any request therefore select two partial sums whose sum is the exact raw score.

The implementation includes the 5 Wh rounding offset in the low table alone. After combining the tables, integer division by ten and clipping produce the same display value as the second stage. A stable descending sort of positions preserves the original order of ties.

A block needs rebuilding only if its vector of signed contributions changes. A reference update while its meter is unavailable is saved for later, but leaves the current vector unchanged. When both vectors and the ordered requests stay equal, the previous immutable answer is valid. All state is local to one report stream.

This shortcut applies to other additive selections when a runtime knows the reducer and can group inputs by how often they change. The tables share partial work even between requests that have never appeared together. Table size doubles with each extra bit per block. Small request sets, frequent changes to both blocks and large sorts can outweigh the reuse. Independent rounding or clipping inside each block would break the argument.

## Checks

Run `check.py` without arguments. It compares complete rankings to fresh evaluation, checks raw and displayed scores against independently accumulated totals, and covers a hand-calculated example, all 4096 masks, repeated items at distinct positions, ties, missing readings and later corrections.
