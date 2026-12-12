# Time and size checks during reuse

This experimental policy starts with actual calls and checks whether a dictionary remains worthwhile throughout the batch. A direct call is always allowed. Only exact dictionary lookups can supply an answer without a call.

The policy uses the same [batch contract](../../universal/README.md) as the first study. Use a list of stable inputs and deterministic operations with shareable results. Equal dictionary keys must give the same answer. If the projection ignores information that affects an answer, this method can silently produce the wrong result.

~~~python
from candidate import run

orders = [(i % 3, i) for i in range(120)]
answers, calls = run(lambda row: row[0] ** 2, orders, key=lambda row: row[0])
assert answers == [(i % 3) ** 2 for i in range(120)]
assert 3 <= calls <= len(orders)
~~~

## Decisions

1. Run short inputs directly. On longer inputs start with one call. If it seems cheap, time another sixteen calls together. All computed outputs contribute to the final list. Very cheap work can exit before hashing anything.
2. Compare the cost of starting a dictionary with the observed work. If it looks viable, process further positions in blocks of at most 256. Use a dictionary with a missing-key callback, with a projection when supplied.
3. Before each block, check the approximate width of two items against that of the first item. Only exact built-in types have a width estimate. For integers the measure counts groups of 64 bits. For strings, byte sequences, lists and tuples it counts elements. A large increase sends the remaining items to direct execution.
4. After a block, leave the dictionary if work took too long or the recent miss rate makes reuse unattractive. At geometrically increasing dictionary sizes, check the hash spread over 16 distinct keys. If several share a hash, finish directly. The size check after each block can allow as many as 8,447 entries.

A transition never discards completed answers. The number of extra pilot calls equals the pilot length minus the number of distinct pilot keys. Every dictionary miss adds exactly one call and one entry. Direct completion adds one call per remaining position. Output order is input order. Callback exceptions propagate.

## Limitations

This design was informed by [stress tests](../../map-stress/SUMMARY.md). Success on those particular cases is regression evidence. Sampling can miss a costly change or mistake a harmless width increase for a problem. Slowdowns are possible between checks. A single callback, key computation, equality comparison or hash may take arbitrarily long. Finishing directly can throw away profitable reuse. The timer constants and block sizes are heuristics.

Run `python3 -B check.py` from this directory for clock-controlled tests, projected inputs, collisions, shape changes and exceptions.

In a [subsequent stress test](../../map-stress/FOLLOWUP.md), placing a single expensive callback first in a batch of otherwise cheap work made T take 139 times as long as direct evaluation. The inputs were distinct and all had the same byte length.
