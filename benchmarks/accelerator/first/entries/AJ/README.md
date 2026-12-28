# Reusing a batch across field changes

A list of items can recur after several unrelated requests. Many items
may read the same routing field and then take different branches. This
implementation records what each group actually read, without building
a reverse index from fields to item positions.

## What the first job pays for

A single frame runs directly, with optional duplicate removal. For a
changing job, the first appearance of a batch can start a cache entry
if its ordered tuple also occurs in either of the next two requests.
Only the item tuples are compared. All calculations see the state of
their own frame. Up to two such batches are kept in insertion order.
One-off requests bypass the cache and leave saved batches in place.

Each saved batch computes groups of 32 keys. A dictionary records the
current value on the first read of each field in a group. Further reads
hit that dictionary. Each score call receives a fresh bound lookup
method. Only the snapshot and results survive the call.

On consecutive requests for the same batch, only groups that read an
actually changed field need to run again. After other requests intervene,
each snapshot is checked against the current field values. A change
that was undone before the batch returned needs no replay. An unchanged
read trace is sufficient because the score is pure and all changing
inputs pass through the reader. By induction the same reads give the
same branch choices and result. A replay replaces the entire trace
even if the posted values stay equal.

A static job has no field edits. Checking that property can inspect
every frame header. If nearby distinct batches share four keys in their
first 16 positions, a static job starts remembering individual results.
In either mode, if fewer than three quarters of the first 32 positions
are distinct, a fresh evaluation can work on unique keys and expand
back to all positions. These rules affect work only.

## Exact ranking

Positions enter selection in increasing order. A maximum, stable heap
selection or stable descending sort gives earlier positions priority
on ties. A saved uncompressed batch can keep its ranking when every
modified group lies below the old cutoff both before and after the
edit. A group tying the cutoff is also safe if it starts after the
last winner. In either case no old winner changed and no new position
can displace one. Otherwise selection runs again. Unranked answers and
expanded duplicates preserve every position. All saved replies are
immutable tuples.

## Work and limits

In the 131-position slot example in check.py, eight full evaluations
require 1,048 scores. The groups visited for evaluation have a total
of 131, 32, 32, 32, 32, 67, 3 and 96 positions in successive frames,
or 425 scores. These counts follow from the edited positions and group
boundaries. They exclude comparisons, snapshot maintenance, output and
ranking, so they do not establish a time advantage.

The first pass pays for field storage, tuple comparisons and a snapshot
entry per distinct field read in each saved group. One changed field
requires a membership check per group on an adjacent repeat. A return
after a burst may check every recorded field. With multiple changes,
each group also pays to test set intersection. An edited reply can
require a full linear copy or selection over all positions. Heap
selection takes at most order n log k work for k above one and a full
sort takes order n log n. Static memoization can grow to all distinct
items in the job. Dictionary costs assume ordinary hash distributions.

A global switch read by every group can force complete replay. Scattered
edits may touch every group even when only a few items change. Rotations
of the list or a long delay before its first repeat can prevent admission.
Cheap scores on fresh lists can make the sampling and bookkeeping pure
overhead. No state survives a call.

The standalone checks compare exact tuple types and integers against
per-position evaluation and a full sort, including conditional reads,
equal-valued route changes, interruptions, signed large values, duplicate
keys, boundary ties and seeded mixtures of requests.
