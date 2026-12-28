# Expand overlapping requests into one shared byte buffer

A palette renderer needs different crops of one indexed row. Dashboard panels
want different sections of an event trace expanded into labels. A document
previewer needs escaped text at several truncation points. Exact request
caching misses overlap between different boundaries in all three cases.

## Contract

`fanout(src, table, windows)` returns an ordered list of independent read-only
contiguous byte views and a work record. Set `flat=True` for immutable `bytes`.
The input is a small `bytes` object, a common tuple of 256 immutable byte strings
of arbitrary lengths (including zero), and a list or tuple of two-integer
tuples satisfying
`0 <= a <= b <= len(src)`. The result for each pair equals
`b"".join(table[x] for x in src[a:b])`, including duplicates. Counts and byte
offsets must fit a native signed `array("i")` cell. The codebook is an input
shared by all methods. There is no persistent cache.

Use views when callers can share the underlying bytes. A view exposes its
backing object and a small surviving view can keep the entire buffer alive.
Identity and backing layout are outside the contract. Stateful escaping,
compression with history and formatting that depends on adjacent items need
different algorithms.

## Method and guarantee

1. Deduplicate the windows. Empty requests return empty data and singleton
   requests borrow the table entry. Restrict planning to longer spans.
2. Compute their bounding width W and summed length L. If each new interval
   touches or overlaps the previously connected union, that union fills the
   bounds by induction. Otherwise mark starts with +1 and ends with −1 in
   W+1 signed cells. A later bridge may make the marks redundant but safe.
3. Sweep the bounds. After reading each delta, overwrite its cell with the
   current output length. Append one reference to the existing fragment for
   each covered position, skip gaps, and join the references once. Store the
   final length at the last boundary. A proven connected union skips marking
   and delta reads.
4. Each requested interval contains only covered positions. The bytes between
   its two offsets therefore contain every required fragment in order with
   nothing inserted. Return views in original request order. For flat results,
   slice once per distinct longer span and reuse the entire buffer when possible.

Let U count covered positions and M sum their fragment lengths. Let S be the
sum of output lengths for **distinct** longer spans. Every covered position
contributes at least once to S, so M ≤ S. The packed view path assembles M
bytes versus S for exact memoization. Excluding singletons matters because a
singleton can already alias a long table entry. Flat delivery adds at most S
bytes of slices, giving a bound of 2S including assembly. These bounds concern
payload writes only. Consumers still read the full requested output.

## Costs and selection

For R requests and D distinct keys, planning costs R dictionary insert attempts
and D planning visits. The general path revisits D keys and marks two endpoints
per longer span. Packing costs W sweep steps, U source and table lookups, U
temporary fragment references, one join of U terms and W+1 index cells.
Projection reads two cells per longer request, or per distinct longer request
for flat delivery. Singleton projection reads the source and table directly.
Flat delivery also replaces D cache values and fetches R answers. All methods
write R output references. Shared views use R descriptors plus one parent.
Expected work for packing and delivery is O(R + W + M + sliced bytes), with
O(D + W + U) temporary storage besides payloads and answers.

`auto` handles fewer than two requests directly. Otherwise it packs when
L ≥ 2W + 8D. This heuristic reserves a scan allowance and a fixed allowance
per key. It compares **distinct** work because repeats already benefit from
memoization. On decline it reuses the exact keys for memoization if there are
duplicates, or chooses direct assembly. The planning cost remains. Packing
pays when avoiding L−U fragment visits and S−M copied bytes covers the sweep,
metadata, projection and any flat copies. These costs have different weights.
No clock-based crossover is assumed.

## Replay and limitations

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
The first checks full ordered outputs and prints counters. The second checks
all 3,375 ordered triples of intervals on a four-symbol source and verifies
accounting against an explicit set of covered positions.
`direct` assembles each reply, `memo` assembles each
distinct reply, `primed` also maps all source positions once and slices a
tuple of fragments, `whole` packs the whole input, and `packed` forces the
demand-based method.

| Synthetic batch | R / D | Bytes delivered | Direct built | Memo built | Whole built | Auto built, views | Auto built + sliced, flat |
|---|---:|---:|---:|---:|---:|---:|---:|
| Palette crops | 192 / 64 | 73,440 | 73,440 | 24,480 | 768 | 666 | 25,146 |
| Event panels | 192 / 48 | 51,488 | 51,488 | 12,872 | 263,008 | 848 | 13,720 |
| Escaped prefixes | 80 / 80 | 16,540 | 16,540 | 16,540 | 416 | 399 | 16,540 |

The event gap deliberately contains 64 unrequested 4,096-byte expansions.
Whole packing can be competitive for dense requests, especially with a fixed
stride that permits arithmetic offsets. For flat palette output the packed
method writes 666 extra bytes versus memoization. With 256 singleton requests,
direct lookup writes no payload and the guard still spends 256 insert attempts
and 256 planning visits. In `islands` the guard declines two far-apart clusters
and writes 18,240 bytes. Forced packing writes 474 but sweeps 4,079 positions.

`built` counts bytes assembled by multi-part joins. `sliced` counts logical
bytes in proper slices, including possible one-byte runtime reuse. Index reads
and writes count cells, including zero fill. `refs` counts explicit fragment
reference placements. Dictionary operations exclude iterations. Counters omit
allocator behavior, transient integers, interpreter internals, hardware traffic
and verification. They establish work differences only.

This combines familiar dictionary expansion, exact memoization, difference
arrays, prefix offsets as used in variable-length column storage, and buffer
views. The useful combination here is filtering by demand, reusing the same
cells for coverage and projection, and bypassing already available singleton
values. No novelty claim is intended.
