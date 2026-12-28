# Ordered categorical rules

The rule index transfers to tariffs, map layers and first-match routing when
each record supplies all fields before the first action. Its main limitation
is the work left after filtering. Records matching most rules still require
ordered output. A scan can also stop at an early route before an index has
recovered its setup cost.

The competitor assigns the highest bit to the earliest rule. For each
category, the union of requirements for all *other* values excludes exactly
the incompatible rules, including contradictions. Prefix and suffix unions
build those exclusions. An edit opens a band of wildcard bits and intersects
it with each new condition. Short intersections use fixed groups of fields.
Repeated lanes are harmless because intersection is idempotent. Routing
reads the first action from the bit length. Pricing consumes bits in order.

For painting, equal surviving rule positions and equal starting width imply
the same immutable stroke tuple. The competitor reuses that tuple until the
next edit, even for records that differ in irrelevant fields. This adds a
dictionary lookup for each nonempty result and retains one entry per distinct
mask and width until invalidation. If widths or matches rarely repeat, that
cost buys little. Large insertions into wide domains can also favor rebuilding
the index because each inserted test here updates its entire column.

In the two dense repaint jobs, independent enumeration found 3,248 and
3,176 output strokes across 96 records each. Sharing by mask and width
required constructing 1,187 and 1,191 stroke pairs respectively. In the
sparse jobs it saved just 16 of 167 and 19 of 165 pairs across 128 records
each. These counts leave matching, index maintenance and all answer slots
in place.
