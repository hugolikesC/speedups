# First-match indexing in layered graphics

**Verdict — a niche optimization for nearby requests.** A second-visit index can reduce sequential visits while eliminating zero rectangle tests. A small region that certifies the first answer helps with nearby pointer positions. Its construction loses on isolated queries and widely separated points.

## Experiment

Run `python3 -B -bb independent.py`. Optionally pass the directory containing the original `experiment.py` to check its `Prefix` against the independent implementation. The script uses seeds 1201–1216. A point selects the frontmost containing rectangle or no object. Coordinates are integers in a 256 by 256 canvas. Boxes are nonempty, axis aligned and half open. The ordered sequence and geometry must remain fixed.

The direct control stops at the first hit. A sparse grid posts each position to every intersected 16 by 16 pixel tile, in source order. Querying one tile still requires exact containment tests. Eager builds the whole grid. First adds positions on the first visit. Second adds only positions inspected at least twice by direct search. None see future queries.

The new shortcut uses the tests the first search already performed. Each rejection supplies one inequality that guarantees rejection. For example, a point left of a rectangle stays outside while its x coordinate stays below that rectangle’s left edge. Intersect these constraints and, on a hit, the winning rectangle. Every point remaining inside must skip every earlier object and retain that winner. A miss works the same way. Checking only the previous winner would miss a foreground object when the pointer crosses its boundary.

Cell keeps one such region and rebuilds it by direct search on each miss. Hybrid certifies only the first search and passes queries outside that region to Second. A partially indexed scan may skip earlier objects, so its observed comparisons alone cannot certify a fresh region. This principle transfers to ordered range or rule tests whenever each outcome supplies a sufficient condition that can be intersected cheaply.

## Costs and counterexamples

Each row sums 16 scripts of four queries. The first six numbers count scalar coordinate comparisons, including region tests and one comparison per bound update. Grid posting writes are separate. No elapsed times were collected.

| Layout | Direct | Eager | First | Second | Cell | Hybrid | Second writes | Hybrid writes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nearby points | 12,544 | 256 | 3,328 | 6,400 | 5,440 | 5,440 | 2,304 | 0 |
| Four quadrants | 12,784 | 256 | 2,400 | 6,528 | 21,424 | 8,768 | 5,120 | 5,120 |
| Crowded tile | 14,336 | 14,336 | 14,336 | 14,336 | 10,400 | 16,480 | 2,048 | 2,048 |
| Wide panels | 32,768 | 0 | 8,192 | 16,384 | 10,432 | 10,432 | 458,752 | 0 |
| Mixed sizes | 8,034 | 308 | 3,323 | 5,679 | 13,212 | 6,905 | 8,505 | 8,505 |

Eager reads 2,080 boxes up front in the nearby layout, 2,112 in the quadrants and 2,048 elsewhere. Its posting counts in table order are 2,560, 6,144, 2,048, 458,752 and 11,215. The other methods start without a scan. Each indexed box takes four coordinate divisions plus one dictionary access and list append per posting. Each grid lookup takes two divisions and a dictionary lookup. The script reports setup rows, sequential tests, candidate retries, grid builds, boxes added, postings, occupied bins, lookups, regions built and hits separately. A region needs four bounds and the saved answer. These costs are not interchangeable.

On a nearby script, Direct takes 196 comparisons per query. Hybrid takes 196 plus 132 bound updates on the first call, then four comparisons per hit. It loses on one call, wins 332 to 392 on two, and wins 340 to 784 on four in this unit. All 48 follow-up points hit across the 16 scripts. First uses even fewer comparisons but writes 144 postings per script.

For n boxes in one crowded tile and q misses there, q ≥ 2, Second visits 2n positions sequentially and retries (q − 2)n candidates. It performs the same nq rectangle tests as Direct plus indexing. Here 4,096 sequential tests and 4,096 retries exactly cancel the apparent saving. Wide panels illustrate a different risk. Each box creates 224 postings. The hybrid avoids the grid there but finds zero region hits in the mixed scripts.

The checks compare every saved position and object identity against an independent ordered search after subsequent calls, including equal but distinct rectangles. They also cover all ordered pairs of rectangles on a two-by-two grid crossing tile boundaries. The synthetic examples stress particular patterns. Realized gains depend on locality, tile occupancy, index footprint and the cost of coordinate comparisons.
