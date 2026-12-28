# Share one cycle across repeated actions

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
accepts the interval interface with keyword-only width and states. It uses
its own evaluator and accepts the base class for compatibility. Calls must
be valid and sequential. Items and contributions are opaque and immutable.
The scan must obey the ordered split law with the correct absolute offsets,
incoming states and a two-sided identity for associative joins.

## Repetitions

At a fixed index the same state always gives the same next state and
contribution. Cache that step on demand. For an unindexed start, walk up to
eight steps directly. For a longer request, stop discovery at the first
repeated state, known route or end of the request. Reaching the end without
needing a jump builds no cycle index. A longer request from the same start
can extend the last partial answer.

The first repetition of a state identifies a cycle. Pick that state as its
anchor. Store the state and ordered contribution after each proper prefix
of one turn. Only the complete turn needs powers of two. When a walk enters
the anchor or another known route, fold the path backwards, prepending each
edge contribution. Each visited start on that path now has its distance and
ordered contribution to the same anchor. Other rotations acquire these
routes only on demand.

For example, suppose A leads to B, B to C, C to D and D back to B.
From A, eleven steps consist of one step to B, three turns and one step
to C. From D, one step also reaches B, with its own contribution. Both
requests can use exactly the same three-turn summary. Anchoring matters
because rotating an ordered product can change its value. Requests shorter
than the route to the anchor use the cached steps directly.

With S states and repetition count N, one cold call takes at most S distinct
single-item scans and O(min(S, N) + log(N + 1)) traversal and join work.
A known route that fits the request needs at most logarithmic work.
These bounds assume constant-cost callbacks and ordinary dictionary costs.
Materializing a large contribution may dominate. A long transient without
recurrence can require every step.

## Range and edit policy

Empty requests return the incoming state and identity. Exact results cover
up to 64 recent ranges. Stateful range misses use a direct scan. Stateless
ranges spanning at least two block widths can earn credit if there are at
least four blocks. Until cumulative eligible miss length exceeds the array
length, use the raw scan. Then allocate a flat binary tree with lazy nodes.
Scan partial edges at their actual positions and assemble covered nodes
from both ends, prepending on the right to preserve order.

Edits commit in order and skip only identical objects. Invalidate changed
actions, exact ranges and affected tree paths. Touching at least one third
of the blocks retires the tree and admission credit. Clearing retains data
and discards all summaries. A tree takes O(blocks) slots. At most 128 action
indexes are retained. Each holds up to S links and S routes, 32 recent
answers and one partial answer. Per cycle, prefix space is linear in its
length, with at most 63 powers and 16 recent whole-turn products.

## Differential checks

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with a trusted reference on
Python 3.10 or later. The checks include unhashable callbacks and values,
noncommuting contributions, offsets, `None` as both an identity and a
nonidentity result, interleaved engines, edits, cache retirement and saved
answers.

The following counts use a signed sum, a 31-state ring and 2⁶³ − 1 visits
per request. Each row starts fresh. Both engines scanned 31 items per row.

| Requests | Reference joins | Candidate joins |
|---|---:|---:|
| One cold start | 1,886 | 100 |
| All 31 starting states in order | 3,844 | 201 |
| The same start 16 times | 2,816 | 100 |

On a one-state self-loop with eight visits, both scanned once. The direct
walk used seven joins against three for the reference. Discovery, dictionaries,
slicing, allocation and cleanup also have costs. Short repeats, overlapping
stateful ranges and working sets exceeding the caches can favor other methods.
