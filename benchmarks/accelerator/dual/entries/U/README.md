# Sharing the second step of a one-pass map

Two distinct cut orders such as `A,175` and `C,175` can both yield the integer 175 after parsing. Their display text is the same, `1.75 m`. A dictionary keyed by the entire order would miss this repetition. This mapper always prepares each item and can share the formatting step.

## Handling a mostly distinct batch

Jobs shorter than 32 items run directly through two nested maps. Longer jobs start with an indexed window. Its width is a power of two near the square root of the batch size, capped at 128. The window processes real output positions in order.

If at least one in eight positions hits the dictionary, or the smallest window sees two hits, the next window grows fourfold up to 1,024 positions. Otherwise the mapper feeds a stretch of the same iterator directly into the second callback. It keeps the existing index for the next small window.

With all distinct intermediates, consecutive indexed windows start at least a quarter of a job apart. At most four windows, or 512 positions in total, enter the lookup path. These choices affect only which results the mapper attempts to share. A cluster of repeats could fall entirely inside a direct stretch. Chance early repeats can also lead to unnecessary indexing.

## Correctness and storage

Each entry maps an intermediate to a position in the output list. A hit copies the result at that position, including false values, None and unhashable objects. Only exact integers, strings and bytes can enter the table. Changing between eligible types clears it before lookup, so text and bytes never compare. Other types always pass directly to the callback. The table clears on a miss at 4,096 keys. Alternating types and working sets larger than the table can limit reuse.

The callbacks must be pure and give interchangeable answers for equal keys of the same eligible type. Each finish or lookup completes before the next prepare. A callback that raises StopIteration inside map produces a short batch, which the mapper detects before continuing. Both that case and a direct StopIteration become RuntimeError. Other callback exceptions propagate.

The index is local to one job. Besides the bounded table, the mapper accumulates the output and converts it to a tuple. Hashing long keys, dictionary maintenance and output copying can cost more than an inexpensive finish.
