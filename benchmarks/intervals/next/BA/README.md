# Reusing ordered summaries from both boundaries

`candidate.make` implements the trusted interval operations with local
caches. It accepts the reference class for interface compatibility. Neither
construction nor dispatch needs to identify an application. The caller
supplies pure deterministic scans, an associative ordered join with a
two-sided identity and the exact scan concatenation law.

## Cuts in an array

An enclosing query can extend the last answer on either side for a single
state. For multiple states, extension requires the same left endpoint and
incoming state. Only newly exposed items are scanned.

For longer stateless queries, the highest differing bit of the endpoint
block numbers selects a fixed cut between them. This is a lazy disjoint
sparse table. The left arm grows by **prepending** full blocks, the right
by **appending** them. Each arm also caches exact endpoints with their
partial blocks. A new combination of two cached ends needs one join.
Multiple states require forward execution. Those requests use a bounded
number of aligned interior pieces keyed by both endpoints and the actual
incoming state.

Consecutive queries of the same range after localized edits can keep
both unchanged outer pieces. The repair span uses the exact edit bounds
when they repeat, otherwise it covers the touched blocks. A changed state
at the right cut forces a fresh suffix scan. Scattered stateless edits use
a binary reduction tree, updating the affected leaves and ancestors.
A batch touching half the range's blocks or more triggers a direct scan.
Switching ranges drops the repair plan.

Each replacement writes in order and skips only identical objects.
Numerically equal but distinct items can cause extra invalidation.
Edits remove affected leaves and repetition paths and drop the general
range and arm caches. The repair plan is checked against all edits since
the last nonempty query. Clearing releases all summaries and keeps data.

## Cuts in a repeated transition

For one repeated position, a state has one successor and one contribution.
Following these edges finds a transient path and a cycle, or reaches the
requested length first. A shared cycle has a fixed cut. Store paths to
the cut by prepending each edge to the path of its successor. Store
prefixes from the cut in forward order.

A long run is a path to the cut, a number of complete laps, then a
prefix ending at the requested phase. Even when starting phases differ,
complete laps from the same cut share powers and recent products.
Rotating a lap's contribution would be incorrect for a noncommutative
join. A run stopping before the cut uses only its actual edges. Every
one-step scan retains the item's original absolute offset.

## Costs and limits

With B blocks, the static arms hold O(B log(B + 1)) summaries in the
worst case. Each block can occur in one arm per level. There are O(B + 1)
other array entries, including bounded recent-answer and endpoint tables.
The first edit copies the items. Building or discarding an index costs
work proportional to its size in addition to the scans and joins.
A cold interval may scan its entire length. Once both outer pieces are
stable, a local repair scans the middle and requires at most two joins
if its outgoing state still matches. A tree repair for d touched blocks
visits O(d log(B + 1)) nodes after construction.

For S states and count m, one cold repeated run uses O(min(S,m) + log(m+1))
edge and join work. A path reaching an existing cut may still require a
linear walk if the request ends before that cut. Up to 128 positions have
orbit tables. Each holds at most S edges and paths, 64 exact answers and
up to 63 powers and 16 products per discovered cycle. These bounds count
entries. Large immutable contributions, tuple copies, cache retirement
and Python bookkeeping can dominate. Disjoint requests waste setup, and
unpredictable states can prevent sharing.

Run `python3 -B check.py PATH_TO_INTERVAL_PY` on Python 3.10 or newer.
The check compares independent ordered traces, opaque values, offsets,
edits, saved answers, clears and large repetitions. It also reports calls
to scan, positions delivered to scan and calls to join on synthetic
requests. These units exclude indexing and memory management.

For 34 runs of length 2^40 plus a zero-based request number, starting at successive
phases of a 17-state cycle, both evaluators scanned 17 positions. The
reference used 763 joins and the candidate used 183. For an initial range
and 47 expansions by one item at each end, the reference scanned 1,104
positions and the candidate scanned 244. Eight disjoint ranges required
904 positions in both evaluators, with 49 candidate joins and zero
reference joins. These observations describe the supplied examples only.
