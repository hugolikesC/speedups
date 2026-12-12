# Three ways to map a pure function over a batch

Suppose a list contains product records and a function computes a label from the product code. The same code occurs on multiple orders. A direct loop recomputes the label for every record. Two alternatives can reuse the first answer for a code. Building an index and looking up answers also cost time.

All three functions return a pair. The first element is a list with one answer per input position in its original order. The second counts how many times the function actually ran. Each invocation starts fresh. None of these policies measures a callback, samples a prefix or switches strategy based on what it sees.

## What can be shared?

The caller supplies a list, a pure deterministic function and optionally a key function. Without a key function the item itself must work as a dictionary key. A projection makes it possible to use lists or dictionaries as records. It must always succeed, leave its input alone and produce stable keys.

Python dictionary rules determine which records belong together. For example, `1`, `1.0` and `True` compare equal. Include the type in a projected key if it changes the answer. Unequal keys can have identical hashes. A dictionary can distinguish them through equality checks. Equal keys must guarantee that one result can safely stand in for another. This excludes operations that need a fresh mutable object at each position.

## Direct evaluation

The `tight` control uses a list comprehension. It invokes the function on every item and never asks for a key. It has no dictionary to build and no need to retain representatives. It also performs the full computation on every duplicate.

## Reuse during lookup

The `bulk` control processes at most 512 items at a time. A single dictionary spans those blocks. When items serve as keys, a dictionary subclass computes a missing answer by calling the function on the requested item. Later lookups can return the stored value, including `None`, `False` and empty tuples.

For a block with multiple items, `operator.itemgetter` performs the ordered lookups and returns a tuple. The output list extends by that tuple. A one-item block needs special handling because the same operation would return a bare answer. Appending it keeps a tuple answer intact as one element.

With a projection, the loop binds the current record before looking up its key. A `defaultdict` factory runs immediately on a miss and calls the function on that original record. The binding belongs to this invocation, so even a nested batch gets its own current record.

## Group before calling

The `compact` control first groups the inputs. For items that are themselves keys, `dict.fromkeys` keeps the first representative in encounter order. A loop replaces the dictionary values with computed results. A final comprehension reads those results in input order.

For projected records, `setdefault` stores the first position of each key. Every input position gets an integer pointing to the matching first occurrence. The function runs on those original records in order and stores each answer at its first position in a separate list. The final pass follows the integer positions, avoiding a second lookup by projected key. This trades extra lists for fewer operations on the keys. All projections happen before the first callback.

## What to compare

For *n* items and *u* distinct keys, `tight` calls the function n times. The other controls call it u times on a successful batch. A callback exception stops all three, including when it is `StopIteration`. The checks compare original argument identities, verify the returned counts and exercise failures across block boundaries.

Call savings alone do not determine elapsed time. A meaningful comparison includes key creation, hashing, grouping, temporary storage and output construction. Expensive repeated calls can justify that work. For inexpensive functions over mostly distinct values, the direct comprehension avoids it.