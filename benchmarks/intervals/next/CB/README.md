# Share complete cycles across incoming states

`candidate.make` implements the trusted-input interval interface. It accepts
the original class for compatibility and builds an independent engine.
Callbacks must be pure. A block scan must agree with scanning its two parts
in order, passing the left outgoing state into the right scan. Contributions
need only an associative ordered join and its two-sided identity.

## Repetition

At one position each state has one successor and one contribution. A
singleton scan always uses that position's original offset. Follow these
edges until a state repeats or the path reaches a known route. Use the
first repeated state as the cycle's anchor. Walk backward, prepending each
edge to the route from its successor. The anchor itself has distance zero.
Later paths that enter the cycle reuse this same anchor.

For example, suppose the cycle goes from A to B to C to A and emits
one letter per step. From B, ten steps emit BC, then two copies of ABC,
then AB, ending at C. Every starting state can use the same powers of
ABC. Joining the route to A, the whole laps and the final prefix in that
order also works when swapping contributions would change the result.

Build powers of the complete lap by repeated squaring. Cache up to eight
lap counts per cycle. Keep direct summaries for routes of at most 128
edges and prefixes of cycles up to that length. For longer paths and
requests stopping before an anchor, use balanced, memoized powers of
single steps. This limits the number of successively growing prefixes
stored for a large cycle.

The initial discovery threshold is 32 steps. A failed search spends at
most a quarter of the count on tracing, retains the singleton results
and raises the next threshold to twice that count. At four times the
state count or more, always trace an unknown route. A quarter of the
request then suffices to find a repetition. Short requests can go
straight to balanced powers.

For S states and n repetitions, a cold call takes at most min(S, n)
singleton scans and O(min(S, n) + log(n + 1)) work in dictionary and
join operations. For n below 4S a linear walk fits that bound. Otherwise
the route, cycle and partial paths each have at most S edges. Only the
complete lap needs powers up to the repetition count. Costs assume
ordinary dictionary behavior and exclude callback internals and eviction.

## Ranges and edits

Short ranges scan directly. Overlap between successive uncached long
ranges admits a lazy tree of aligned blocks keyed by incoming state.
Partial edges scan at their original offsets. Cached parents always have
their children present. An edit can therefore drop the changed leaf and
its ancestors until it finds a missing node. Changing half the blocks
resets the tree. Each changed position also loses its repetition cache.
Duplicate edits apply in order and only identical objects skip a write.

The two indexes have separate budgets of max(16384, 4 × block count,
128 × state count) logical entries. An over-budget index clears after
the operation. Exact reply dictionaries hold up to 64 entries per action
and 64 for long ranges. Storage depends on contribution sizes. Cold
disjoint work, many routes, frequent edits or copying large contributions
can outweigh reuse.

## Check

Run `python3 -B check.py /path/to/interval.py`. Each row starts fresh.
The synthetic action advances by one state around a ring and contributes
the previous state plus one. The second row requests the same length
from every state on one engine.

| States | Steps per request | Requests | Scans each method | Original joins | Candidate joins |
|---:|---:|---:|---:|---:|---:|
| 97 | 2⁶⁰ − 1 | 1 | 97 | 5320 | 271 |
| 97 | 2⁶⁰ − 1 | 97 | 97 | 11446 | 488 |
| 193 | 112 | 1 | 112 | 111 | 111 |

The last row has no recurrence within the request. Its 28 probe steps
add bookkeeping without saving a single callback. The counts omit
allocation, dispatch and dictionary work.
