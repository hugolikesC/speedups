# Reusing flat interval summaries and finite orbits

`make(base, items, scan, join, identity, width=..., states=...)` accepts trusted valid inputs. The two optional arguments are keyword-only. The callbacks must be pure and deterministic on immutable data. Adjacent scans must compose in order with their original offsets, with the first outgoing state feeding the second scan. The contribution operation must be associative with a two-sided identity. There is no inverse or commutativity requirement.

## Array requests

Construction retains the original tuple and starts with empty caches. Empty queries preserve the incoming state. The engine caches the stateless whole result separately and up to 256 other exact answers under integer keys including the incoming state. Short misses scan directly. For a multi-state range at least two blocks long, the engine lazily invokes the supplied reference implementation. This fallback is independent of repetition processing.

For stateless scans, long misses initially spend a budget of one array length on direct scanning. The next long miss builds a flat binary tree. A whole-array request on an edited backing list can build it immediately. For B blocks, setup scans every item and makes B − 1 joins. The tree holds raw contributions in a list with fewer than 4B slots. One clipped final child can stand for its parent.

A range scans its partial edges directly and combines complete blocks in order. A read-only tree can also store disjoint suffixes of a node's left half and prefixes of its right half. The highest differing bit of two endpoint leaf indices identifies their separating node. Each use deducts the node's height from an initial allowance equal to its leaf span. At exhaustion the node builds its row in linear work. A later crossing uses one join of two adjacent summaries. A fully aligned node needs no join. Without a row the fold takes O(log B) work. Rows together can hold O(B log B) references, with additional costs for the contributions themselves.

The first effective edit copies the backing tuple to a list. Edits commit in order, discard exact answers and remove repetition data for the affected positions. The first edit to a tree discards all disjoint rows and allocates a reusable integer queue and a byte per heap slot. A bitmap prevents duplicate scheduling. The next indexed query repairs leaves before parents. Each affected node runs at most once. Returning the identical immutable contribution ends propagation on that path. Distinct but equal objects still propagate. A sparse change can cost one block scan and logarithmic joins. Many dirty blocks can require a full rebuild's worth of work.

## Repeated items

For each visited position the engine shares one-step scans by state, keeping the original absolute offset. Each requested starting state lazily extends an ordered prefix list until the count is reached or a state recurs. From that point the same item traces a cycle. Its prefixes can be reconstructed from stored edges without subtracting the nonperiodic part. The result combines the initial path, powers of the entire cycle and its residual prefix, in that order.

With S states and count c, one cold walk takes at most min(c, S) scans and O(min(c, S) + log(c + 1)) joins. Short stored prefixes and the last long count for a walk need no new joins. Other long counts reuse doubled cycle contributions. Different starts can duplicate path storage. The repetition cache drops all entries after a request pushes its count of positions, edges, walks, prefix entries and powers past max(4096, 4S, 4N) for N items. One in-flight walk can add O(S + log(c + 1)) entries. These bounds exclude the size and arithmetic cost of opaque results.

`clear()` releases summaries while retaining edits. Independent instances share no mutable state. The implementation assumes valid single-caller operations and does not duplicate invalid-input checks.

## Reproducible work counts

Run `python3 -B check.py PATH_TO_INTERVAL_PY`. The test compares complete replies with direct ordered histories and independent transition doubling, including offsets, opaque unhashable values, duplicate replacements, clipped leaves, empty intervals, cache turnover and retained answers.

The counts below include initial misses, construction and edits. Each pair lists the supplied engine first and this evaluator second.

| Test | Requests | Positions handed to scan | Joins |
|---|---:|---:|---:|
| Aligned sums crossing the middle | 576 | 8192 / 8192 | 5724 / 1255 |
| First item after edits elsewhere | 65 | 9200 / 9200 | 759 / 255 |
| 127-state cycle, 2⁶³−1 visits | 1 | 127 / 127 | 7294 / 190 |
| Three-state overlapping ranges | 36 | 16852 / 16852 | 1205 / 1205 |
| Narrow moving windows | 20 | 800 / 8240 | 106 / 274 |

The array tests use 4096 items with width 16. In the edit test the first whole request scans 4096 items directly and the second scans 4096 during construction. The next 63 edits each rescan a single block. The 511 real nodes occupy one 512-slot list without per-node key tuples or state wrappers. The first repair allocates a separate 512-slot queue and 512 marker bytes. This accounting excludes callback objects, slices, Python integer operations and output storage.

The narrow windows start at positions 0 through 19 and have length 256. Their cumulative demand admits a whole tree despite touching only a small region. This is a poor trade for localized traffic. Large contributions can also make disjoint rows costly, and cold walks from many different starting states can exhaust the budget. Operation counts alone do not predict elapsed time.
