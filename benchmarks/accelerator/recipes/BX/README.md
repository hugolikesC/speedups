# Picking animation render jobs to split

A studio coordinator wants to split the heaviest queued jobs across render
workers. After every batch of progress reports or new revisions, the board
shows the k jobs with the most tile samples left. This workload estimate
counts partial tiles as full tiles and treats all samples equally. Actual
shader and scene costs can vary.

## Queue format

The payload is `((k, initial), batches)`. The initial jobs occupy fixed
slots in order from zero. Each immutable job is a tuple of slot, revision,
frames remaining and render settings. A batch replaces whole jobs in any
order, at most once per slot. An empty batch reads the board. The number
of slots stays fixed and k is between one and the slot count.

Settings contain a pixel width, a pixel height and a tuple of passes.
Each pass specifies a resolution divisor and samples per tile. Dimensions,
divisors and sample counts are positive integers. Each pass rounds its
scaled dimensions up to whole pixels, then covers them with 64 by 64
tiles. For example, 65 by 64 pixels need two full-resolution tiles or one
half-resolution tile. Four samples per full tile and two per half tile
give ten tile samples per frame. With three frames left the score is 30.

## From settings to the board

The direct version recalculates edited rows and stably sorts the rows in
slot order by descending score. The integrated version maps jobs to work
per frame. Its key is the complete render settings tuple. Equal settings
always give equal work per frame, even for different revisions, slots or
remaining frame counts.

Each job multiplies its own remaining frame count by the mapped value.
These products initialize the rank index and supply its absolute score
replacements. The board reports tuples of slot, revision and remaining
tile samples. Smaller slots win ties. Identical jobs in two slots can both
win. A revision change with the same score still updates the displayed row.

Both streams start with 144 jobs and report eight winners after each of
18 batches. Local updates mostly advance existing jobs using eight shared
profiles. Turnover replaces many jobs with individually cropped layers.
Fresh crops leave fewer repeated keys, and broad updates can require a new
ranking. Hashing settings, constructing the index and assembling updates
can outweigh the short pass calculations and a built-in sort.
