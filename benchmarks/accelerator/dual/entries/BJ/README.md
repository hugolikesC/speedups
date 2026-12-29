# Reuse in a two-stage map

A stock labeler takes the shelf code before a slash and converts it to
uppercase. It then inserts a dash and pads the shelf number. The records
`a7/blue` and `A7/gray` both prepare to `A7`, so one formatting step can
supply `A-07` for both positions. An exact repeat of `a7/blue` can skip
both steps.

## Choosing how much to save

For at most eight items the only saved answer is the first one. An equal
input or equal intermediate can use it. A pair can return its two answers
directly without allocating a list or a dictionary. This keeps setup small
and misses repeats unrelated to the first record.

Larger jobs use independent blocks of at most 4096 positions. A prefix
roughly proportional to the square root of the block length contains a
number of candidate pairs proportional to that length. If a repeat appears
there and the entire block has one eligible type, an insertion-ordered
dictionary selects the first occurrence of each input. Filling its values
and looking up the original positions restores order and multiplicity.

Preparation is lazy. Each intermediate gets its answer before the next
preparation starts. If the first intermediate is eligible, a second
dictionary stores answers for its exact type. If a whole prefix consists
of distinct values of that type, the rest go through direct map. This
decision uses work already required for the answer. With an ineligible
first intermediate the block uses direct finishing throughout.

## Guarantees and limits

Only exact integers, strings and bytes can be keys. Each dictionary uses
one exact type, so text and bytes never meet in a comparison and booleans
cannot alias integers. Output values can be unhashable. Callback errors
propagate. A length check detects premature map exhaustion from a callback
raising StopIteration and reports RuntimeError.

Each stage holds at most 4096 distinct keys. The result and its assembly
use linear space. A distinct prefix can hide later repetition, and values
crossing a block boundary may need another evaluation. Cheap functions,
large keys and collisions can make dictionary work more expensive than
the calls it avoids.
