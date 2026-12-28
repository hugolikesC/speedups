# Campground turnover dispatch

A campground dispatcher previews which eight facility jobs most need attention before the next arrivals. Jobs include preparing cabins, shelters and picnic tables. Each is evaluated as the next job its area could take. Selecting a ticket on this board does not consume staff time or change another ticket's estimate.

## Rules

There are six areas, numbered from zero in the order lake, pines, ridge, grove, creek and dunes. A ticket encodes `area * 100000 + due * 100 + duration`. The time until the facility is needed is 0 to 999 minutes and the job takes 1 to 99 minutes. Identical tickets at different positions represent separate jobs.

Each area has a staff count from 0 to 8 and a backlog from 0 to 1,440 staff-minutes. With staff present, the estimated wait is the backlog divided by headcount, rounded up. With nobody assigned, the relief team's arrival estimate of 0 to 240 minutes replaces that calculation. Backlog edits still take effect when the crew returns.

The raw score is wait plus duration minus time until due. On-time work has priority zero. Each started quarter hour of lateness adds one priority level up to six. Tickets are ordered by decreasing priority and then increasing position in the current board. For example, 14 and 15 minutes late tie. A change to 16 minutes moves a ticket to the next level.

## Two kinds of traffic

The ordinary stream holds one morning's ticket list fixed for 31 previews. The dispatcher tries moving each smaller team to the busy lakeside area, revises the relief estimate and backlog, and tries restoring local coverage. One new headcount or backlog applies to every ticket in the affected area. The adverse stream opens a new board on each of 28 days. Daily staffing, workloads, tickets and arrival order all vary. All data are synthetic.

## Specialist

Every frame applies its replacements before computing six waits. On a new board a single scan puts positions into priority buckets in arrival order. Eight entries at the highest level settle the answer immediately. If the same board returns with the same waits, the previous reply remains valid.

When the board repeats with changed waits, the specialist builds an index. Within each area it sorts tickets by their fixed margin, defined as time until due minus duration. Lateness exceeds a boundary exactly when the margin is strictly below the area's wait minus that boundary. Six binary searches per changed area cover the boundaries 75, 60, 45, 30, 15 and 0.

For each prefix of sorted margins the index needs only its eight earliest board positions. It saves a new tuple only when those positions change. If eight earlier tickets in the same area already have equal or smaller margins, all eight must rank ahead of this ticket at every possible wait. Rounding cannot reverse their order and their positions win ties.

For each boundary the specialist merges the retained positions in ascending order, skipping tickets already chosen at higher levels. Any omitted position has at least eight earlier qualifying positions in its area. Each of those ranks ahead at that boundary or has already won at a higher level. Zero-priority vacancies are filled from the earliest unused positions. Changes confined below the last winning level cannot affect the result, though the index still records them for later frames.

## Transfer and limits

A runtime could expose a fixed group and margin per item, one changing offset per group and the ordered boundaries of a monotone scoring rule. Then a shared change can update a few cutoffs without visiting every related item. A different position order requires rebuilding the index. Item-specific changes that break the shared offset also invalidate the argument.

Comparing boards by value may inspect every ticket. Index construction sorts each area and can store up to eight positions per ticket. A board used only twice may never recover that setup cost. The first scan avoids indexing one-off boards.

Run `python3 -B check.py` to check both seeds against fresh per-ticket scoring and stable sorting. The checks include a hand-worked board, edits while a team is absent, ties across the cutoff, reordered boards, duplicate tickets and the minimum and maximum board sizes.
