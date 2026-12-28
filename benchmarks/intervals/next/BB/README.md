# Reusing both sides of an interval

`candidate.make(base, items, scan, join, identity, width=128, states=1)` accepts the trusted interval contract. The engine is independent of the supplied base class. It assumes immutable items and results, sequential calls, deterministic scans that respect splitting at every absolute offset, and an associative ordered join with a two-sided identity. The engine uses integer positions and states as keys. It does not need an inverse or a comparison on contributions.

## Moving query boundaries

For a long partial query, find the highest bit at which the first and last included indices differ. The corresponding aligned midpoint splits the interval into a left suffix and a right prefix. Nearby queries often retain that midpoint. Each side has a sorted list of previously requested distances and their summaries. To extend a side, find its longest cached distance within the request and scan only the gap. A retreat into a large gap also records a halfway checkpoint while scanning it.

For example, the interval [13, 29) splits at 16. A later [12, 31) needs only [12, 13) and [29, 31) if the engine is stateless, both requests exceed the block width, and the summaries survive. The left gap goes before the cached suffix. The right gap goes after the cached prefix. Switching to a distant midpoint leaves these entries available on return.

With multiple states, a new left edge could change every following state. Reuse only exact left intervals in that case. The outgoing state of the left side selects the right cache, and right extensions start from the saved outgoing state. Short intervals scan directly on a miss.

Sparse stateless edits trim just the affected distances at one midpoint per scale. Other edits can flush the distance index. Searches take logarithmic comparisons per side, but sorted-list insertion can shift a linear number of references. Cold or scattered queries can rescan large spans.

## Whole ranges and repetitions

After edits, a stateless whole-array query can build a balanced tree of blocks. Sparse changes repair the union of the affected paths. If updates keep hitting one block, fold the clean siblings into a left and a right summary. Subsequent repairs need one block scan and two joins. Keep the block marked dirty until the tree catches up. Changing at least half the blocks discards the tree and uses a full scan. Stateful whole-array misses use a direct scan.

For repetition, each fixed position has a deterministic state graph. Follow only reached edges. On finding a cycle, choose one anchor and store ordered paths to it, cycle prefixes and doubled whole cycles. A long request joins the lead, complete turns and trailing prefix in order. This lets different incoming states share the middle. A shorter request ending before the anchor follows cached edges. An edit discards that position's graph.

For S states and count C, a cold repetition needs O(min(S, C) + log(C + 1)) edge and join work. Long transients can still require visiting every requested step. Large contributions can dominate any count of callbacks.

## Limits and checks

The first nonempty replacement copies the items to a list. The block tree uses O(B) entries for B blocks. Distance checkpoints are flushed at max(1024, 4B), with up to four added per query. There are at most 512 recent range answers and 128 retained position graphs. Each graph keeps up to 128 exact answers, O(S) state records and at most 63 powers and 64 whole-turn results per discovered cycle. These limits count entries, excluding the sizes of opaque results. Clearing or evicting entries also costs work.

Run `python3 -B check.py path/to/interval.py` with the trusted implementation. The checks include noncommuting joins, opaque items, absolute offsets, overlapping edits, preserved replies, empty intervals, independent instances, cache clearing and counts through the maximum permitted repetition.

The deterministic checks count individual items supplied to scans and calls to join. Each pair below is items / joins. The array contains 2,048 items with width 32. The separate repetition example traverses a 31-state cycle from different initial states.

| Stream | Calls | Base | Candidate |
|---|---:|---:|---:|
| Two expanding windows, alternating regions | 80 | 4,720 / 306 | 1,156 / 236 |
| One changed block at a time, switching regions | 32 | 5,056 / 243 | 3,168 / 192 |
| Independent endpoints across one midpoint | 80 | 6,937 / 543 | 6,002 / 239 |
| Moving intervals across many midpoints | 80 | 5,197 / 357 | 9,192 / 208 |
| Long repetitions | 31 | 31 / 1,999 | 31 / 391 |

The moving intervals demonstrate duplicated scanning across different midpoints. These counts exclude slicing, validation, allocation and cache maintenance. They describe only the checked streams.
