# Fixing a 37× slowdown on a cache stress test

A cache can hold 1,024 answers. Feed it 1,025 different IDs in order, then repeat the cycle three more times. Deliver each request as its own list. The cache misses every time. A cheap function converts the five-digit ID to an integer, so most of the time can go into managing keys and returning lists.

The [original C loop](../chain/README.md) took 28.11 ms on Python 3.15. Its [replacement](../trim/README.md) took 0.757 ms for the same 4,100 calls and 4,100 result lists. The 37.16× ratio measures a repair to our own implementation. Python’s ordinary least recently used cache took 1.038 ms, giving a much smaller 1.37× gain. The fastest direct control took 0.638 ms. When every request misses, skipping the cache entirely has a good chance of winning.

## What made the slow version slow?

The first loop maintains a table of keys and answers linked in order of use. Every answer already present at the start of a list remains available to the end. At handoff it keeps only the most recently used entries. When the list exceeded capacity, the original code allocated a new table and moved every surviving entry to it. The cost of retaining a thousand keys arrived even when only one key had to leave.

The new code removes the oldest entry. This leaves an empty slot. A lookup follows neighboring slots from a key’s starting position and stops at the first empty one. Leaving the hole untouched could make a later entry disappear from lookups. The repair scans forward and moves a key into the hole only if its own search crosses that position. After each move, the newly empty slot becomes the hole. The scan stops at the next preexisting empty slot.

This is backward-shift deletion in a linear probing table. The implementation also fixes the two recency links when a slot moves. It occasionally rebuilds when the table grows or shrinks substantially. The [cost argument](../trim/README.md) assumes independent, uniform hash positions. A long cluster can still make a deletion slow.

## How much did grouping matter?

With one full lap per list, the requests stayed in the same order and the number of lists fell from 4,100 to four. The cache could now reuse answers throughout a lap. Both versions needed just 1,028 evaluations. The original took 0.178 ms and the replacement 0.148 ms. Ordinary LRU needed 4,100 evaluations and took 0.470 ms. Direct evaluation took 0.218 ms. This alternative requires a caller that can wait for the full group.

On a cycle that fit exactly in 1,024 entries, no trim was needed. For one request per list, the replacement took 0.597 ms against 0.588 ms originally. The [full grid](RESULTS.md) also tests gaps between lists, occasional disruptions to a hot set and streams of entirely new keys.

## What about ordinary programs?

The twelve familiar applications produced a much smaller change. At 16 entries, the sum of the 24 stream medians on Python 3.15 went from 17.257 ms to 17.230 ms. At 64 entries it went from 15.236 ms to 14.943 ms. The direction of both changes repeated on Python 3.10 and 3.13. The 16-entry difference was under a quarter of a percent on every version.

Changing only how the program calls an evaluator can also affect a result. On the singleton overflow test, passing the built-in LRU into a [custom C driver](../tax/README.md) reduced 1.038 ms to 0.935 ms. On the twelve applications at 16 entries, the same change increased 19.831 ms to 19.903 ms. Both drivers already iterate in native code. Neither comparison explains the large cost of rebuilding an entire table just to remove a single key.

The [measurement protocol](README.md) includes obtaining each answer and collecting every output list. Inputs and string hashes can already be warm. Each cache starts cold. Compiling the replacement took 156 ms on Python 3.15 and was excluded from the application clocks. Small gains take many repetitions to recover that cost. Always compare a direct loop on the same request list.
