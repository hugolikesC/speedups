# Reusing intermediate values as a batch changes

A dispatch record such as `13/A` has a quantity and a reference. Preparation reads the quantity. The second stage finds the number of six-unit cartons. Both `13/A` and `13/C` need three cartons, even though the records have different references. A shared calculation can begin after preparation.

## One pass in input order

Batches shorter than 16 use two nested maps. Longer batches use blocks of up to 256 positions. The loop normally prepares one item at a time and resolves its answer before requesting the next item.

The intermediate lookup has separate dictionaries for exact integers, strings and bytes. They share a limit of 4096 keys and clear together on the next insertion after filling. While the type stays the same, a hit needs one type check and one dictionary lookup. A private marker distinguishes misses from all possible answers, including None and False. Subclasses and other types go straight to the second stage. Dictionary equality checks distinguish colliding keys.

When a block saves no calls, the next block can use direct maps. The loop resumes looking for shared intermediate values after that block, keeping earlier entries. This allows a repeating sequence to begin late. Repetition confined to a skipped block can go unnoticed.

## Repeated raw records

An evenly spaced sample of at most 16 positions looks for repeated raw values. Every sampled value must have the same eligible exact type before any sample key is hashed. A repeat prompts a type check of the entire block before grouping. If at least a quarter of positions repeat, a dictionary lists the distinct records in first-occurrence order. A previous table of the same type covering every key can answer the whole block. Otherwise the loop resolves each distinct record once, then restores the original order and multiplicity.

Raw grouping uses at most the current and preceding grouped tables of 256 keys each plus the small sample. All lookups are local to a call. Sampling can miss a period or suggest grouping where there is little repetition. Cheap callbacks, changing types, hash collisions and clearing a full table can make direct processing preferable.

A length check detects a callback ending a map early. That condition and a directly raised StopIteration become RuntimeError. No other callback exceptions are caught.
