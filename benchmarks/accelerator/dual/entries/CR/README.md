# Reuse by first output position

A paint inventory can turn the records `A17|sand`, `B04|teal` and `C21|sand` into shelf labels. Preparing a record extracts its shade. Finishing a shade formats a label such as `Paint shelf Sand`. The third record needs its own preparation, but the label is already available at position zero.

## The common path

A lazy map calls prepare on one item at a time. A dictionary maps each eligible intermediate to the position where it first appeared. The built-in setdefault operation finds that position or inserts the current index in one lookup. An earlier position supplies an already finished result. A new position calls finish immediately. Only then does the loop ask for another prepared value.

The loop keeps the current type's lookup method bound until it needs a different one. Exact integers, strings and bytes have separate tables. This avoids cross-type comparisons even when hashes collide. Other values go straight to finish, including booleans and subclasses. The loop never tests the truth or equality of a final answer.

## When whole records repeat

A block can also share both calculations. The code checks the exact type of each key in a short prefix before grouping it. A repeated key justifies checking the rest of the block. Only a uniform block of one eligible type gets a full input dictionary. Insertion order preserves first visits. Replacing the dictionary's values with the finished results then allows a built-in map to restore all positions. A distinct prefix or a mixed block skips this shortcut.

Each block has at most 4096 items, so each stage can retain at most 4096 distinct keys across its dictionaries. The tables are local to a block. Repeats across boundaries can require fresh work. Cheap functions, rare repeats and a misleading prefix can make the extra checks, hashing and storage cost more than direct evaluation.

## Errors

A StopIteration from prepare can end a map early. The result count must equal the number of scheduled preparations, so early exhaustion raises RuntimeError. The direct callback paths convert StopIteration explicitly. Other callback exceptions propagate, including KeyError. No dictionary miss handler surrounds a callback.
