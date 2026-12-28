# Reuse one batch of immutable work

A script that runs twice can benefit from the first run without building
an index. Keep the input and result tuples it already made. For each item
in the second batch, check one plausible position in the first. A reordering
operation can supply its permutation directly. A wrong guess costs a missed
opportunity and never determines the answer.

```python
from experiment import prepare

def title(source, prefix):
    return prefix + source.upper()

first = prepare(title, b"# ", (b"red", b"blue"))
second = prepare(title, b"# ", (b"blue", b"green"), first, slots=(1, 0))
assert second[3] == (b"# BLUE", b"# GREEN")
```

The first hint identifies the old blue title. The second points to red.
Checking the current source against red forces a new green title.

## Contract and correctness

This is a handoff between calls in one process. The caller supplies a pure
deterministic `build(source, version) -> bytes`, a bytes version and
a tuple of bytes sources. These must be exact built-in types. The method
trusts this contract to avoid a validation pass. Results are equivalent
by value and may share object identity. The version includes every
shared option or dependency that affects the output. Each source must
include any item-specific context that matters. Reordering must preserve
each item's meaning. Exclude callbacks with side effects, mutable captured
settings or dependence on hidden state.

Pass a previous result of `prepare` unchanged. Its four fields hold the
builder, version, sources and ordered artifacts. A different builder object
or unequal version forces a complete rebuild, even for the same source
tuple. The method keeps a strong reference to the builder. Replacing code
in place requires changing the version or discarding the handoff.

With matching dependencies, the same source tuple immediately gives the
same result. Otherwise item `i` tries position `i`, or the proposed integer
`slots[i]`. An out-of-range position misses. A wrong-length hint tuple is
ignored. A hit requires the exact same immutable source or an equal byte
sequence. These conditions imply equal outputs by purity. Misses use the
current arguments directly. Emitting one result for each current item in
order covers duplicates, omissions and changed lengths. An exception leaves
the previous result intact.

## Costs and when to decline

The first call adds one function call and a four-reference tuple to the
direct `tuple(map(...))`. It performs no source search, indexing or hashing.
Importing the method needs only `itertools.repeat`. There is no background
setup or persistent store. Each later job checks builder identity and the
version, which can cost a full version comparison. A changed batch probes
at most one slot per result, compares at most the candidate's byte length
on a possible content match and builds a fresh result tuple. Input and
output bytes are shared on identity hits. The previous and new tuples can
coexist during a job. Dropping the old handoff prevents a history chain.

Break-even requires the cost of skipped builds to exceed version checks,
slot selection, comparisons, tuple construction overhead and the cost of
retaining the earlier inputs and outputs. With only two jobs the first
job must still pay its entire build cost. Use `direct` for one-off jobs or
cheap operations on a short prefix. Use `compare=False` when identity hits
are useful but scanning fresh copies would be expensive. A producer that
already computes a permutation can pass it along. Building one by searching
the old batch adds work and can cost more than indexing it.

## Differential demonstration

Run `python3 -B experiment.py` and `python3 -B check.py` on Python 3.10+.
All strategies return and compare every byte of every ordered result. Counts
include the first job. The table shows calls to the underlying operation.

| Case | Jobs | Direct | Whole batch | Index | Aligned | Checked slots | Identity only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balances | 3 | 9 | 9 | 5 | 5 | 5 | 5 |
| Archive members | 4 | 16 | 16 | 9 | 13 | 9 | 9 |
| Palette lookup | 4 | 8 | 6 | 5 | 5 | 5 | 6 |
| One member once | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Append an index file | 2 | 3 | 3 | 2 | 2 | 2 | 2 |
| Reorder without hints | 2 | 8 | 8 | 4 | 8 | 8 | 8 |
| One-byte headers | 3 | 3 | 3 | 3 | 3 | 3 | 3 |

Balances aggregate signed amounts by account. Two corrections cancel, so
one input changes even though its output stays equal. Archive jobs compress
independent members, reuse a four-position export order, edit a member,
then change compression level. The palette jobs translate image tiles. One
tile is an equal fresh copy. A one-byte palette change forces both tiles
to be remapped.

The whole-batch baseline tests exact tuple equality. Aligned reuse checks
only the same position in the previous batch. The index baseline
builds a dictionary from the last job only when the source tuple changes
under the same version. It matches checked slots on all three applications
and wins on the unannounced reorder. The shared archive fixture sorts four
names once and gathers four sources for the second export. The handoff reuses those
four indices and makes eight probes. Indexing takes eight key insertions and eight
lookups there. Both strategies rebuild nine members. These counts do not
establish a time advantage.

The append case needs only three direct calls in two jobs. Reusing the
first 1,115-byte member means the compressor receives 1,121 bytes across
both jobs instead of 2,236. This costs two handoff records, one version
check and two slot probes. Conversely, comparing both 1,024-byte tiles in
the third palette job can inspect 2,048 positions to skip a single cheap
translation. Fewer calls alone can be a poor guide for fast operations.

In the header case only the last byte of each 8,192-byte source changes.
Checking equality can compare 16,384 positions to save zero builds.
Identity-only reuse avoids those comparisons. Direct access also avoids
retaining the old buffers.

## Reading the counters

`calls`, `in` and `out` record builder invocations and the lengths of their
arguments and results, excluding version bytes. A header builder reads only
the first byte. `refs` counts result positions constructed and `snapshots`
counts handoffs allocated. `versions` counts compatibility checks and
`version_bytes` bounds compared byte positions. `probes` counts candidate
positions or dictionary lookups and `hints` counts supplied positions used.

For equality methods, `key_bytes` bounds compared source positions. For the
index it sums key lengths supplied to dictionary insertion and lookup.
Python may cache hashes. `indexed` counts keys offered for insertion.
`held` is the largest logical sum of version, source and result lengths in
one handoff. Shared bytes can appear more than once. It excludes object
headers, the builder and its dependencies, transient indexing, simultaneous
handoffs, example construction and the test harness's history. There are
no elapsed-time estimates.

This combines familiar techniques from one-entry memoization, incremental
builds and reusing permutations from sorting. Python's dictionary and
`functools.lru_cache` offer useful alternatives when many positions or
older versions can match. No novelty claim is intended.
