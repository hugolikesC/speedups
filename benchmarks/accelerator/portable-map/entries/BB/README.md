# Carrying map results across adjacent blocks

A batch shorter than 48 items goes straight to the callback. Before attempting reuse on a longer batch, the mapper checks the exact type of every item by identity. Only a uniform tuple of plain integers, strings or bytes qualifies. A late exception to that rule sends the entire batch through ordinary mapping, without comparing or hashing any input keys.

The mapper considers 512 positions at a time. An exact repeat of the preceding block can copy its answers, including a matching prefix at the end of a job. A nearby recurrence of the first key suggests a shorter cycle. The two overlapping slices must agree at every position before the mapper expands the results for one cycle. If a block boundary cuts through a cycle, the preceding block's last cycle can supply the next one when their keys match in order.

Otherwise the mapper tries an existing result table. After a miss it samples at most 32 evenly spaced keys. Repetition, overlap with the previous tail or hits in the table can justify indexing. When the sample suggests overlap, the previous block's answers can seed the table even if that block was calculated directly. A sample only influences this decision. Reuse always requires exact equality, and distinct missing keys are evaluated in first occurrence order. A failed lookup makes no callback calls. A callback error propagates, with a truncated built-in map or a raised StopIteration reported as RuntimeError.

The table is local to the call and clears before a possible expansion beyond 3072 keys. Together with the previous and current blocks that allows at most 4096 distinct keys. Output assembly uses linear space. Other temporary operations work on at most a block at a time.

This approach targets repeating stretches after a changing prefix. Sparse repeats far apart can escape detection. An unrepresentative sample can also trigger needless indexing. For cheap calculations on mostly distinct items, type checks, slicing and lookup overhead can outweigh any work saved.
