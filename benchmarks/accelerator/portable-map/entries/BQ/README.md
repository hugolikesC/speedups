# Local reuse for a first batch

Short inputs go straight through map. Before comparing any keys in a larger
batch, the code checks that every element has the same exact type and that
the type is int, str or bytes. Type identity keeps even custom equality on
classes out of the check. All other inputs take the direct path in order.
Every map must produce as many results as it was given keys. A short result
means a callback raised StopIteration, which becomes RuntimeError.

## Discovering repetition

An all-equal batch needs one result. Otherwise the implementation processes
groups of up to 1,024 consecutive positions. An exact repeat of the previous
group can reuse its reply. With an empty table, a group of at least 128 keys
gets a small sample of its first 16 positions and every sixteenth position
thereafter. The initial consecutive positions cover every offset within a
stride. An all-distinct sample sends just this group through map. A later
group can still pick up a burst of repetitions.

With a live table, itemgetter can gather the entire group in input order.
A missing key discards that partial lookup before any callback runs. On
the construction path, dict.fromkeys collects distinct keys in one pass.
Filtering out known keys preserves first occurrence order. The remaining
keys pass through map once, then the completed table supplies every position.
Membership checks keep False and None valid. Dictionary equality resolves
hash collisions. A one-position tail needs separate handling because
itemgetter with one key returns the value itself.

## Costs and limits

Between groups the table holds at most 3,072 keys. Even if all 1,024 new
keys differ, the combined working set fits 4,096 keys. Crossing the lower
limit keeps only the current group for the next lookup. Storage also covers
the output, a temporary output list and bounded group buffers. All reuse
ends with this call.

Unequal run lengths can still share a table across boundaries. A short
burst between sample positions can go unnoticed. Mostly unique groups,
frequent table turnover, costly hashing and very cheap callbacks can make
the type scan, copying and dictionary work outweigh the calls avoided.
