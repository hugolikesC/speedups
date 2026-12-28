# Sharing conditional dependencies across a stream

`make(score, post, initial, k, capacity)` creates one independent stream.
Each `apply(items, changes)` updates the private fields first and returns
a tuple of final values or the winning positions. Equal scores favor
earlier positions. A plain stream uses `initial=None`. An empty field
dictionary still selects the two-argument score callback.

## Record reads once per path

On a watched cache miss the reader adds the field name to one reusable
dictionary and returns its current value. The dictionary records first
reads in order and collapses repetitions. After the call the recorder
uses the tuple of names to find a group, appends the item key and clears
the dictionary. Keys that read nothing need no group.

Every key has its own final value. Only invalidation is shared. If none
of the fields a key read has changed, determinism gives the same first
read, the same next decision and so on through the result. Any changed
field in a path retires that whole group. A subsequent evaluation records
the new path even if the answer stays equal. For example, switching to
an equal-valued alternate input can change which future edit matters.

When at least half the fields change, the processor checks the paths
directly and discards the reverse index. The first sparse edit also checks
paths once and links the survivors to their fields. Later sparse edits
follow just the links of changed fields, deduplicate affected groups and
unlink each retired group once. No-op replacements do not invalidate
anything. Newly observed paths join an active index immediately.

This split is transferable to a general runtime. For example, 300 keys
with the same three-field path need three reverse subscriptions and one
list of 300 keys. Rebuilding one subscription per key and field would
require 900 links. A series of broad rewrites can skip building those
links altogether.

## Repairing a repeated frame

An equal ordered input with no expired entries can reuse the previous
tuple. When the expired key count is at most a quarter of the frame
length, a lazy index maps each item to all its positions. Only expired
keys still present need evaluation. Full replies copy the old tuple
into a list on the first actual value change and patch all affected
positions before publishing a fresh tuple.

For ranked replies the previous last winner defines a boundary using
both score and position. If a changed key stays strictly behind it, the
key cannot matter. Otherwise the processor considers old winners and
the first k copies of each potential challenger. Later copies already
have k equal earlier copies ahead of them. Unchanged losers still trail
the old boundary. A candidate result is therefore conclusive if its
last winner reaches or beats that boundary. If the boundary falls or
the candidate set exceeds a quarter of the frame, a full stable ranking
resolves the frame.

## Cost and limits

Each stream separately bounds the item-to-final-value cache and the
score-to-post-value cache. On overflow it favors current item keys and
recently inserted post inputs. Item eviction filters the path lists and
drops the reverse index. The ordered frame and position index survive
only for inputs fitting the capacity. Zero capacity keeps only the field
state between calls, while still sharing work within a frame.

For F fields and capacity C, live storage is O(F + C + D) references,
where D counts distinct field names summed over retained paths and can
reach FC. Temporary indexes may include every distinct input and read
path in the current frame. Recording and hashing a path takes work linear
in its reads. An indexed sparse update visits the supplied changes, the
affected reverse links, the fields of retired paths and their keys.
A broad update can visit all D dependencies. These bounds assume ordinary
dictionary costs. Large integer operations depend on operand size.

For n positions, checking ordered equality, gathering values or copying
a changed reply may each take O(n) work. Full ranking can take
O(n log n), with a linear maximum search for one winner. Unique paths,
frequent evictions or cheap callbacks can make tracking cost more than
fresh evaluation. The thresholds are heuristics and affect work only.

Run `check.py` with Python 3.10 or later. It compares complete results
with fresh evaluation, including branch changes, repeated reads, cutoff
ties, empty inputs, large integers, saved replies and caller-owned data.
