# Local admission for editable interval reductions

The engine serves one request at a time. It accepts the trusted Interval
contract. Scanning adjacent pieces in order must give the whole scan when
the second piece starts in the first piece's outgoing state. The contribution
join must be associative with a two-sided identity. Callbacks must be pure
and total on valid inputs, and items and replies immutable. Callers must
supply valid indices, states and batches without reentry.

## Range policy

An exact reply cache holds up to 128 range and entering-state keys. On a
miss, consider the complete blocks of the request, including a short final
block if the request ends at the array boundary. Keep two recent ranges of
at least two blocks and one contiguous region of previously indexed blocks.

Find the largest single overlap with one of those regions for the same
initial state. Build or reuse a tree only on that overlap, and only when
it covers at least two blocks and at least half the requested complete
blocks. Scan either remaining fringe in one call. Thus a shift into an
unrelated region can immediately use a single direct scan, even after many
requests in a region that justified indexing.

The tree stores one entering state and result per visited node. A hit
requires the actual state at that node. The region records only select
work and cannot authorize an answer. Child scans use absolute offsets,
and the left child supplies the state of the right. The same rule combines
the fringes with the tree. No contribution is compared or inverted.

## Edits and repetition

The first nonempty edit batch copies the input tuple. Writes proceed in
order, skipping only identical objects. Changed positions retire their
repetition data. Changes clear exact range replies and invalidate tree
paths from affected leaves. Every cached parent requires both existing
children, so a missing entry ends that walk. A batch touching at least
one third of an admission region drops its evidence. The same fraction
of the full array drops the tree and all range evidence.

With one possible state, consecutive batches confined to the same block
can use a different decomposition for recurring whole-array queries.
Store the two outside reductions and rescan just the changed block.
Either outside piece can be empty. An edit elsewhere discards this split.
For multiple states the middle could change the suffix's input state.

For repetition, memoize single steps by position and state. Short runs
through four visits need no new path index. Longer runs extend the state
trajectory until the requested length or the first repeated state. This
gives a transient followed by a cycle. Fold the cycle from identity if
there is a transient. Double only whole cycles, combine their powers in
order and append the residual prefix of the cycle. The previous total
through complete cycles can serve a longer request when the difference
needs fewer powers. Every step uses the same original position.

## Limits

With B blocks, the sparse tree holds O(B) entries. Building an overlap
of m blocks costs O(m) node work plus scanning those blocks. A warmed
overlap with matching states takes O(log(B+1)) node work plus its fringes.
Sparse invalidation walks at most one path per changed block. Dictionary
costs are expected. Clearing entries pays their release cost.

For S states and c repetitions, a new trajectory needs at most min(S,c)
one-step scans and O(min(S,c) + log(c+1)) joins. Each visited position
retains at most S single steps and 16 trajectories, each storing O(S)
prefixes and up to 63 powers. These are entry counts. Large contributions
can dominate storage and join cost. States that alternate, churn between
starting states or a large edit immediately after admission can waste work.

Run `python3 -B check.py /path/to/interval.py` with the reviewed reference
module and Python 3.10 or later. The checks use opaque noncommuting
contributions, absolute positions, retained replies, duplicate edits,
empty ranges, independent instances and closed forms for long runs.

## Reproducible work counts

Each cell lists scan calls, items passed to scans and contribution joins.
The two columns use the same requests. Checks on the answers are outside
the counters.

| Request stream | Interval | Candidate |
|---|---:|---:|
| 12 separate ranges after relocation | 384 / 3072 / 384 | 12 / 3072 / 0 |
| 24 edits and full queries | 535 / 8368 / 709 | 25 / 8368 / 23 |
| 24 interleaved ranges | 236 / 3248 / 320 | 24 / 12288 / 0 |
| One run of 2⁶³ − 1 visits, cycle length 61 | 61 / 61 / 3596 | 61 / 61 / 148 |

Relocation counts only the new phase after two initial overlapping calls.
The edits all touch one position. Interleaving three distant moving windows
defeats the two recent ranges before an index forms. Direct scanning then
visits more items than the reference. Counts omit bookkeeping, copying,
allocation and differences in the cost of individual callbacks.
