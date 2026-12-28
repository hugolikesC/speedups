# Caching ordered scans by source position and incoming state

Inserting a character at the start of a document shifts every later position. A piece table represents the edited text as an ordered list of spans in immutable buffers. Each span keeps its original source coordinates even if it moves, appears twice or follows a different neighbor.

Suppose a line counter treats a carriage return followed by a line feed as one break. It counts the carriage return immediately. If a page starts with a line feed, the counter needs to know whether a carriage return preceded it. Insert a letter between the two characters and the line feed now counts as a second break. A count cached by page alone would miss it.

## What makes a hit valid

Give each buffer a unique label and divide it into pages of 64 items at fixed source offsets. These coordinates let the cache look up pages without copying or hashing their contents. A record stores the state entering a page, the state leaving it and the page’s contribution. For the line counter, the state is one bit. When the label, page offset and incoming state match, a deterministic scan must give the same result. On a state mismatch, scan the page and replace its record. Reuse can resume at the next matching page.

The scanner must give the same result when split at any boundary. Pass the outgoing state to the next fragment and combine contributions in order using an associative operation with an identity for empty spans. Every occurrence contributes. A plotter rotates each relative move by the heading so far. Facing east, it moves north if it turns left before advancing. If it advances first, it moves east.

Reuse requires fixed scan rules, immutable results and exact state comparison. Any dependence on absolute document position must enter the state. The design assumes the spans already exist. Finding shared text in separate snapshots would add work.

## Warm-up and replacement

The cache assigns buffers to four slots in a cycle. Each slot tracks one candidate interval and one active window. A first visit records the interval of complete pages and scans directly. A second overlapping visit to the same source can admit up to 32 pages of the intersection. Filling the window costs a scan of each page. A window with a recent hit gets one extra chance before eviction. The scanner reads any uncovered portions directly.

The cache holds up to 128 page records plus interval metadata. It stores labels without retaining buffers, provided states and contributions are bounded and contain no buffer references. If a scan probes at least two populated pages and misses them all, the next three overlaps bypass that window. This policy can skip useful hits.

## Work observed

In `experiment.py`, each edited stream contained 24 requests covering 62 spans. The direct baseline scanned each span once. All answers matched. The line counter visited 6,108 items with caching versus 50,076 directly. The plotter visited 6,103 versus 50,071.

An inventory scan carried stock between pages and summed unfilled demand. It visited 7,649 items versus 50,081 directly. The 663 hits in 719 probes avoided 42,432 item visits. Caching required 56 writes. Scan calls rose from 62 to 120 and joins from 62 to 783. The saved work must cover those costs and the interval checks.

Changing the starting stock on each of 24 requests produced zero hits in 224 probes. Both methods visited 49,152 items. The cached version made 241 scan calls versus 24 directly. Identical input pages alone cannot guarantee reuse.

## A static alternative

For fixed inputs, `trial.py` tests a disjoint sparse table. It stores ordered suffixes and prefixes around block midpoints so two adjacent summaries can answer a range query. Three programs compute production finish times and worst lateness, find the largest contiguous sensor excess and apply monochrome stencils in order. An adverse batch of short stencil ranges tests the cost of checking whether to build an index.
