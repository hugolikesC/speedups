# Reuse a verified period or the last prepared value

A location code on a stock ticket can combine an aisle and a shelf. Dividing 302 and 307 by 100 gives the same aisle number, so both can use the sign `Aisle 03`. If a sequence of tickets repeats, the entire sequence of signs may also be reusable.

Batches below four positions run directly. For longer inputs, the raw shortcuts require every item to have the same exact type, either int, str or bytes. A constant tuple needs one calculation. Otherwise the first recurrence of the opening item suggests a period. The code compares every later item to the one a period earlier in bounded slices. Only a complete match permits repeating the evaluated prefix and copying its partial tail.

When the first item recurs without a verified period, or a pair near the middle or end repeats, the code groups each block by exact input value. Dictionary insertion order preserves first occurrences. A gather restores every original position. Other batches skip this grouping.

Each calculation finishes the current prepared value before preparing another item. The most recent eligible key and answer can cover a run without a dictionary. A second distinct key of the same type starts a table. Switching eligible types drops the table, which avoids comparing bytes and text. Other types pass directly to the second callback. A miss at capacity starts over with one key. Results themselves are never tested for equality or truth. Callback errors propagate, with StopIteration converted to RuntimeError.

Each stage holds at most 4096 distinct reuse keys. Output storage grows with the batch. The type scan and dictionaries can cost more than simple callbacks on distinct data. A unique opening item can hide later raw repeats, and changing types, collisions or working sets beyond a block can erode the value of caching.
