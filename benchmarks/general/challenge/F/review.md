# Finding the first qualifying row

A monotone search guide is useful even if individual scores fall. The main opportunity is to keep enough information to **return the selected row cheaply**. Recovering that row can repeat the most expensive operation.

The competitor processes the event stream once. Each answer uses current row contents, including replacements that leave a score unchanged.

* **Wrapped text** keeps the expanded bytes for every visited line. A cumulative height array locates the requested line by binary search. A height change cuts back that array, and the next deep request rebuilds the missing suffix from saved heights. Unvisited edits wait in a dictionary.
* **Inventory** uses pages of about √n rows, loaded when reached. A page stores its net change and peak balance starting at zero. Skip it when the remaining target exceeds its peak, subtracting its net change. Within a winning page, binary search the running maxima. The first qualifying maximum equals the actual balance there. An edit dirties just its own page.
* **Servers** use monotone upper bounds on prefix maxima. The last bound covers the rest of the scanned prefix. A rise repairs any bounds it exceeds. A decrease can leave false positives, so verify the first possible row before answering. If verification fails, restart there. All earlier bounds were too small to hide a hit.

Text and server searches switch to an exact sum or maximum tree once discarded or rewritten guide entries exceed one source length. After linear setup, tree operations take O(log n) steps apart from processing line bytes. Retaining expanded text costs extra memory. Inventory can still visit about √n pages per deep query.

## What the checks show

Run `python3 -B check.py PATH_TO_TRIAL_PY` with Python 3.10 or later. The checks derive these expansion counts from the ordered replies and edits. They verify that neither fallback is needed on the counted text traces.

| Text trace | Direct | Full blocks | Record highs | Competitor |
| --- | ---: | ---: | ---: | ---: |
| Seed 1, 56 replies | 4,162 | 2,124 | 172 | 116 |
| Seed 2, 56 replies | 4,215 | 2,124 | 174 | 118 |
| Same visible line, one replacement, 64 replies | 64 | 193 | 66 | 2 |

**The biggest limitation is repeated deep access after early changes.** On shallow inventory requests, the competitor evaluates 197 and 236 row differences versus 1,548 for full blocks. On both deep traces they each evaluate 343. The competitor also constructs 711 local prefix scores per trace and inspects 341 and 405 page summaries. Stable deep queries may favor a single binary search over record highs. Operation counts alone cannot rank elapsed performance.
