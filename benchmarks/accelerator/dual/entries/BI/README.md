# Reuse completed output positions in a two-stage map

Suppose a cabinet has four drawers per row, with drawer numbers starting at zero. Preparation divides the drawer number by four and rounds down. Finishing turns the result into a one-based row label. Drawers 8 and 10 both produce "Row 3". The second drawer can reuse the finished label even though its own number is new.

## Paying for indexes

Empty and singleton requests need no lookup. For blocks of up to eight items, only the first completed pair is available for reuse. Larger blocks build separate dictionaries for inputs and prepared values while answering the first eighth of the block, with a minimum of 32 positions or the whole block if shorter. Only a dictionary that supplied an answer stays active for the remainder. If neither did, nested maps evaluate the rest directly.

Each dictionary maps a value to its first output position. Inserting the current position with `setdefault` returns either that position on a miss or an earlier one on a hit. Every earlier position already holds its final answer, including when that answer is false, null or unhashable. An input hit skips both calls. A prepared hit skips only the finish call.

Each stage independently selects the exact type of its first value if it is a plain integer, string or byte string. A type identity check precedes each comparison or lookup. Other types bypass that stage's index. This avoids custom equality and hashing, comparisons between text and bytes, and confusion between booleans and integers.

Evaluation completes one result before preparing the next. Callback errors propagate. A callback raising `StopIteration` becomes a runtime error, with an explicit length check for the direct path where a map could otherwise end early.

## Limits

Blocks contain at most 4,096 positions and start with fresh indexes. Each stage therefore retains at most 4,096 keys. The direct path can also take one block-sized slice. Output accumulation and the returned tuple require space proportional to the request length.

Cheap callbacks can cost less than key checks and indexing. A changing mix of types, repetition starting late or recurrence across a block boundary can all conceal useful reuse.
