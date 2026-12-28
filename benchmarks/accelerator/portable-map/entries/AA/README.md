# Reusing repeated regions on the first map

Short inputs take a direct map. For longer inputs, the only initial scan asks for each exact type and checks it by identity. Even a type with unusual comparison or hashing behavior cannot affect the check. No input key is compared or hashed until the whole tuple is known to consist of just plain integers, just strings or just bytes. Every other input takes one callback per position in order.

## Local decisions

The function examines up to 1024 positions at a time. Consecutive equal blocks share a reply. Two singleton endpoints suggest a block with little repetition and trigger direct evaluation. The next block gets its own decision, so a long sequence of distinct integers can be followed by a useful repeated region.

When the first key recurs at offset p, equal overlapping slices a distance p apart prove that the block repeats its first p values, possibly ending partway through a copy. A constant block uses a count for the same proof. The function maps the short pattern and expands the result with tuple repetition and a final slice.

If the period check fails, the function can still share results by value. A dictionary collects keys in first occurrence order. Blocks with more than half as many distinct keys as positions go directly to the callback unless a period was proved. Lookup uses equality as well as hashing, and presence is independent of the result, so collisions, False and None are safe. A callback raising StopIteration causes a runtime error. On the direct path a shortened map result detects that case.

## Storage and limits

The lookup clears before the next pattern or block could push it past 3072 distinct keys. Remembering one previous block adds at most 1024 keys. The output and its temporary list are linear in the input length. Other temporary tables and slices are block sized. The function retains nothing between jobs.

The type scan and endpoint checks add work even when direct mapping wins. Unique endpoints can hide duplicates in the middle, and the first recurrence need not mark the true period. Skipping reuse in those cases affects cost only. Cheap callbacks, many integer hash collisions or a shifting set of keys can favor a simple map.
