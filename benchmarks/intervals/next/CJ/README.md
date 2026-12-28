# Reuse the gaps between recurring edits

Some pipelines replace a few values, then ask for an ordered reduction of
the whole array. A segment tree repairs every ancestor of an edited leaf.
If the same positions change again, most of those joins combine the same
unchanged spans. Cache the spans between edits and defer tree repair.

## Ordered evaluation

`candidate.make` accepts the original interval class and its constructor
arguments. Inputs must be valid and calls sequential. The scanner and
associative join must obey the split law at every offset, with immutable
items, contributions and a two-sided identity. Empty intervals preserve
the incoming state. Replacements at the same position use the final write.

With a single state, a first whole-array read goes directly to the scanner.
An unchanged repeat reuses the answer. A later whole-array miss can build
a flat binary tree of block summaries. An ordinary repair scans each dirty
leaf once, combines distinct parents level by level and stops a path if the
new summary is the very same immutable object. A clipped leaf has its true
length. A missing right child passes its left summary through.

After two matching sparse sets of dirty blocks, the engine combines
adjacent changed positions into runs and caches the ordered gaps. It uses
exact positions if the same positions recur, with at most 16 positions
and at most twice as many positions as dirty blocks. Otherwise it covers
whole dirty blocks. Admission requires at most 16 dirty blocks covering
at most a quarter of the block count.

The dirty set accumulates until repair. A gap contains no complete dirty
leaf. Any partial edges are read from current items with absolute offsets.
Every later shortcut verifies the coverage again. Additional changes can
widen the runs to whole blocks or force repair. The full reply interleaves
the saved gaps and fresh runs in input order. This uses neither subtraction
nor reordering. Old replies remain immutable.

## Cold and mixed traffic

* Below four blocks, whole-array calls use direct scanning. Dirtying half
  the blocks of an active index drops it and delays rebuilding for two
  whole-array misses. Unchanged full replies stay available separately.
* Long partial misses amounting to three array lengths can also admit the
  tree. A partial-only start on the initial tuple uses quarter-width leaves
  rounded up to reduce edge scans. Short queries and ranges no longer
  than the pending dirty blocks' combined nominal width scan directly.
  Other subranges repair the tree only if they need a dirty whole leaf.
* Multiple incoming states can change untouched suffixes. These range
  calls use a lazily constructed instance of the supplied class.
* Repetition independently builds powers of two per position and reached
  state. Each doubling evaluates the second half from the first half's
  outgoing state. Edits retire the changed positions' powers. Clearing
  releases all summaries and preserves the current data.

For B blocks, building costs one pass and B−1 joins. With d dirty blocks,
ordinary repair uses O(d log(B+1)) node work. After admission, r changed
runs require r scans and at most 2r joins per full miss. Gap setup also
pays O(r log(B+1)) node work plus partial edge scans. Changing the edit
pattern may incur both setup and deferred repairs. Large contributions,
short sessions and scattered writes can make direct execution preferable.

The single-state tree uses O(B) summary slots. Exact caches hold at most
64 ranges, one whole answer and 128 repetitions. A cold repetition of
length c takes O(S log(c+1)) work for S states, excluding callbacks.
Each position-state pair holds at most 63 powers. The engine clears the
power table before the next uncached repetition once it exceeds the larger
of 512 and 2S pairs. One call can add up to S pairs. Contribution storage
and join costs depend on the application.

The first nonempty edit copies the input tuple to a list. Coalescing a
batch of U edits takes expected O(U) work and up to U temporary entries.
Releasing a discarded tree also costs work proportional to its storage.

## Reproduction

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with the trusted original
module. The checks include opaque unhashable values, ordered concatenation,
absolute positions, empty ranges, repeated writes, retained answers and a
two-state repetition of 2⁶³−1 steps.

The following counts use 4,099 integers, width 64 and a sum reduction.
Each entry gives items passed to scans / calls to join. Each edit batch
is followed by a whole-array query.

| Phase | Original | Candidate |
|---|---:|---:|
| Initial query | 4,099 / 0 | 4,099 / 0 |
| First two changes at one position | 4,163 / 71 | 4,163 / 73 |
| Next 32 changes there | 2,048 / 224 | 32 / 64 |
| Move to a different leaf on each of 32 changes | 2,048 / 224 | 2,112 / 228 |
| Eight alternating dense and sparse batches | 32,792 / 256 | 32,792 / 0 |
| Clear, read, then change four fixed positions twice | 8,454 / 84 | 8,454 / 92 |
| Next 32 changes to those four positions | 8,192 / 640 | 128 / 256 |

The moving edits expose the deferred leaf scan on leaving the previous
pattern. These counts omit allocation, slicing, bookkeeping and the cost
of individual callback operations.
