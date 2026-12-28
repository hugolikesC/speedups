# Exact jumps over recurring byte sequences

A job is `(kind, initial_control, input_bytes)`. All three entry points return
`(final_control, integer_total, output_bytes)`. The same application loop
handles a whole job or any chunk. No run boundaries or prepared lookup
tables are supplied.

| Kind | Control | Total | Ordered bytes |
|---|---|---|---|
| `relay` | (level, active) | Active sample count | Rising `+` and falling `-` edges |
| `pack` | Used capacity of the open carton | Unused space in closed cartons | Fill of each closed carton |
| `raster` | Brightness carry | Number of printed dots | One 0 or 1 byte per pixel |

The relay integrates binary readings up or down between 0 and 5, switching
on at 5 and off at 0. Packing closes a carton when the next item would exceed
32 units. Weights are 1..32. The rasterizer adds each shade to a carry in
0..255 and emits a dot whenever the sum reaches 256, subtracting 256.

```python
from trial import direct, strong, optimized

job = ('pack', 0, bytes((20, 8, 7, 25, 2)))
# Cartons close at 28 and 32 units. The last two units stay in the open one.
assert direct(job) == strong(job) == optimized(job) == (2, 4, bytes((28, 32)))
```

## What each implementation pays for

* `direct` runs a single fused loop over the input.
* `strong` caches the result of each 128-byte block keyed by its exact bytes
  and entering control. It clears the job-local table at 128 entries and
  runs inputs shorter than 256 bytes directly.
* `optimized` searches for a repeated 16-byte prefix at offsets 1..16 in
  each candidate frame. It samples control at that stride, grouping whole
  motifs into eight bytes when the stride divides eight. Up to 16 sampled
  controls are remembered. On a return to a prior control it checks repeated
  copies of the **actual intervening bytes** with exact prefix comparisons,
  using tiles up to 1,024 bytes and halving near a mismatch. For each verified
  run it multiplies the observed total change and repeats the emitted bytes
  in order. It resumes ordinary processing across separators and tails.

The argument requires pure chunk processing, immutable hashable controls
and equivalence between processing adjacent chunks separately or together.
The total and output cannot affect future steps. Returning to equal control
and consuming the same bytes must reproduce the same control, delta and
output. The initial prefix match only schedules a test.

The first three inputs model pulse trains, recurring product kits and label
fills interspersed with short irregular stretches. Their motif widths all
divide 128, allowing the block cache to reuse aligned transitions. Label
shades are multiples of 32, so a constant shade restores the carry after
eight pixels. The adverse raster mixes noisy pixels with flat regions of odd
brightness. A constant odd increment needs 256 pixels to restore the carry,
or 32 eight-byte transitions. A failed control search backs off
for the rest of a 1,024-byte region. Unpromising stretches share an ordinary
loop call. Missed patterns cost time but preserve results. A fixed block
cache can capture longer periods that the short probes miss.

For N input bytes and L output bytes all three take O(N + L) worst-case
work with these bounded controls. Verification still reads matched input.
The replay paths retain output pieces and their references until the final
join, requiring O(N + L) worst-case temporary space. Every call builds and
discards its own tables. Dense output still costs at least L bytes to write.

Run `python3 -B check.py` in this directory for independent oracles, both
seeds, boundary cases and repeated calls. The diagnostic columns count
application loop calls and bytes processed inside those loops. They exclude
search, comparison, hashing, copying and assembly work, which remains inside
the public functions.
