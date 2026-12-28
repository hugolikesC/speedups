# Preview paper use for a city library print queue

A central print desk cuts each sheet into eight strips of six units each. A shelf label takes one unit, a hold slip takes two and a room booking card takes three. Print in queue order. If a piece will not fit, leave the rest of that strip blank and start the next one. Open a sheet only when a new strip requires it.

Each frame contains a range, replacement bytes and a tuple of proposed packets. The first range is `None` and supplies the entire queue. Later ranges are half-open byte offsets in the current queue. Each byte has numeric value 1, 2 or 3, giving the piece width.

A packet contains a branch flag and three nonnegative counts in the order above, with at least one piece in total. Preview each packet independently as an addition to the edited queue, placing all its labels first, then its slips, then its cards. A packet for another branch starts on a fresh strip. A local packet may share the last strip. Previews never change the queue.

Each reply gives sheets in use, unopened strips on the last sheet, free units on the last opened strip and a tuple of previews in request order. Both free space counts are zero for an empty queue. Each preview gives extra strips opened, extra sheets opened and free units on the final strip.

## How the two operations interact

The direct solution splices a byte array and walks the queue. The weighted scan tracks free units from zero through five and counts each newly opened strip. Explicit edits let the scan reuse unchanged sections when it knows their incoming state. In the queue `1 2 3 1`, the first three pieces fill one strip. Changing the second piece to a card moves the following card onto the next strip. Both layouts use two strips, but the last strip now has two free units instead of five.

The watch receives just the two free space counts. Branch packets ignore free units. Packets that fit entirely on the current strip ignore unopened strips. These conditional reads let a preview survive changes to irrelevant fields. Both implementations use division to place whole runs of equal widths. The checks also place every proposed piece individually.

The local stream makes small desk corrections and retains most proposals. The turnover stream replaces large blocks of orders and refreshes the proposals after each branch resubmission. Changed entry states can force a long scan of untouched bytes. Building the tables, maintaining the index and checking dependencies can outweigh the work saved, especially when a fresh preview needs only three short calculations.
