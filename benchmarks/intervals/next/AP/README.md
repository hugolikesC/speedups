# Reusing interval structure without reading item values

`make` accepts the interval constructor followed by the items, callbacks,
identity, width and state count. It creates an independent engine and uses
no code from the supplied constructor. The caller provides trusted inputs,
deterministic scans and an associative ordered join with a two-sided
identity. Results and items must be immutable. Splitting a scan must preserve
both the outgoing state and the contribution, with the original offset and
the left child's final state used on the right.

The engine caches exact replies using only positions, lengths and states.
Replacements take effect in order and skip identical objects. Changes
invalidate exact replies and static indexes. Empty ranges and zero repeats
return the incoming state and identity. Clearing retains just the current data and
the configuration.

## Repeated visits to one position

A fixed index defines a deterministic transition graph on S states. Follow
the requested path until the count is exhausted, a known route is reached
or a state recurs. On finding a loop, choose its first repeated state as
an anchor. Store forward products from that anchor to each loop position.
Walk backwards through the observed path to store each state's distance
and ordered product **to** the anchor, prepending each step. Later paths
entering that component can attach to the same anchor.

Given enough steps to reach the anchor, concatenate the approach, whole
laps by repeated squaring and the residual prefix. All laps start and end
at the same state, so different requests can share their powers. Relative
order within every lap is preserved. A short path ending before the anchor
can use the recorded steps directly. No transition is evaluated at a
different absolute offset.

For count c the cold work is O(min(c, S) + log(c + 1)) scans, joins and
expected dictionary operations at unit callback costs. A known route that
reaches its anchor uses O(log(c + 1)) work or constant work when its lap
count is cached. A long transient can still require S steps. Edits discard
only the affected positions' graphs.

## Reusing spans

* **Stable inputs with one state.** After direct scans of eligible ranges
  cover one array length in total, grow a disjoint sparse table on demand.
  The highest differing bit of the first and last full tile numbers chooses
  a separator. Store left suffixes and right prefixes extending outwards
  from it. Prepend on the left and append on the right. Each side entry
  requires at most one join once the tile is available. A covered interior
  needs at most one join, plus at most two boundary scans and joins.
  Across B tiles, before eviction, there are O(B log(B + 1)) possible side
  entries and each complete tile is scanned once. Short ranges scan directly.
* **Edits to a recurring interval with one state.** Watch one long span
  across replacements. On its first sparse repair build a balanced tree
  over its blocks. Rebuild the union of changed paths on later repairs.
  If one block keeps changing, collapse its unaffected left and right
  siblings in order once. Further changes there cost one scan and at most
  two joins. While bypassing the tree, remember that path as stale. Repair
  it along with new changes when the edit moves. Touching half the blocks
  discards the plan. The first nonempty batch also copies the input tuple.
* **Multiple states.** Where possible scan to a nearby aligned boundary.
  When the same offset and incoming state recur, grow an ordered prefix
  table along that path. Each new tile starts from the previous tile's
  output state. A different origin replaces the path. Moving both ends
  can force many rescans.

The working block width is at least eight. Smaller tiles use a quarter of
the supplied width, also at least eight. Aligned static requests can keep
the full width. Each engine holds at most 1,024 exact replies. Let L be the
largest of 16,384, four times the number of full small tiles, and S. After
a request, exceeding L side entries or L observed one-step transitions drops
the respective index. Each cycle has at most 63 powers and eight cached lap
products. These bounds count entries. Large opaque contributions, their
release and tuple slicing can dominate the cost.

## Checks

Run `python3 -B check.py /path/to/interval.py` with a trusted reference
module. Checks include ordered state-dependent results, opaque objects,
unaligned ranges, overlapping edits, cache clearing and independent
full-state squaring for large counts.

The table gives callback counts including cold work. Each pair is original
then candidate. No time is inferred from counts.

| Request stream | Items scanned | Scan calls | Joins |
|---|---:|---:|---:|
| 65 reads of 4,096 items with 64 edits in one block | 12,224 / 12,224 | 128 / 128 | 441 / 193 |
| 256 aligned overlaps on 8,192 items | 16,384 / 16,384 | 129 / 129 | 2,108 / 381 |
| 23 starts on a cycle of 23 states, each repeated 2⁶³−1 times | 23 / 23 | 23 / 23 | 2,852 / 188 |
| 32 three-state ranges with a common start | 5,520 / 4,320 | 63 / 158 | 212 / 156 |
| 32 three-state windows advancing by three items | 5,824 / 10,784 | 93 / 298 | 270 / 293 |

The moving windows lose on all three measures. A fixed start can also
trade fewer scanned items for more callback invocations. Long paths with
few revisits, frequent invalidation, or cheap scans can favor simpler
execution. The engine relies on the valid-input contract and omits argument
validation, reentry checks and diagnostic APIs.
