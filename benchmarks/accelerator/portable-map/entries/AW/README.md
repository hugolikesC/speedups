# A type check before local map reuse

The input is a tuple and the callback is a pure function of each value. Short tuples go straight to map. For longer tuples the first and last types can rule out reuse immediately. Before any value comparison or hashing, a full pass checks that every type is the same exact built-in int, str or bytes. Class identity checks also avoid calling equality or hashing on a custom metaclass. Any other input goes through the callback once per position in order.

## Local decisions

Each region holds at most 4096 positions. Adjacent equal regions can share a reply. A later region can use a different strategy even if an earlier one had no duplicates.

* A constant region needs one answer. A short recurrence suggests a cycle. Equality of the two overlapping slices a period apart proves the cycle across every position, including any partial last cycle. The output repeats the mapped prefix in the same order.
* In larger regions, a sample of every fourth position with no duplicates sends the whole region to direct evaluation. The sample can miss useful repetition. It never proves equality for reuse.
* Otherwise a dictionary collects keys in first occurrence order. If at least three quarters of the positions are distinct, evaluation stays direct. For greater repetition the callback runs on the ordered keys. Replacing their values with the answers allows a lookup for each original position. Dictionary equality handles hash collisions, and no result doubles as a missing-value marker.

Each map over the callback checks its output length. A callback that raises StopIteration would silently truncate a built-in map, so a short result raises RuntimeError. Other exceptions propagate.

## Costs and limits

The type pass adds work even for a late mismatch. Cheap callbacks, mostly unique keys, long equal prefixes and hash collisions can make the extra checks costly. A cycle with repeated values inside its first period can escape the period test. The dictionary covers only one region, so reuse across boundaries is limited.

The dictionary holds at most 4096 keys. Sampling, slice comparisons and the preceding region take bounded temporary space. For a long input the function collects the replies in a list before returning the full tuple. Nothing survives in a cache between calls.
