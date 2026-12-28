# Checking interval repairs with ordered packing slips

Run `python3 -B audit.py interval.py candidate.py` with paths to both trusted modules. The script executes their source. It stops on the first error and reports the stream, engine, operation number and arguments for a reply mismatch.

A warehouse packs order lines in sequence. A carton holds 17 units. A line stays together and starts another carton when it exceeds the remaining space. The incoming state is the number of units already packed. A packing slip records every line's absolute position, product, units, old fill, carton change flag and new fill. A simpler pick list uses one state and records only position, product and units.

The ordinary stream extends batches of nine lines to eighteen, repeats individual lines at their original positions, corrects quantities and clears cached results. The oracle keeps its own list, applies edits in order and tracks free space one line at a time. Both engines receive immutable, unhashable items and contributions that reject comparison and truth tests. The audit checks exact types recursively, including Boolean flags, the supplied identity on empty reads and the return value of each mutator. It rechecks saved replies after each stream ends.

## Structural risks

* The same correction at position 24 can narrow a repair to one line. Changing the quantity can change the state entering the suffix. Even when the state stays fixed, changing the product must update the slip. Each batch writes the same position twice, then interposes a repeat and an empty query before requesting the old interval.
* The interval from 2 inclusive to 51 exclusive spans 13 blocks of four. Its first and last blocks are clipped. Moving edits to both edges exercises odd leaf promotion in the stateless repair tree. Edits at 1 and 51 share those blocks but lie outside the answer. Scattered edits, 288 distinct crossing ranges and lengths around two blocks exercise invalidation and reuse.
* A compact variant records line count, number of carton changes, sum of zero-based change positions and sum of absolute input positions. Joining shifts the right change positions by the length on the left. Reversing the parts can alter the answer. For a repeated line, the oracle calculates how many lines fit in the starting carton. Further changes form an arithmetic progression spaced by the number of lines per fresh carton. This checks runs up to 2⁶³−1 visits without expanding them. Three-unit lines give a five-step cycle tested from all 18 initial fills. Changing the line to eight units changes the cycle.

## Scope

The five streams passed 1,302 operations per engine, including 793 queries, 431 repeats, 70 replacements and 8 clears. All 2,448 saved replies across both engines passed the second check. The inputs include an empty sequence. A changed fill can still force a scan of the entire remaining suffix. The large-run summary can hide differences between event sequences with the same counts and position sums. Only the smaller runs test every individual record in order. These checks cover selected deterministic inputs and make no performance claim.
