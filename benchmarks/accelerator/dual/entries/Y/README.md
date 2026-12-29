# Reuse the first finished position

A shelf identifier can include an aisle and a two-digit bin number. For bins 1401, 1402 and 909, integer division by 100 gives aisles 14, 14 and 9. All three bin identifiers differ. The first two can share the formatted sign "Aisle 14".

The processor prepares every item in order. It keeps a separate dictionary for each exact intermediate type it can reuse, namely integers, text and bytes. It saves the active dictionary method across consecutive values of the same type. This keeps text and bytes apart even when their hashes agree. Every other type goes straight to the second callback, including booleans and subclasses.

Each dictionary maps a value to a position in the output list. While space remains, setdefault looks up a key and records the current position on a miss in one operation. A stored position must be earlier, so the current position signals a miss. A hit copies the finished answer from that earlier position. Even an unhashable answer needs no inspection. Each result is resolved before the next input. Callback errors propagate, with StopIteration converted to RuntimeError.

## Bounded storage

The dictionaries share a limit of 4096 keys. If a count shows r free slots, the next r positions can add at most r keys. The processor defers counting until the first miss at or beyond that point. A full cache switches to read-only lookup. On the next miss it clears the largest dictionary before inserting. This releases at least a third of the entries without tracking recency.

There is no input index. Each call builds its own tables and a linear output list for the final tuple. Frequent repeats can save expensive formatting. Distinct values pay for lookups and insertions without saving a callback. Colliding hashes can increase lookup work, frequent type changes require more dispatch, and eviction can discard popular entries. Repeated raw inputs still pay for preparation.
