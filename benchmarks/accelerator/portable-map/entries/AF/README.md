# Keeping repeated blocks aligned in a single map

A run of repeating integer labels can start after a long sequence of unique labels. This map looks for repetition again at each block. If the leading label returns at distance p, the two overlapping slices separated by p must agree in full before the map uses that period.

For example, a cycle of 37 labels fits 13 whole times into 512 positions. Consuming 481 positions puts the next block at the same point in the cycle. An equal block can copy the previous answers directly. A shorter final prefix gets the same equality check. The leftover positions of a failed or incomplete match are always processed.

For irregular blocks, repeated endpoints or dictionary hits suggest sharing individual results. A new block can also seed the dictionary from the preceding block when the first key overlaps. Missing keys are evaluated in first-occurrence order. Dictionary equality handles collisions, and key membership allows both False and None as results. The map takes a direct path when it sees little evidence of reuse.

## Safety and costs

The callback must be pure, deterministic and return immutable values. Before any reuse, every input must have the same exact type, either int, str or bytes. Short and ineligible inputs go straight through the callback in order. Every callback map checks its result length because Python can treat StopIteration as normal exhaustion. A short result raises RuntimeError.

The dictionary holds at most 3072 keys. The previous and current blocks cover at most 512 positions each, including keys in the temporary miss table. All state is local to the call. The output list and returned tuple need linear space. Ordinary hash operations and bounded scans give linear expected work apart from callback and value costs.

The type pass, comparisons and slicing can outweigh savings for cheap callbacks. A repeated value inside a cycle can suggest the wrong period, and the endpoint checks can miss interior repeats. Rapidly changing keys can also cause table clears. These cases can cost additional evaluations without changing the answer.
