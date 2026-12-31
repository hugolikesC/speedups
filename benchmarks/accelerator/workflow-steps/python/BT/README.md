# Signed costs across merging walks

Short walks run directly. An isolated long walk uses doubling checkpoints to detect cycles in constant space. Before indexing, other requests can use that method within a combined budget of n steps.

The index appends each new stretch of states to a list with prefix sums. A stretch ends at its own cycle or joins an earlier stretch. Distances and signed costs to a designated cycle entry extend across joins by addition. Subtracting the destination's remaining cost gives a partial walk's cost. Beyond the entry, division counts whole turns and a prefix difference covers the remainder.

Each stretch stores one shortcut. Combining two equal blocks with a joining edge produces blocks of 1, 3, 7 or more joins. Skipping complete blocks and splitting a partial block takes logarithmic time. With m requests, worst-case work is O(n + m log(n+1)) and space is O(n + m). An indexed walk can expose a long unused tail.
