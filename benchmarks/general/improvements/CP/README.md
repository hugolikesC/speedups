# Count skipped occurrences and decode only the blocks that supply answers

A graph viewer asks for the time between the first and the 4,096th event
of one kind. A cursor can store a value at every occurrence through rank
4,095. Only two values enter the answer. The same distinction matters for
two line boundaries or a page after a long queue offset.

## Method

Use a lazy rank directory over an immutable suffix. For suffix length M,
the block width W is the larger of 512 and the integer square root of M.
Keep cumulative match counts, starting at zero. Extend them only until
the requested rank is covered or the remaining items cannot supply it.
Count bytes in place. Counting a block of tuple labels needs a temporary
slice. Both scans still have to inspect their input.

For rank r, take the rightmost cumulative count at most r. Its block
contains the answer because the next count exceeds r. Equal boundaries
from empty blocks are skipped by that same upper bound search. Subtract
the count at the left boundary to get the local rank. Decode only this
block, keeping its positions in order for reuse. A block with every item
matching is just a range. A dense byte block uses a translated mask and
compression. Other blocks use one forward search per known match.
A page takes as many available positions as needed and resumes at the
next rank. All requests are answered in order within one call.

This combines standard rank and select indexing with the incremental
occurrence cursors of **Index just the occurrences requested** and the
materialized prefixes of **Occurrence queries with direct value storage**.
The following policies specialize the shared directory to the input types.

* **Lines.** Split through the last LF in an initial 1,024-byte window.
  A longer line crossing the window stays in the suffix. The previous and
  next separators bound each requested suffix line. Missing predecessors
  imply missing lines, except at rank zero. A missing next separator ends
  the line at EOF. This preserves empty lines, including a final one after
  LF. Cache complete requested suffix lines.
* **Gaps.** Start with a direct-addressed cursor per requested byte. Store
  actual ticks for short prefixes. A request reaching rank 64 can start a
  directory at the first unexamined byte. Subtract the saved prefix length
  only from ranks in that suffix. A missing high endpoint settles the
  request. If it exists, the lower endpoint exists by rank order.
* **Pages.** Group a common prefix in arrival order, extending through a
  nearby hit and at most 127 further items. A distant hit or deep skip
  can start a private directory. Save the group's length at that cut.
  Every match before the cut belongs to the saved prefix, even when a
  native search skipped unrelated labels. A growing shared group can
  overlap the directory later. Combining only its original prefix with
  the suffix avoids duplicates. An unsuccessful search certifies that
  the current group is complete.
* **Dense demand.** Allow two private labels including certified misses.
  Further unresolved labels or broad exports from small offsets trigger
  one pass over the ungrouped tail. The shared iterators have consumed
  exactly the grouped prefix, independent of private searches. Freeze
  each group as a tuple on first use after this pass so later exports can
  reuse it safely. A lone full export can filter the records directly.

## Work and limits

For D blocks, counting needs at most M item inspections per directory.
Decoding also traverses at most M items per directory, plus any mask and
slice copies. Each rank lookup adds O(log(D + 1)) search work after
extending the counts. Retained index space for t decoded blocks is
O(D + tW), or O(sqrt(M)) for a fixed number of endpoints as M grows.
A page pays a lookup per participating block and copies output references.
The byte domain permits up to 256 separate suffix scans. The two private
queue scans may overlap each other and the shared pass. Nearby successful
probes advance the shared frontier past the probed positions. Dense
grouping needs O(N) space for N rows. These bounds assume ordinary hash
costs and bounded label comparisons.

On the checked alternating byte column of length 8,192, the first gap
from rank 0 to 4,095 needs 16 block counts and two decoded blocks with
512 positions total. The counts scan all 8,192 bytes. Two of those
512-byte blocks are also copied, translated and filtered. Direct search
makes 4,096 successful finds with constant extra space. The incremental
cursor stores 4,096 positions and the direct value rival stores 4,096
ticks. On eight full exports of one 2,500-row queue the rival copies
20,000 record references into answer tuples. After grouping the same
rows this implementation copies 2,500 once and returns eight references
to that tuple. Sharing requires immutable answers.

These are work and storage differences. The short-prefix paths remain
close to the rival. Sequential reads of every log line can favor native
splitting by avoiding many rank searches. Three distinct singleton
queues near the end of an otherwise unique column force a full grouping
after two private searches. Direct seeks avoid building any groups in
that case. The policy thresholds are heuristics.

The directory could also serve a columnar table browser jumping to a
late page of selected rows in a fixed filter mask. A changed mask needs
new counts. If another query already supplies positions, decoding them
again offers little benefit.

## Verification

Run check.py with the original trial file and then the competitor file
as its two arguments. It compares every answer and recursive type from
all five methods against a separate oracle, including the two visible
seeds, boundary crossings, absent labels, large ranks, repeated exports,
adverse searches and saved replies.
