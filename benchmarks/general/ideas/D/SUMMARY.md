# Sharing range scans across a short queue of edits

A clerk needs the invoice total before and after each edit. Two lines become one, two are added and one is deleted. Each line has its discounted price and tax rounded separately. The four versions have 4,096, 4,095, 4,097 and 4,096 lines. Only three new lines enter the list.

In `experiment.py`, a shared plan evaluated 4,099 lines across four replies. Four direct scans evaluated 16,384. Maintaining a running total by subtracting removed lines and adding new ones took 4,102. That simpler option suits whole invoices. Sharing ranges also works when order matters and the window moves.

Consider the longest outage in a window of sensor readings. Each piece records its length and the lengths of its leading, trailing and longest runs of failures. At a join, compare the longest run on each side with the run across the cut. Two failures at the end of one piece and three at the start of the next make five. For five windows, the shared plan visited 4,100 samples and direct scans visited 13,642. The test checked every reply and list state against direct execution.

## How the plan preserves earlier answers

Each request replaces a slice and reads a range in the resulting list. Planning uses only offsets and lengths. For two reads, find the overlaps on either side of the second edit, accounting for any shift. For three to eight requests, split an ordered list of pieces at edit and read boundaries. Give each request a bit and mark the pieces it reads. Splitting copies all earlier bits to both halves. Deleted pieces keep their bits but no longer count toward current offsets. Insertions have no earlier bits. Selecting pieces by one bit reconstructs that read in order.

Replay applies each edit just before its reply. It scans each piece on first use, caches the summary if another request needs it and joins summaries from left to right. The caller may inspect the list, retain replies or stop before later edits. If a reply determines the next edit, end the queue at that reply.

Only the iterator may edit the list. Keep requests, patches and items fixed. Use valid nonnegative indices. Scans depend only on ordered contents. Scans and joins must always return immutable summaries without side effects. The join must be associative. Joining adjacent pieces must match a combined scan in value and type. Supply the empty answer separately. Absolute positions can invalidate reuse. Regrouping floating-point additions can change the answer.

## What sharing costs

There is no warmup or persistent index. Planning takes at most quadratic work in the request count and linear space for pieces. In a completed plan with full scans, each required item occurrence belongs to one scan. Shifts preserve each item's identity. Inserting a copy creates a new occurrence.

Only queues of two to eight requests qualify. The planner first bounds possible overlap. By default, projected savings must exceed one eighth of all requested visits and reach 32 times the larger of request count and total piece uses.

The invoice plan required 59 probes of its working list, eight scans, 21 joins and 32 mask tests. It stored seven summaries and reused them 17 times. The edits still shifted 7,124 list positions. Cheap scans or costly joins can outweigh the saved visits.

Early exits can reverse the result. Two overlapping searches requested 10,176 positions in total. Both started with a hit. Direct searches visited two items. Sharing visited 2,050 by scanning a trailing piece after a hit. Stopping as soon as a hit settled each answer restored two visits plus planning. This is safe only if no continuation can change the answer.

The three new programs in `trial.py` track net and peak occupancy changes after gate log corrections, measure line widths in bytes on a revised departure board and find the largest absolute impulse after correcting sensor readings. The adverse case counts rejects in disjoint production lots from newest to oldest.
