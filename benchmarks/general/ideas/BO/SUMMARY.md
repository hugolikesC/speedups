# Maintaining the first match after insertions and deletions

Suppose a text editor searches for “abc” in “aXbc...abc”. The first match starts at offset 7, counting from zero. Delete the X and the old match moves to 6. Reporting 6 would be wrong. The deletion also joins the first three letters of the new text into a match at 0.

A first match tells us two things. Its window passes the test, and every earlier window fails. A search that finds nothing tells us that every complete window fails. An editor already knows where each change begins and ends. It can use those bounds to decide which parts of the previous search still apply.

## Which starts need checking?

The method in `experiment.py` starts with one ordinary search. It stores the first matching index or −1 for absence, the window width and the overlap. It keeps no copy of the old sequence.

Consider replacing a contiguous range with a block of m elements. For a window of width w, back up w − 1 elements from the start of the edit, stopping at zero. This is the earliest start that could be affected. If the previous match starts before that point, the entire prefix through the match survives. Return its index without searching.

Otherwise, every start before that point still fails. If a deletion or replacement overlaps the old match, or an insertion splits it, search from that point to the end. The first search stopped at the old match and established nothing about later candidates.

In the remaining cases, either the old match survives in the unchanged suffix or there was no match. Each window starting in that suffix has exactly the same contents as before. Its position shifts by the inserted length minus the removed length. Check starts from the earliest affected position up to, but excluding, the end of the inserted block. Read up to w − 1 extra elements on the right to finish windows crossing that boundary. If this search misses, return the shifted index or preserve the absence.

This local search covers at most m + w − 1 starts, even for a deletion. Each edit takes constant bookkeeping and at most one search. Losing the old match can still require a full scan. Moving a long suffix in a contiguous buffer can dominate the cost of the edit itself.

## What the counts show

The original demonstration compared every returned index and the final sequence against a fresh search from the beginning after each edit. The counts below exclude one identical initial search per method.

Across 128 edits to a table of 4,096 slots, direct search inspected 522,848 slots. The incremental method inspected 576. It kept the answer without searching 32 times, searched locally 64 times and searched from the affected region to the end 32 times. It also updated the cached index 96 times and caught 32 additional failed lookups.

Across 120 sensor edits, direct search tested 343,992 adjacent pairs for an abrupt jump. The incremental method tested 73,848. In a separate series of 128 whole-table replacements, both methods searched 128 times and considered 524,288 slots. The incremental method still paid for its checks. Native byte searches can skip positions, so counting possible starts alone cannot establish their cost.

## Where it applies

The test must depend only on a fixed key and the ordered contents of a window of positive fixed width. It must give the same answer wherever that window occurs and have no side effects. Submit every change in order, with valid current bounds and a separate replacement block. Comparing snapshots to discover the edits can consume the work saved by reuse.

The programs in `trial.py` track the first outstanding task marker in text, the lowest vacant storage bin and the first abrupt change in pressure. The incremental variant tracks a backup answer for one suffix so that removing a temporary earlier match can reveal the previous answer again. An adverse stream introduces two early pressure alarms and clears them in reverse order, challenging the limited history.
