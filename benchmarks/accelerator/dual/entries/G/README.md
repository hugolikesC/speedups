# Reusing intermediate values on the first request

`run(prepare, finish, items)` processes a tuple in order. Both callbacks must be pure and deterministic. Equal values of the same exact primitive type must be interchangeable, and results must be immutable.

For example, number seats from one with four seats per row. The first stage computes `(seat - 1) // 4`. The second formats the corresponding row label. Seats 1, 2, 9, 5 and 3 produce Row 1, Row 1, Row 3, Row 2 and Row 1. The last seat can use the label from the first seat even though their numbers differ.

## Lookup policy

An adjacent repeat of an eligible input can reuse the preceding output and skip both stages. Otherwise the function prepares the current item before deciding whether to call the second stage. It resolves that answer before preparing another item.

The first eligible intermediate needs just its value, answer and output position. A run of equal intermediates can use that answer without hashing. When a different eligible key arrives and more work remains, the function indexes output positions in a dictionary. A return to an earlier key switches the next lookup to the dictionary first. On admitting a new value the function goes back to checking the last value first.

Only exact integers, strings and bytes qualify. Separate dictionaries prevent cross-type comparisons. Other values pass through their stage without any key operations. Storing output positions keeps the code independent of result types, including unhashable answers, `None` and `False`. Callback errors propagate directly, with `StopIteration` converted to a chained `RuntimeError`.

The index holds at most 4096 distinct keys across all types. Once full, it lets one unknown key pass through without eviction. Misses at two adjacent input positions restart the index. This preserves a working set through an isolated outlier, but spaced-out misses can delay adaptation. The index and output list belong to one call. The return tuple copies the result references.

Tiny callbacks and mostly distinct values can make dispatch and dictionary work cost more than recomputation. Nonadjacent raw duplicates still run the first stage. Repeated results after the first stage offer the most opportunity when the second stage is expensive.

Run `python3 -B -S -bb check.py` for examples, exhaustive short mixed sequences, callback ordering and failures, hostile objects, collisions and changing working sets.
