# When repeated image crops share useful work

**This is a niche optimization.** A grid that adapts to the furthest
request helps when callers explore a small part of a much taller image.
A simple grid using the known height beat the original adaptive method on
five of six families by transition count. Reusing crop origins helped both
designs. The best choice depended on where requests landed.

## Transfer and competing method

A vertical image filter starts at zero. Each successive byte p updates the
state x to `(3*x + p + 2) // 4`. A view returns the filtered values after
each requested number of pixels, in nondecreasing order with repetitions.
A column key identifies immutable data. More generally, the callbacks must
be pure and deterministic and the bounded immutable state must suffice to
continue from its index. Multiple calls may return the same state object.

Each cache has four direct-mapped lanes. Per lane, 32 slots hold checkpoints
and up to two additional references track the frontier and last answer.
All methods share work inside each request. A backward lookup replays from
the later feasible position among the grid predecessor and last answer.

* **Direct** scans through the last requested point once per view.
* **Fixed** admits a column immediately and uses stride ceil(height / 32).
  Checkpoints are populated lazily. The frontier covers a final endpoint
  that would otherwise need a 33rd slot. Only image dimensions are known.
* **Grid** reproduces the original method. The second matching lane miss
  admits a key. A power-of-two stride doubles when the grid would overflow.
* **Heads** adds a FIFO of exact view-start states in otherwise unused grid
  slots. Probe only at the first requested point, when replay would be
  positive and the grid leaves room. A miss saves the computed state.
  Evict oldest starts before any new grid entry or start exceeds capacity.
* **Reserved** applies this idea to Fixed using ceil(height / 24) and up
  to 24 grid entries. This guarantees eight places for starts.

A Heads hit produces exactly the state that Grid would recompute. At the
next point the cursor, grid and frontier are identical. By induction Heads
cannot increase transition calls over Grid on any valid trace. The extra
bookkeeping still costs work. Reserved deliberately changes the stride and
has no such guarantee against Fixed.

## Test and results

Run `python3 -B independent.py` with CPython 3.10+. Each family uses schedule
seeds 37, 83 and 109, and pixel seeds 1,000 higher. Each seed starts fresh
with four columns, two initial views per column and 192 subsequent views.
Initial views touch positions 0, 1 and 2, then a quarter, half and all of
the explored range. These calls are charged in full. The three crop cases
sample six candidate starts per column with varying lengths of 1–24.
Sparse views draw 1–8 ordered positions. Aligned restricts them to multiples
of 32. Shallow only explores positions 0–96 in a 1,024-pixel column.

Each row includes 600 calls per method. The output column counts returned
values. The remaining numeric columns count actual transition callbacks.

| Family | Output | Direct | Fixed | Grid | Heads | Reserved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Crop, height 1,024 | 7,498 | 307,153 | 28,233 | 37,661 | 21,303 | 20,448 |
| Full grid, height 1,023 | 7,498 | 306,873 | 28,279 | 28,303 | 28,303 | 20,447 |
| Interior, height 1,397 | 7,498 | 418,946 | 36,306 | 41,234 | 25,808 | 25,527 |
| Sparse | 2,666 | 467,156 | 50,832 | 86,178 | 85,648 | 62,450 |
| Aligned | 2,666 | 471,896 | 12,288 | 49,880 | 44,632 | 57,517 |
| Shallow | 2,666 | 43,964 | 27,076 | 4,771 | 4,609 | 26,888 |

At 1,023 the adaptive grid is full. At 1,024 it thins to 17 entries,
doubling the stride to 64. Fixed keeps stride 32 in both cases. Height
1,397 tests the crop result away from this boundary. On aligned queries
Fixed does no transition work after the initial traversals. Shallow favors
Grid because its stride stays at four.

## Cost of finding and keeping reuse

For the 1,024-pixel crop case, each cache performed 600 lane probes.
Direct initialized 600 times. Fixed and Reserved initialized 12 times each.
Grid and Heads initialized 24 times each, including 12 declined views.
Both adaptive methods installed 12 grids, appended 384 checkpoints, copied
228 references and released 420 during 36 thinnings. Fixed appended 372
and Reserved 276 with no thinning. All methods constructed 7,498 output
positions. The script also reports spans including empty ones, grid reads,
cursor reuse, frontier updates and peak state references between calls.

Heads saved 16,358 transitions against Grid on these crops. Those savings
must cover extra eligibility checks, 565 FIFO membership checks, 494 hit
reads, 71 inserts and the associated storage. Peak retained state references
grew from 76 to 100, below the 136 limit. On sparse data, 567 checks,
551 inserts and 371 FIFO removals saved just 530 transitions. For cheap
filters that trade is unpromising. The FIFO also needs integer keys and
ordered dictionary metadata. Reference counts are not byte counts.
Timing and memory-allocation costs remain unmeasured.

All full replies matched a separate complete-column scan. A tagged-state
trace checks ordering, duplicates, empty views, grid growth, FIFO removal
and lane collisions. The harness also checks actual callback counts,
capacity, per-call replay bounds and saved replies after engine destruction.
Only the harness retains full histories. These tests use synthetic columns
and do not estimate how often real callers repeat origins.
