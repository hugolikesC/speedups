# Exact routes on occupancy maps

Find the fewest north, south, east or west unit moves between two cells. Return an integer distance or `-1` if no route exists. Each tuple from `cases(seed)` supplies a name, a direct callable and two fresh generator factories. All methods receive the same 224 by 160 bitmap, width and two row-major indices. They build all search state inside the call.

Each row is packed little-endian with the low bit on the left. Set bits are free. A blocked border prevents horizontal shifts from wrapping into adjacent rows. The synthetic maps combine scattered obstacles with three layouts. **Chicane** requires a short westward correction. **Spur** puts a deep divider between nearby endpoints. **Bank** forces a longer horizontal diversion.

## Searching a smaller map safely

Every path crosses all rows and columns between its endpoints. A required row with openings only to the left forces a westward excursion at least as far as the nearest opening. Keep the largest forced excursion on each side. An empty required row or column rules out a route. Otherwise the Manhattan distance plus twice the sum of the four excursions is a lower bound. Each excursion costs travel out and back.

First search the rows between the endpoints, extended by the compulsory excursions and eight extra rows on either side. Leaving this strip costs at least 18 moves beyond the bound. Accept the shortest route in the strip if its length is at most that cutoff. Otherwise restart on the full map. One regression test has a 69-step route inside the strip and a 57-step route outside it.

## Two exact searches

**Wave** uses the direct implementation’s bit-parallel breadth-first search. One integer marks all endpoints of walks of exactly *d* steps. Shift by one bit or one row in either direction, combine and mask out obstacles. Checkerboard parity lets the search test the goal every other step. A positive-length walk can add two steps by retracing its last edge and returning. The sets on one parity therefore grow until they stabilize. An isolated source has an empty next set. An empty set or a fixed point without the goal rules out a route in that region.

**Rows** charges one unit per west or north move. East and south are free. With coordinates increasing rightwards and downwards, every route satisfies

```text
length = (goal_x − start_x) + (goal_y − start_y) + 2 × charged_moves
```

Scan top to bottom for each charge count. Start at the source. Later passes take one west or north step from the previous frontier. Each row also accepts arrivals from above at the current cost. Binary addition then fills each free run eastward from its first arrival. For a run of *r* ones with nonzero seed mask *s*, the low *r* sum bits equal *s* minus one. Combining their complement with *s* fills the desired suffix. A blocked bit stops the carry.

Every prefix of a cheapest route is cheapest for its endpoint. Removing cells reached at lower cost therefore preserves first arrivals. The first pass reaching the goal gives the exact distance in the region. An empty pass ends the search there.

## Work and limits

Both generators decode up to 64 rows per block and use one block to bound the strip on the 160-row input. Wave pauses after four double steps, with at most one extra parity move per search region. Rows pauses every 64 row visits across passes. The direct method runs without pauses. Larger rasters would change block costs. Rows can lose badly on long westward or northward detours. Wave processes the bitmap even when few cells matter.

Run with Python 3.10 or later. The quick check uses an independent coordinate queue and tests early closure. The full check adds all ordered free endpoint pairs on every 3 by 3 map, 13 strip boundary cases and 64 random maps.

```sh
python3 -B check.py --quick
python3 -B check.py
```
