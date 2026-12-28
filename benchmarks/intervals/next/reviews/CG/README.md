# Checking mixed interval updates and repeated moves

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with Python 3.10 or later after reviewing both input modules. The script loads those two files and compares each engine with an independent calculation. A discrepancy raises an error. Each printed count is per engine. Retained reply counts include both engines.

## Dispatch holds

The first outstanding hold in a dispatch list is the earliest positive ticket. The reduction returns the actual immutable ticket, so a change to a later ticket can leave a parent summary identical. A suffix query must still see the replacement. The oracle walks the current list from the requested start.

The test alternates whole and partial queries, including a clipped final block, duplicate edits and a run through every suffix. Repeating a ticket at each position puts pressure on the position cache. A second instance keeps the original tickets. An empty list exercises the identity.

## Carousel motion

A command either wraps around a 300-tray carousel or stops at an end. The ordered report contains the visit count, first and last visits with absolute command indices, distance travelled and the number of decreases between consecutive landing positions. A join must include the comparison across its boundary.

The oracle uses direct movements for ranges. For repeats, it obtains the endpoints from the stride times the count. From the first landing onward, a positive wrapping stride produces one decrease per wrap. A negative wrapping stride produces one decrease per move except on a wrap. All test strides have magnitude below one revolution. Motion with end stops is monotone, so distance is the absolute displacement.

One command reaches a fixed point from successively more distant starts. The distances are 255, 256 and 257, testing a new path that enters an existing route near the cutoff. Other commands rotate the start on a cycle, cross the fallback boundary and revisit a replaced command after a maximal count. The script checks replies again after releasing the engines. Items and nonempty report objects reject comparison and hashing.

## Limits

This audit samples valid operations with fixed deterministic inputs. It cannot establish correctness for every associative rule. A long route at a position can disable cycle summaries for later large requests there, even if a different start reaches a short cycle. The tests check the returned results and do not assess the cost of that fallback.
