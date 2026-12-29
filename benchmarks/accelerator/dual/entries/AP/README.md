# A two-stage map for repeated items and shared intermediate values

A shelf picker turns codes such as `west/03` and `WEST/15` into the zone `WEST`, then looks up `rack 4`. Identical codes can share both calls. Different codes can still share the zone lookup.

## Choosing a route

Fewer than 24 items go straight through nested maps. For longer jobs a small sample near both ends looks for repeated raw inputs. The first four positions and four spaced positions cover every gap from 1 through 16. This catches short periodic patterns. A sample match only suggests building an index.

Grouping requires a full check for one exact eligible type and at most 4096 distinct inputs. A uniform batch needs one pair of calls. Otherwise dictionary insertion order preserves the first occurrence of every key. The dictionary then expands answers into their original positions. If grouping is declined, each item reaches preparation separately.

The remaining work uses nested maps for a short sequence. On longer sequences it starts by checking 16 actual intermediate values as they arrive. A hit needs an exact type check and a dictionary lookup. The dictionary stores a position in the growing answer list, so even an unhashable answer or a result of `None` or `False` needs no special handling.

A window with at least a quarter hits doubles the next window up to 256 positions. Fewer hits trigger a stretch of direct calls before another 16 checks. Consecutive failed windows increase that stretch from 31 to at most 255 positions. This limits bookkeeping on mostly distinct values. It can miss a burst of repeats, and even a high hit rate can cost more than a cheap finish.

## Safety and costs

Only exact integers, strings and bytes enter reuse tables. Separate intermediate dictionaries prevent mixed text and byte comparisons. Unsupported values pass to the corresponding callback directly. The current finish is resolved before preparing another item. Callback lookup errors propagate. An explicit StopIteration or a prematurely shortened map raises RuntimeError.

All tables belong to one call. The intermediate tables share a 4096-key allowance and clear together when another miss needs space. Grouping, type checks and expansion add linear work under ordinary hashing. Large keys and hash collisions can add cost. The output takes linear space.
