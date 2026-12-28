# Range reuse for raster coverage

**Verdict — a useful niche optimization.** One moving interval per source
works well for a single slowly moving viewport with a tight memory budget.
Two distant views of the same image defeat it even when each view shifts
only two columns. A small change restores reuse for this case. A growing
prefix index is a strong competitor when the visited region is compact.

## Transfer and controls

Count marked pixels in a horizontal interval of a 16-pixel-high image strip.
A column is an unsigned 16-bit mask. Its contribution is its population
count. Each trace starts cold with five immutable images of 8,192 columns.
All methods see the same 64 distinct requests in order. No method sees
future requests. A visit evaluates one column and accumulates its count.

* **Direct** scans each requested interval.
* **Reviewed** calls the original implementation with four slots, minimum
  one, zero extra and second-touch protection. This allows every positive
  reduction in scan length. A resident interval changes by adding the
  signed right-edge difference and subtracting the signed left-edge
  difference. Additivity makes both differences exact.
* **Span** independently indexes outward in both directions from the first
  nonempty start per image. Each stored value is a prefix sum relative to
  that origin. Two lookups and a subtraction answer the query after any
  necessary extension. Visits equal the total enclosing span of each
  touched image, including gaps. This requires point contributions and
  memory proportional to that span. No whole-image preprocessing is free.
* **Nearest** keeps four movable anchors globally. For matching owners it
  minimizes the sum of absolute endpoint movements. If this beats scanning
  the width, update just that anchor using signed edge scans. Otherwise
  fill the least recently used slot from a full scan. Ties favor the first
  slot. Each anchor has five fields, replacing the pending tag with an age.
  This preserves the additive range callback interface and allows multiple
  distant views per source. Discovery grows linearly with capacity.

## Results

Each cell gives **column visits / scan runs**. Runs are range calls for
direct and both anchor methods, or nonempty sequential extensions for Span.
An extension is an inlined loop, so equal run counts need not cost the same.

| Trace | Direct | Reviewed | Span | Nearest |
| --- | ---: | ---: | ---: | ---: |
| Pan | 32768 / 64 | 764 / 127 | 638 / 64 | 764 / 127 |
| Split | 32768 / 64 | 32768 / 64 | 4670 / 33 | 1272 / 126 |
| Gap | 2048 / 64 | 2048 / 64 | 8094 / 33 | 312 / 126 |
| Alias | 32768 / 64 | 22100 / 85 | 1148 / 64 | 1272 / 126 |
| Stride | 32768 / 64 | 10592 / 127 | 5552 / 64 | 10592 / 127 |
| Five | 32768 / 64 | 10416 / 108 | 2678 / 64 | 32768 / 64 |
| Islands | 32768 / 64 | 32768 / 64 | 6534 / 16 | 32768 / 64 |
| Tiny | 448 / 64 | 385 / 127 | 196 / 64 | 385 / 127 |

Windows are 512 columns wide and move two columns per turn unless specified.
Pan follows one view. Split alternates views 4,096 columns apart on one image.
Gap uses width 32 and separation 8,000. Alias alternates owners 0 and 4,
which collide under direct mapping. Stride advances 80 columns. Five cycles
through five owners. Islands cycles through five views spaced 1,500 columns
apart on one image. Tiny advances three columns at width seven.

## Accounting and limits

All methods emit 64 integers. Setup initializes 0, 12, 5 and 13 logical
cache cells for Direct, Reviewed, Span and Nearest respectively. The anchor
methods each allocate one list and four entries. Span initializes a directory,
then creates two lists and a three-field record per touched image. It writes
six logical cells per new image and one per visited column. Counts exclude
instrumentation, allocator overhead and list growth copies.

On Split the reviewed method probes 64 slots, computes 63 endpoint pairs
and writes 194 fields. Nearest probes 256 slots with one age comparison
each, computes 125 endpoint pairs and writes 322 fields including ages and
clock. Span probes the directory 64 times, reads 128 endpoint values and
writes 4,676 cells. Nearest saves 31,496 visits over the reviewed method.
Those savings must pay for 62 extra scan calls, two signed-edge helper calls
per move, extra discovery and maintenance. On Tiny, the reviewed method
saves only 63 visits for 63 extra calls before any cache costs. The program
prints probes, endpoint pairs, writes and evictions for all traces.

With K slots, cycling through K+1 mutually distant views defeats Nearest.
Each reuse comes after eviction. On Five this causes 60 evictions and
22,352 more visits than direct mapping, which retains three unaffected
owners. On Islands both anchor policies do all direct work plus maintenance.
Prefer a single anchor for a known single pan, and consider multiple anchors
when the number of distant active views fits the budget. Span can win on
dense coverage but reads 8,094 columns for 2,048 requested on Gap. No
policy dominates. All figures describe work, with no runtime inference.

## Verification

Run `python3 -B independent.py` for the standalone demonstration. To include
the original implementation, put its directory on PYTHONPATH and add
`--target`. All methods check each answer in order and saved replies after
later calls and release. The checks cover all 8,000 triples of intervals
over two signed three-element rows, including empty intervals, three
480-request traces at capacities 1, 2 and 4, and the eight raster traces.
An independent enclosure calculation checks Span's visit and store counts.
No incorrect reply was found.
