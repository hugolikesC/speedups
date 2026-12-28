# Map with bounded groups and delayed lookup

The callback must give a deterministic immutable result for each input value. A batch shorter than 16 goes straight to map. Larger batches qualify for reuse only after every item passes an exact type check against the same built-in int, str or bytes type. A single exception anywhere sends the whole batch to map in input order. The decision uses only type identity, so a custom object never needs to support hashing or comparison.

## Building a table only where keys repeat

The function works in groups of up to 1,024 positions. It can replay the preceding group's results for an equal group or gather a whole group from a live table. On a miss it collects the group's keys in first occurrence order with dict.fromkeys.

When all keys in a group are distinct and absent from the table, the function maps directly. It keeps that group's keys and answers until the next different group. If the groups overlap, it pairs the saved results with their keys without repeating any callbacks. A run of distinct values therefore leaves later groups free to start using a table.

For a group with repeats, the ordered dictionary itself can become the first table. One pass fills its values. An existing table needs calls only for missing keys. Gathering by the original sequence restores every position, including repeats. Dictionary membership distinguishes missing keys from results such as None and False. Exact key equality resolves hash collisions.

The first occurrence of each missing key determines callback order. A callback exception stops the job. A callback raising StopIteration would truncate a built-in map, so the direct path checks the output length. Both paths report that case as RuntimeError.

## Costs and limits

The reusable table holds at most 4,096 keys. If adding a group could cross the limit, the function retains only entries requested by that group before filling in the rest. A forgotten value might need another call later. Memory also includes the ordered output and temporary storage for a bounded number of groups. All state belongs to one call.

Expensive callbacks on nearby repeats can justify the type scan, grouping and gathering. Cheap callbacks, many distinct inputs, hash collisions or repeats farther apart than the retained groups can make those costs dominate. A single overlapping key can trigger indexing of a whole preceding group.
