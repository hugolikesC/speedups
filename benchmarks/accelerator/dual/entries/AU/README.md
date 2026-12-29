# Reusing a second calculation as requests change

Suppose a parcel number maps to a rack by integer division by 50. A label printer displays the rack's range. Parcels 137 and 149 both need `0100 to 0149`, while 150 needs `0150 to 0199`. Even a list of entirely distinct parcels can share label calculations.

## How a call works

Short inputs use two nested maps. Longer inputs travel in groups of up to 256 positions. If a group exactly repeats the corresponding part of the preceding group, its answers can be copied. Otherwise a small sample of raw keys can suggest grouping repeated inputs. Only a group with one exact eligible type and at most half as many distinct keys as positions gets grouped. The dictionary preserves first occurrences. An ordered lookup restores every position, including duplicates.

A lazy map runs the first calculation. The second calculation is resolved before requesting the next value. Each eligible intermediate type has its own dictionary. On a hit, the stored answer is used. On a miss, the new answer goes into a one-element tuple so even a null result is distinct from a miss.

When reuse is uncertain, the first 32 consecutive misses at the start of a group send its remaining work through ordinary mapping. Those first keys stay available. The next group checks again, so repetitions that begin late can still be found. A hit rate of at least one in eight keeps lookup active through the next group of work.

## Limits and guarantees

Only exact integers, strings and bytes can serve as keys. Type checks precede comparison or hashing. Separate tables prevent comparisons between text and bytes. Other values bypass lookup at their stage. Dictionary collisions still require equality. Callback errors propagate. A raised `StopIteration` or a map ending early becomes `RuntimeError`.

The raw table holds up to 256 keys. It clears when changing key type or admitting a group that would overflow. Each intermediate table clears on a miss when its 1,024 slots are occupied. Only bounded group storage is needed beyond those tables and the output. Tables live for one call.

A sample can miss a cycle. A working set just beyond a table's capacity can cause repeated resets. Cheap calculations on distinct values may cost less to recompute than to track.
