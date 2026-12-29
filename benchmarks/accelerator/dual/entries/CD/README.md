# Reusing intermediate values in an ordered batch

Suppose a packing list gives item counts. The first function rounds each count up to whole cartons of twelve. The second produces the label. Counts 2 and 12 both need “one carton”, and 13 needs “2 cartons”. Even if every count differs, several positions can share a label.

## Choosing where to reuse

A block contains at most 4,096 positions. Blocks shorter than 64 use two nested maps directly. A longer block starts with a short sequence of actual requests, roughly the square root of the block length. Each request already supplies its final output. A repeated input can skip both functions. A repeated intermediate can skip the second.

If neither stage finds a repeat, blocks of at least 256 positions use direct maps up to the midpoint and check a second sequence there. Without evidence of reuse the remainder also takes the direct path. Otherwise each active stage continues indexing the exact type with the most observed hits. When only intermediates repeat, the input stage runs through map without input lookups.

## Correctness and limits

Each dictionary maps a key to an output position. A hit refers to a completed answer because each position finishes before the next starts. Under pure deterministic callbacks equal keys at the same stage give interchangeable answers. No answer needs to be hashable, truthy or distinguishable from a missing entry.

Only exact integers, strings and bytes enter separate dictionaries. Every lookup checks the type first. This keeps text and bytes apart even when their hashes match and bypasses booleans, subclasses and arbitrary objects at that stage. Dictionary equality resolves collisions within a type.

A callback raising StopIteration can end a map early. Before continuing past a mapped region the loop checks its output length and raises RuntimeError on a short result. Explicit calls also translate StopIteration. Other exceptions propagate immediately.

Each stage indexes at most one key per position and drops its tables at the block boundary. The output list and final tuple take linear space. Short sequences can miss long cycles, an early repeat can precede a stream of new keys, and reuse across blocks is lost. Hashing, allocation and type checks may outweigh inexpensive callbacks.
