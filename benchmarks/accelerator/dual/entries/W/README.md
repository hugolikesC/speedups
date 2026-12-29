# Reusing the second stage as repetition changes

A print job carries a run identifier and a label width. Different jobs can
ask how many 38 mm labels fit across the same 200 mm sheet with 2 mm gaps.
The first stage extracts the width. The second computes
`(200 + 2) // (38 + 2)`, giving five labels. A later job with that width
can reuse the answer even if every job identifier is unique.

## Choosing when to index

The mapper prepares each item once. Batches shorter than eight use nested
maps. Longer batches start with up to 16 items in the indexed loop. When
at least one in eight positions saves a call, the next indexed stretch grows
up to 256 items. With few hits, the mapper uses nested maps over an intervening
slice. Consecutive stretches without hits extend that gap up to 255 items.

The dictionary survives these gaps. The mapper checks again after each gap
and shortens gaps as it approaches the end. Even one hit after a gap earns
another indexed stretch. This lets it discover new repetition after an
initial run of distinct values. Decisions use completed work only. No
callback runs for the sake of sampling.

## Exactness and cost

Separate dictionaries for exact integers, strings and bytes store positions
in the output list. A hit copies an earlier answer without testing the
answer itself. This works for false values, None and unhashable results.
Other prepared types always go directly to the second stage. The raw input
is never used as a key. Each result is resolved before preparing the next
item. A callback raising StopIteration becomes a RuntimeError, including
when a nested map would otherwise terminate early. Other errors propagate.

All three dictionaries clear together before a new entry would exceed
4,096 keys in total. They are local to one call. The output list and its
final tuple need linear space. Indexing adds work for cheap callbacks or
rarely repeated values. Repetition confined to an unindexed slice can go
undetected, and clearing the dictionaries can discard frequently used
answers. Neither decision affects correctness.
