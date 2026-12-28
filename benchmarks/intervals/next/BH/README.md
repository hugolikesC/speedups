# Shared cycle powers and lazy range summaries

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
implements the trusted-input interval operations. It needs the original
split law, pure callbacks, immutable data, valid integer states and ordered
associative joins with a two-sided identity. It provides no validation or
reentry checks. The base class is unused. Each instance starts with the
input tuple and empty caches.

## Repeating one position

A fixed position and incoming state determine exactly one successor. Small
counts use lazy binary lifting. The first run of at least eight steps and
at least the declared state count activates a walk until a state repeats
or the walk meets a known route. Each visited state stores its distance
and ordered contribution to a chosen cycle entry. Each cycle stores its
prefixes and a single ladder of powers of a complete lap from that entry.

For example, the states A, B, C in a cycle may emit x, y, z respectively.
With A as the entry, eight steps from B emit yz followed by two copies
of xyz. Moving yz to the other end would require commutativity. The walk
to the entry, complete laps and remaining prefix always occur in that
order. A request ending before the entry still uses short jumps.

For S states and a cold long count N, this takes O(S + log N) step scans
and joins combined. Lifting every reached state separately can need
O(S log N) compositions. Other starts in the same component share the
lap powers. Each cycle retains at most 16 recent composite lap counts.
Up to 128 states use direct row addressing. Larger spaces allocate rows
only when visited. At most 128 positions are retained in insertion order,
reduced to keep at most 4,096 possible rows when S permits, with a minimum
of one position. Per position the worst case is O(63S) summary entries.
Contribution sizes and the cost of joining them are additional.

## Ranges and edits

A small extension of the last computed interval can append one new scan
when the left endpoint and incoming state match. A stateless interval can
also grow left by prepending. The engine keeps up to 64 exact range replies.
For long misses a bitmap tracks covered blocks. A flat segment tree starts
when at least two blocks and at least a third of the requested whole blocks
have already been covered. Leaf width grows if needed to cap the directory
at 8,192 leaves. Nodes store a single pair, direct slots through eight
states, or a dictionary that restarts on its ninth distinct state.

Nodes combine adjacent children with the left exit state passed to the
right. A warm range needs at most two edge scans and logarithmically many
nodes. Cold misses can still scan the entire range. The first nonempty
edit batch copies the tuple to a list. Edits commit in order and retire
affected point records, exact range replies and affected block paths.
Changing at least half the blocks drops the tree and coverage history.
Clearing retains only current data and configuration.

## Check

Run `python3 -B check.py /path/to/interval.py` with a trusted reference.
The diagnostic counts positions passed to scan and calls to join, excluding
index setup, allocations, cache operations and callback internals.

| Input | Reference positions / joins | Candidate positions / joins |
|---|---:|---:|
| All 31 starts on a cycle, 31 times 2^40 steps each | 31 / 1488 | 31 / 198 |
| Left extensions from length 32 to 193, one state | 1585 / 540 | 193 / 161 |
| Right extensions from length 32 to 193, five states | 1425 / 467 | 193 / 161 |
| Two passes over 65 starting states on one 64-item range | 4224 / 455 | 8320 / 903 |

The last case exceeds both range caches and forces repeated rebuilding.
Many cold positions, expensive stored prefixes or a large declared state
space with short actual cycles can also erase the benefit.
