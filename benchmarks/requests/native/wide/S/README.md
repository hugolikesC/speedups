# Stencil contact sheet

A one-ink graphics editor shows paired collections of 16 thumbnail variants.
Each pair shares a background master. Each collection uses a linked accent,
and each card has its own translated layer. The sheet shows the image, crop
dimensions, ink area and trim warning. An inspector repeats some of those
requests and pins a comparison from another collection.

Run `python3 -B -bb check.py` with Python 3.10 or later. For seeds 1 and 2
the check compares each ordered page with a fresh recursive memo, visits
every question, and verifies the final 512 cards against sets of pixels.
It also probes delayed requests, empty images, relinking and extreme shifts.

## Stream

`workload.cases(seed)` returns one case with 11,136 inputs, 3,664 questions
and 112 frames. Each session opens a pair, paints and nudges individual
layers, hides two layers, edits the shared master and both hidden layers,
reveals them, swaps links and changes modes, then undoes that last edit.
Four frames apply changes without a redraw. The remaining 108 pages request
169 answers each, including a duplicate. A hidden edit can leave no visible
mark after compositing.

## Layout

Slots and questions start at zero. A mask has 16 rows of unsigned 16-bit
integers. Bit zero is the leftmost pixel and row zero is at the top. Mask
answers are 32 bytes in row order with little-endian rows.

| First slot | Record | Fields in order |
| --- | --- | --- |
| 16a | Master a, 0–47 | Sixteen rows |
| 768 + 4g | Group g, 0–31 | Base master, accent master or None, mode, accent visibility |
| 896 + 20i | Card i, 0–511 | Sixteen local rows, dx, dy, mode, local visibility |

Card i belongs to group i // 16. The integer visibility flags are 0 or 1.
`add` takes the union, `cut` removes ink covered by the layer, and `clip`
takes the intersection. A hidden or absent layer leaves its base unchanged.
Integer translations shift right and down, with negative offsets allowed.
Pixels leaving the canvas disappear.

Questions 0–47 return masters, 48–79 return group composites and 80–591
return translated local layers even when hidden. Starting at 592 + 6i,
each card exposes the composite mask, four-byte box (left, top, exclusive
right, exclusive bottom) or None, ink count, width, height and warning
(`empty`, `edge` or `clear`). The edge warning means ink touches the canvas
boundary. Empty images have zero width and height.

## Direct evaluator

`special(initial, count, compute)` uses the fixed layout directly. Each
translation shifts a 256-bit word by 16dy + dx. A repeated column mask
removes pixels that wrapped across row boundaries, and its finite width
also clips vertical overflow. Each requested card fills all six answers
together. A change to a master scans the 32 current recipes. Previously
rendered groups recompute once and retain their cards if their pixels
are identical. This also handles switching to an identical-looking master
because subsequent edits use the new links.

Storage is bounded by the inputs and current questions. The evaluator
assumes valid records of this schema. Eager property calculation and
whole-group invalidation can do extra work on sparse inspector pages.
The synthetic project models binary thumbnails without color or fractional
opacity. No timings are included.
