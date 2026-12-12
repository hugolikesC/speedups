# Grouped masks for nested questions

This C11 extension adapts the [checked masked engine](../../masked/queries.c).
Use `engine = _fastqueries.make(initial, count, compute)` and
`engine.apply(edits, requests)`. It implements the [checked contract](../../../../../docs/nested.md)
on GIL-enabled CPython 3.10+ for macOS and Linux. The callback can read inputs
and ask smaller questions along paths of at most 24 questions.

Pass a tuple of initial inputs, a nonnegative question count and a pure
`compute(q, read, ask)` callback. Each batch takes a dictionary of indexed
replacements and a tuple of question numbers. The result tuple preserves
order and duplicates. Use plain integers from −10¹⁸ to 10¹⁸, strings,
bytes or `None` as values. Booleans and subclasses are excluded.

Validation precedes edits. If computation fails, the inputs stay committed
and the whole answer cache is discarded. `engine.clear()` also drops the
cache and keeps the inputs. The API has no unchecked mode.

## Filtering changes

Up to 1,024 inputs use exact bits. For wider tables write an input index as
`1024 * page + offset`. Split the offset into a column `offset >> 4` and a
group given by the XOR of its three hexadecimal digits. This spreads nearby
indices across 16 groups. The column retains the upper six offset bits, so
the group recovers the missing four. The page tag is the XOR of all the
hexadecimal digits of the page number.

Each group uses 64 column bits and 16 tag bits. A read sets one of each.
The parent inherits both sets even on child cache hits. A miss builds fresh
sets regardless of whether the answer changes. An edit can invalidate an
answer only if **both sets intersect the changes within the same group**.
Every real dependency change satisfies that condition. For one changed
batch, bit intersections suffice. For a longer gap the engine checks the
last change of each relevant bit since validation. The two clocks can
differ. Overwriting one clock cannot hide a real change.

In the first 16,384 slots the group, column and tag identify one input exactly.
The aligned check requests 256 single-input answers spread over 16 pages.
Updating 16 positions on one page recomputes only those 16 answers. A
single modulo-1,024 mask would flag all 256. These are callback counts.

False positives remain. For a read of 0, edits to 1024 and 17 can supply
the matching column and tag separately. Beyond 16 pages different page
numbers can share a tag, for example 1 and 16.

## A bound on calls

Assume successful batches, identical whole-cache resets and deterministic
read and child choices for equal values. The number of calls to `compute`
for each question in every completed prefix is at most the count under
the original modulo-1,024 rule.

Expand all requested computations logically, including skipped children.
Every reached question has an original-engine computation whose transitive
offsets have gone untouched since that computation. This holds on a miss
by induction over children. On a hit the parent's unchanged offset union
extends the same guarantee to all skipped descendants.

For a grouped computation of question `q` at batch `t`, take its latest
original computation at `s <= t`. Suppose the previous grouped computation
was at `u`. If `s <= u`, then `q` had the same path throughout this interval
and no offset change could trigger a grouped miss at `t`. Thus `u < s <= t`.
The first grouped call also has a match. These matches are distinct between
resets. Individual misses can move between batches. The bound gives no
wall-time guarantee.

## Cost and checks

A wide entry uses 20 mask words and occupies 192 bytes on a typical 64-bit
build, up from 160. The engine uses 1,296 change timestamps. A single-group
child needs only two mask word unions. Dense dependencies can touch every
group, and broad updates can leave little reuse to offset the extra work.

From this directory in the source tree, use a matching C compiler and
Python headers. The builder reads the source beside it, so copy both to
a new directory. The checker compares answers with a bottom-up tree and
verifies the call matching above against an eager offset model. For an
existing trusted library, pass its path as the only argument to `check.py`.

```sh
folder=$(mktemp -d ./local.XXXXXX)
cp queries.c ../../masked/build.py "$folder/"
binary=$(python3 -I -B -S "$folder/build.py" "$folder/out")
python3 -I -B -S -bb -X dev check.py "$binary"
```
