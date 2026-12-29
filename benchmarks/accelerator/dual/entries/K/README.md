# Sharing completed answers in a two-stage batch

`run(prepare, finish, items)` processes a tuple in order. Both callbacks
must be pure and deterministic. Values must be immutable, and equal values
of the same exact primitive type must be interchangeable. Empty and
single-item batches skip index allocation.

For example, packing slips `A/9`, `B/3`, `C/9` and `A/9` list piece
counts after the slash. A tray holds six pieces. Reading the count and
rounding up to whole trays gives `(2, 1, 2, 2)`. The third slip reuses the
answer for nine pieces. The fourth can skip reading the count as well.

Each stage has separate dictionaries for exact integers, strings and byte
strings. A type identity check keeps the current dictionary active during
homogeneous stretches. On a type change only the three eligible built-in
types can reach a dictionary lookup. This keeps text and bytes apart and
avoids comparing or hashing subclasses, booleans and arbitrary objects.
An unsupported input can still produce a reusable intermediate.

Each dictionary maps a key to an output position. A single `setdefault`
returns either the current position or an earlier one. Earlier positions
already have answers because each row finishes before the next starts.
Even `None`, false values and unhashable results need no special marker.
A callback failure stops the batch. Callback `StopIteration` becomes
`RuntimeError` and other exceptions propagate unchanged.

The input dictionaries hold 128 entries per type and the intermediate
dictionaries hold 1024 per type. On overflow only that dictionary is
cleared, retaining the new key. Including the triggering entry, at most
385 input keys and 3073 intermediate keys are indexed. Memory also depends
on key sizes. An output list is converted to a tuple at the end. All
indexes are local to one call.

If an input dictionary overflows after 128 positions without an input hit,
the next 512 rows skip input lookups. Intermediate lookups continue, so
distinct inputs can still share answers. This policy can miss a sudden
burst of repeated inputs. Large cycles can also lose entries at resets.
For inexpensive callbacks or mostly distinct intermediates, maintaining
the dictionaries can cost more than direct evaluation.

Run `python3 -B -S -bb check.py` on CPython 3.10 or later.
