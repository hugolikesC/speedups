# Repairing an edited sequence of byte maps

A change early in a long sequence of operations can affect every later state. Keep the transformation for each contiguous section as a 256-byte table. If A runs before B, the table for both is `A.translate(B)`, since entry x is B[A[x]]. This preserves order even when maps merge states or cannot be reversed.

## Contract

Each payload is `(kind, context, program, edits)`. The nonempty byte string `program` indexes an operation catalog. Each edit is a zero-based `(position, replacement_code)` in a tuple. Return a tuple of immutable byte strings, one for the initial program and one after each replacement. Each snapshot runs the current program from the original inputs.

- **route** uses a 256-byte wall mask for a 16 by 16 board in row order. Codes 0 through 3 move up, down, left and right with wrapping. A move from or into a wall stays put. Each output maps every starting cell to its endpoint.
- **stock** uses a tuple of signed amounts from −255 to 255. Deliveries cap at 255. Shipments that cannot be filled completely leave stock unchanged. Each output maps every opening balance to its closing balance.
- **sprite** uses `(pixels, pairs)`, a byte string of palette indices and a tuple of two-byte index swaps. Each output is the full recolored image. The adverse job renders a long archived history once, so no edit can repay the index construction.

For example, deliver five units and then try to ship seven. Replace the shipment with a second delivery.

```python
from trial import optimized

job = ("stock", (5, -7), bytes((0, 1)), ((1, 0),))
before, after = optimized(job)
assert (before[1], after[1]) == (6, 11)
assert (before[3], after[3]) == (1, 13)
```

## Controls and costs

All methods compile raw catalog entries on each call and produce each answer before reading the next edit. With n steps, each composition processes 256 entries.

- `direct` folds the current sequence with a native reduction, using n−1 compositions on a change.
- `strong` folds blocks of width floor(√n). An edit rebuilds one block and, if its map changed, folds the block summaries. This takes O(√n) compositions and retained summary tables.
- `optimized` pairs adjacent summaries in a binary tree, padding odd levels with an identity map. Repair stops at the first unchanged summary. An edit takes at most ceil(log₂ n) compositions. Lower levels retain the edited data even when the overall result is unchanged.

Setup takes O(n) compositions for all three. The tree retains O(n) tables in addition to the catalog and answers. Both indexed methods use the direct fold for at most eight steps. Rendering a sprite adds one pass over its pixels per version. Large outputs, short programs or few edits can dominate. The method needs a small state domain and operations whose entire effect is captured by their map.

Run `python3 -B check.py` from this directory with Python 3.10+. It compares complete outputs and scalar paths and counts table compositions, including setup. These counts exclude catalog construction, equality tests, indexing and rendering.
