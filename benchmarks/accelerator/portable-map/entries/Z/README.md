# Reconstructing a repeated batch in input order

Short inputs go straight to a map. Before any key comparison or hashing,
the longer path checks the entire tuple for one exact type, either int,
str or bytes. The check compares type objects by identity. A single
unsupported item anywhere sends the whole input through the ordinary
map in order. A callback raising StopIteration would truncate that map,
so the direct path checks the output length and raises RuntimeError.

## Choosing work per block

Each block contains at most 2048 positions. An exact repeat of the previous
block can reuse its result. When the endpoints are in the previous table,
an itemgetter tries to gather the full answer by key. A missing middle key
ends that attempt before any callback runs. A uniform block can also use
one result repeated throughout.

For the remaining blocks, a sample from the beginning, middle and end
plus a count of the last key can suggest direct mapping. The decision
starts over at each boundary, so a long unique prefix cannot disable
grouping for every later block. Even after grouping, a nearly unique
block with no previous table may take the direct route.

Grouping uses dictionary insertion order. Each distinct key either has
a previous value or receives a callback in order of first occurrence.
Membership tests leave False and None available as ordinary answers.
Only the dictionary lookup attempt catches KeyError. Callback errors
propagate, with StopIteration converted to RuntimeError.

## Rebuilding positions

Suppose a block has d distinct keys. If the suffix starting at d equals
the prefix of the same length, every position at or beyond d repeats the
one d places earlier. All d distinct keys must therefore occur once each
in the first d positions. The ordered dictionary values are one complete
cycle. Tuple repetition and a partial final cycle reproduce every position.
This also works for integer sequences with gaps or negative values.

Otherwise itemgetter requests the original keys, including duplicates,
from the completed dictionary in order. A single key is handled separately
because itemgetter would return a scalar.

## Costs and limits

At most two tables of 2048 keys coexist during replacement. The previous
block, its reply and temporary slices take bounded space. The output list
and final tuple take space proportional to the number of positions.
Scanning and reconstruction take linear work with ordinary hash costs.
Long keys or colliding hashes can make comparisons and grouping expensive.

The sample can miss repetition between its windows. A partial lookup can
fail late. Evicted keys can require another evaluation, and changing
blocks of mostly unique items may pay overhead for little reuse. Even
the exact type scan can outweigh the work saved for a cheap callback.
