# Two direct-mapped tables for an ordered transformation

A packing list gives the number of pieces in each order. The first function
rounds up to whole trays of twelve. The second formats labels such as
`2 trays`. Orders of 13 and 24 pieces need different calculations but share
a label. Another order of 13 pieces can reuse the complete result.

## Selecting the keys

Jobs shorter than eight inputs run directly. For larger jobs the first and
last sixteen inputs, or the whole tuple if shorter, give a small sample. The
first repeated eligible type and value in this sample selects the type for
the input table. Without a repeat the loop skips that table. Sampling calls
neither function.

The second table starts on the first eligible value returned by the first
function. This works even for entirely distinct inputs. Each table handles
one exact type for the rest of this job. Other types bypass that table. Only
plain integers, strings and bytes qualify. Type tags in the sample and exact
type checks in the loop keep bytes and text separate, and keep booleans and
subclasses out. Opaque values never enter a key comparison or hash.

## Checking a hit

A masked hash selects one slot. The input table stores an earlier position,
so the original tuple supplies the comparison key and the output list
supplies the answer. On a miss the slot takes the current position. The loop
resolves its result before processing another input.

The second table stores keys and answers in parallel lists. Every slot
starts with the first eligible pair. A hit requires equality with the stored
key, even at initialization. No answer doubles as an empty marker. Each
miss replaces one pair. Collisions can cause repeated work but cannot
substitute another key's result.

Each table has at most 4,096 slots and lasts for one call. Frequent hash
collisions, changing types or few repeats can make direct calls preferable.
The sample can miss a repetitive middle or select a type seldom used later.
Function errors propagate in evaluation order. A callback raising
StopIteration produces RuntimeError with the original exception as its cause.
