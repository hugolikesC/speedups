# Sharing byte filters through a tree of smaller streams

A source byte can emit one byte or nothing in each of several ordered
outputs. Think of a renderer exporting a palette index and three color
channels for each material. Two costs matter here. Many filters scan
the same long stream, and a filter can create a temporary stream just
to translate it again.

`improved(payload)` builds a projection tree for one immutable input.
It uses the catalog hierarchy of `competitor` and the checked output
reuse of `optimized`. It also creates intermediate selectors that no
output requested and can use one field to supply its siblings even
when their selectors are identical. All construction happens per call.

## Narrow the source before scanning many times

Start with the layer or line selectors. Split a long list into three
nearly equal lists, using two pairs for four selectors. For each list,
form the union of codes wanted by its children. Removing every other
code preserves each child's ordered input, including duplicates. This
works for overlapping selectors as well as partitions.

For r children and a predicted retained fraction p, filtering once
and reading that result r times costs 1 + rp full scans in the model.
Try this when 1 + rp is less than r. Estimate p from catalog entries,
preserving their multiplicities when codes have been renamed. Recurse
with the smaller input when accepted, or the original input for that
branch otherwise. Station selectors with the same active codes share
a group. Sorting these groups by size puts sparse selectors together.

For G disjoint equal-sized selectors covering the alphabet, at most
three scans per level suffice down to groups of at most four. Each
accepted split has disjoint children whose lengths sum to at most
their parent's length. A pair within four equal groups can bypass the
extra union scan and go straight to the two leaves. Thus selecting the
groups takes O(N log(G + 1)) input visits for N bytes, versus GN for
flat filtering. The alphabet limits G to 256 in this implementation.
Additional output translations still cost work. With overlapping
selectors a byte can enter several branches.

## Which required result can replace a temporary stream?

Suppose a layer maps source codes 2 and 9 to local index 7. If their
material and all their channel values agree, the index stream retains
everything the children need. If they disagree, keep the original
filtered codes. For print lines the check includes every station's
skip value 255. A table mapping emitted names to a child's values
must reproduce that entire column on the selected codes. This exact
round trip rejects conflicting aliases.

Among fields sharing a selector, discard duplicate columns temporarily.
Choose a column with the largest number of distinct emitted bytes.
If any single column determines all the others, this choice works.
To see why, group selected codes by their complete vector of requested
values. Every column is constant on each group. A sufficient column
has as many distinct values as there are groups. A column tied for
that maximum therefore separates all groups as well. One round of
verification suffices. On success, fuse filtering with that output
and derive the others from it. On failure, filter raw codes once.
Restore duplicate fields and all result positions in request order.

## Chains and repeated data

For alarms the ordered excess streams already form a chain. As in
`competitor`, advance by the difference between sorted distinct limits
and restore request order. Limit 255 only needs the count of the
largest possible remaining value. Limit 256 is empty.

All these projections respect concatenation. A short prefix search
proposes a repeating tile. The length must divide the input length
and a full shifted byte comparison must agree before projecting one
tile and repeating its outputs. A missed period loses an opportunity.
The search is bounded to a prefix of order sqrt(N) log(N) bytes,
with up to N more bytes for verification. Output expansion still
writes the requested bytes.

The same method fits a packet of indexed warehouse events that must
be exported in order by aisle, with separate streams of action codes
and package classes. Decisions must depend only on the current code.
A stateful rule such as dropping consecutive duplicates would break
the concatenation argument.

## Checks and limits

Run `python3 -B check.py trial.py competitor.py` with the two trusted
source files. All six implementations matched a scalar oracle on 240
jobs, including 216 small alias combinations. A separate diagnostic
repeats the larger examples with a bytes subclass that sums input
lengths of stream translations and counts. It checks the contents
again. The table reports these logical input bytes.

| Job | Seed | Input | Optimized | Competitor | Improved |
| --- | --- | --- | --- | --- | --- |
| Alarms | 1 | 49,152 | 253,094 | 253,094 | 253,094 |
| Alarms | 2 | 49,152 | 214,709 | 214,709 | 214,709 |
| Graphics | 1 | 49,152 | 737,280 | 786,432 | 577,462 |
| Graphics | 2 | 49,152 | 737,280 | 786,432 | 577,465 |
| Print | 1 | 49,152 | 786,432 | 835,584 | 764,549 |
| Print | 2 | 49,152 | 786,432 | 835,584 | 760,937 |
| Conflicting programs | 1 | 8,192 | 425,984 | 139,264 | 137,866 |
| Conflicting programs | 2 | 8,192 | 425,984 | 139,264 | 137,061 |
| 64 lines | Synthetic | 1,282 | 85,884 | 85,894 | 17,262 |
| Skew | Synthetic | 1,201 | 6,005 | 7,206 | 8,407 |

The skewed job uses four sparse selectors whose intersection contains
every observed byte. Both intermediate filters copy the entire input.
This is a loss. The alarm rows tie on projection visits and still pay
for the tile probe. Print savings can be small enough for setup to
dominate. Counts exclude probes, table construction, sorting, temporary
allocation, output writes and release. They establish no elapsed speed.

Each lookup table occupies 256 bytes plus object overhead. Selector
unions process at most 256 code entries per selector per level.
With F fields, table and selector storage can reach O(256 F), plus
the outputs and temporary streams along the active recursion path.
Small inputs can favor the simpler flat implementation.
