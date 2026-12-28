# Remaining work by factory station

A furniture factory sends its full dispatch queue to a planning screen.
Each work order occupies eight bytes. In order, the bytes give the remaining
work for cutting, routing, edge banding, drilling, sanding, finishing,
assembly and packing. Each unsigned byte counts five-minute blocks from
0 to 255. Zero covers both completed work and operations the order skips.
The screen shows total work per station. These loads do not predict elapsed
time when stations run in parallel.

## Snapshot and summary

The summary is a pair containing the byte count and an eight-element tuple
of station totals in blocks. An empty snapshot gives eight zeros. A partial
last order contributes exactly its available fields. Every byte value is
valid and no header, identifier or edit position is supplied.

`scan` sums every eighth byte starting at each station offset. For example,
the bytes 2, 1, 0, 0, 0, 0, 0, 1, 3 represent nine bytes with totals
(5, 1, 0, 0, 0, 0, 0, 1). The last byte adds 15 minutes of cutting.

If a split follows the first two bytes, the right piece starts at station
offset 2 in the combined queue. In general `merge` rotates the right totals
forward by the left byte count modulo eight, adds corresponding totals
and adds the lengths. This places each byte at its concatenated offset,
so either grouping of successive merges gives the same answer.

## Generated traffic

The screen starts empty. Each of three shifts begins with a schedule load,
then receives twelve snapshots with one to four updates each. The first
320 dispatch positions are active. Small updates report progress, revise
waiting estimates or append orders. The two later shift changes remove
closed orders and reorder the waiting backlog. Each seed starts with 3,000
to 3,299 orders drawn from four production routes.

## Manual implementation

`special()` starts empty. Its `apply(data)` method compares cached pages of
128 orders against the new bytes at the same positions. It rescans changed
pages and sums the page totals. A length change discards pages beyond the
common full-page extent and rebuilds any new tail. The page size is divisible
by eight, so page totals already use the correct station offsets.

Exact comparisons can read the whole queue. A front insertion or a large
reshuffle can invalidate nearly every page. Time is linear in the combined
old and new sizes in the worst case. Retained storage is linear in the
current snapshot, with no history of edits.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The checks cover both seeds, arbitrary byte splits, changes around page
boundaries, interleaved instances and saved results.
