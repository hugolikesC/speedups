# Reusing immutable results in editable reductions

`candidate.make(Interval, items, scan, join, identity, width=128, states=1)`
returns an independent engine with `query`, `repeat`, `replace` and `clear`.
The first argument is accepted for compatibility. Use valid calls and
immutable inputs. A scan receives a nonempty tuple, absolute offset and
incoming state. Scanning adjacent pieces in order, passing on the state
and joining contributions, must give exactly the unsplit answer. Both
callbacks must be pure. The join needs associativity and a two-sided
identity. It may depend on order.

## What permits reuse

When a join returns one of its operands by reference, the engine can
retain that child's entire pair if the final state also matches. No
comparison of the underlying values is needed. In a one-state tree, an
edited subtree returning its previous contribution object leaves every
ancestor's corresponding input unchanged. A complete tree queues changed
leaves once, processes the deeper leaves first, then queues parents only
when a child changes. A partial read converts pending edits into suspect
paths. Repairing a changed child forces its parent to rejoin, even when
the parent is queried later. Multiple states use conservative path
invalidation and a single input-state label per node.

For B blocks the tree uses two flat arrays of length 2B. Shallow leaves
cover two virtual slots so aligned covers preserve the original order.
Long misses accounting for a full array of input admit the tree. Until
the first change after construction or clearing, busy one-state cuts in
the top three levels also accumulate disjoint suffixes and prefixes.
Each grows only to a requested boundary. A covered crossing needs one
join for the whole blocks, plus any partial edges.

For repeats, follow the fixed-position state transition until the request
ends or a route is known. Keep one route to a fixed phase per reached
state on a discovered component. Compose its ordered tail, whole turns
by doubling, then a prefix of the turn. An observed square returning its
operand proves that higher squares coincide. If appending a power leaves
the accumulator unchanged, every remaining higher power is absorbed too.
Both claims follow by associativity. Cold work for count C and S states
is O(min(C, S) + log(C + 1)) callback operations.

## Reproduce the checks

Pass a trusted copy of the reference module. Python 3.10+ suffices.

```sh
python3 -B -bb check.py path/to/interval.py
```

The checks use ordered traces, saved answers, opaque objects, duplicate
edits, both leaf depths, 63-bit counts, an independent affine transfer
table and all 11 associative three-token tables with a fixed identity.
The following synthetic callback counts include setup and warm-up.

| Requests | Original items scanned | Here | Original joins | Here |
| --- | ---: | ---: | ---: | ---: |
| One full read of 256 items at width 4 | 256 | 256 | 0 | 63 |
| Full read and 17 edits with full reads, return winner | 576 | 324 | 159 | 80 |
| Same requests, return a fresh copy | 576 | 324 | 159 | 165 |
| 35 initial reads then 256 distinct crossings at width 2 | 512 | 256 | 2,458 | 693 |
| 18 runs of 2⁶³−1 steps on a 17-state cycle, sum | 17 | 17 | 2,170 | 180 |
| Same runs, first nonempty contribution | 17 | 17 | 2,170 | 64 |

The winner case retains 64 distinct pairs in 127 tree slots. Copying
retains 127 and removes the early stop. Both cases scan 64 items over
the final 16 edits. The first read alone costs 64 scan calls here and
one in the original. Counts exclude interpreter work and memory costs.

## Limits

The first changed item copies the backing tuple to a list and discarding
static tables can cost O(B). Dense edits, changing input states or long
transient paths can erase savings. At most 128 recent ranges and 128
active repeat positions are retained. Each position holds up to 128
exact multi-step answers, O(S) step and route entries and up to 63
powers per cycle. Many isolated cycles can use more memory than the
reference cache, while eviction can force rediscovery. Use compact
results. Growing strings can make a linear number of summaries expensive.
