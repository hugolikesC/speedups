# Incremental map and top k with repeated keys

Group equal keys into sorted position lists. Each group shares a final value.
For watched scores, record the fields actually read and index each field by
its readers. Apply all replacements, skip equal values and invalidate the
union of readers, including keys absent from the current layout. A surviving
calculation must follow the same branches because each previous read gives
the same answer. Rebuild dependencies on every reevaluation, even if the
final value stays equal. A separate cache shares postprocessing by raw score.

On a stable layout, a changed group writes only its occurrences into a
private vector. Contiguous occurrences use one slice assignment. Sparse key
edits first move positions between groups so a departing key needs no score.
Return a new tuple after writes and reuse the old immutable answer otherwise.

For ranking, sort one pair per group by negated score and first position.
Merge tied position lists in ascending order. With r slots left, only the
first r remaining group heads can contribute since each already supplies
one position. Repair changed heads and reuse the previous answer if every
old and new touched head ranks strictly after its last winner. All positions
of those groups then lose to the same unchanged winners. This test also
covers moves within a tie, including moves that leave group heads unchanged.

## Work and limits

For n positions and u distinct keys, building groups takes expected O(n)
work plus callbacks and dependency recording. Initial ranking adds
O(u log u) for sorting and O(k log(k + 1)) for extraction. Tuple identity
can establish an unchanged layout in constant time. Equal fresh tuples
still require O(n) comparisons. For changed tuples, compare 64-position
slices and inspect mismatching slices individually. Rebuild on length
changes or more than max(2, n // 32) edits.

Invalidation visits supplied fields, their changed reader lists and the
dependencies of dropped keys. A map patch writes affected positions and
copies n references to freeze a changed answer. List edits can shift O(n)
references per move. Repairing t touched rank heads can shift O(t u)
references, so the kernel sorts afresh when t squared exceeds u. Oversized
frames use temporary groups and direct output, with O(n log n) worst case
sorting for rank. Cheap callbacks, frequent reorders and broad changes
can make direct recomputation preferable. Bounds assume ordinary hash
behavior and fixed integer operation costs.

Each cache retains at most C entries for capacity C. The layout holds at
most C positions. With F fields and E live key to field edges, retained
entries total O(C + F + E), with E at most C times F. Set storage can
retain high water marks. A frame may temporarily add n keys and up to
n times F edges. Compaction can visit all cache entries and edges.
Zero capacity uses only frame-local memoization.

## Runtime transfer

Protect up to half of each cache for recently reused entries during
compaction. Duplicates count as reuse for source keys. Repeated identical
frames bypass cache lookup, so promote a small repeated layout once on
departure for a rebuild. This can preserve a working set through long
one-off sweeps. Repeated sweep keys can displace it, and protected keys
can crowd out a new layout. Discard a layout if any group loses its value.
The admission policy can be used independently of ranking.
