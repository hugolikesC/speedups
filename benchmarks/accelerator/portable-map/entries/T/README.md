# Local reuse for a one-shot map

The function maps a tuple in order. It assumes a deterministic callback with immutable results. Batches shorter than 128 positions go directly to Python's map. For longer batches, the entire tuple must contain one exact built-in type among str, bytes and int before any key comparison or hashing. A single exception to that rule sends every position through the direct path. This keeps mixed numbers, subclasses and objects with custom equality separate.

## Choosing work one block at a time

The loop processes up to 512 positions at a time. A block equal to its immediate predecessor reuses the previous result tuple. Otherwise the middle value helps choose a route.

- If that value appears in the preceding unindexed block, the loop indexes that block's already computed answers.
- A middle value already in the table selects lookup. Otherwise the loop counts its occurrences in the current block. A constant block needs just one answer. Other blocks with a repeated middle value use the table.
- A unique middle value with no hit selects direct evaluation. A new decision at the next block lets repetition emerge after a stretch of changing text.

The middle value only decides whether to build or use an index. A lookup always checks the full key. Missing keys are evaluated in first-occurrence order using dictionary insertion order. Hash collisions do not merge unequal values. Every result, including False and None, can be stored. A truncated map indicates that the callback raised StopIteration and becomes a RuntimeError. Other callback errors propagate.

## Costs and limits

The loop clears a table larger than 3,072 entries before adding a different block. Adding at most two blocks then keeps the table within 4,096 distinct keys. Beyond the output and its temporary assembly list, storage is bounded by the table and a few blocks. All state belongs to one call.

Long, changing strings can pass through without hashing every value, though equality can still scan long common prefixes. A repeated middle value can cause unnecessary indexing, and a unique one can hide repeats elsewhere. Clearing the table can discard useful answers. Type checks, block copies and lookups can outweigh reuse for cheap callbacks.
