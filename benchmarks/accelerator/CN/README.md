# Layered drawing brush opacity previews

A drawing editor keeps each stroke linked to its brush preset. The selection inspector shows how opaque each sampled dab would be under the current settings. It returns an eight-bit alpha for every position, including repeated samples. A sample describes one dab before compositing, so neighboring pixels and other strokes do not affect its value.

## What changes on screen

In the ordinary stream an artist works through four selections. Each stays on screen for seven frames while the artist adjusts opacity, pauses, solos a layer, edits a different preset and mask, then leaves solo mode. Each session ends with two to four quick pans across unrelated groups of strokes. Pressure follows a random walk with tapered ends. The adverse stream cycles through 38 contact sheet views of ten to sixteen short strokes, with eight control replacements per view. The views regularly change both the samples and their order.

## What a frame means

Apply every replacement before computing any dab. An item is `(layer * 8 + tool) * 64 + p` with layers 0 through 15, brush presets 0 through 7 and pressure p from 0 through 63. The 93 fields have the following meanings.

* `solo` equals -1 for normal display or gives the only layer allowed to appear. A layer still requires its `show_L` flag to be 1.
* Every four consecutive layers share one folder. The gain G is the product of `folder_F`, `opacity_L`, the effective layer mask and `flow_T`. These factors range from 0 to 255. The effective mask is `mask_L` when `masked_L` is 1 and 255 otherwise. Both flags take values 0 or 1. Hidden layers have zero gain.
* `curve_T` selects the response c. Mode 0 gives 63, mode 1 gives p, mode 2 gives p squared divided by 63 and rounded to the nearest integer. Mode 3 gives 63 minus the mode 2 response at 63 minus p. The minimum m from `floor_T` ranges from 0 to 63.

The raw score is `G * (63*m + (63-m)*c)`. Divide it by `D = 255**3 * 63**2` and round to the nearest integer to get the alpha. D is odd so no ties occur. For example, linear pressure 21 at minimum zero gives one third coverage. With layer opacity 128 and all other gains at 255 the preview shows 43.

## Reusing a selection

The specialist builds three 64-entry response tables per call. For each ordered selection it groups distinct items by layer and preset. A group shares the field reads for every pressure. On each visit it derives a compact description of the current transform from the latest fields. Edits to a disabled mask remain in the field map, ready for the next frame that enables it.

For a varying response, set `offset = D//2 + G*63*m` and `scale = G*(63-m)`. The exact alpha is `(offset + scale*c)//D`. The scale is nonnegative and c lies between 0 and 63. If both endpoints yield the same byte, every pressure must yield that byte. This also covers small nonzero gains lost to rounding. Constant groups need only a byte to describe their output. Other groups retain the curve number, offset and scale.

Equal descriptions certify equal replies for that group. After a change the specialist updates the group's distinct samples and gathers their bytes in the original order when needed. Previous replies are immutable tuples. An unchanged selection immediately following itself with no replacements can reuse its last reply directly.

## Where the shortcut transfers

A runtime could let a caller split an item into a shared context and a varying argument. Compute the effective parameters once per context, then reuse results for distinct arguments before expanding duplicates. A range proof can sometimes replace the entire group with a constant after rounding. This requires known bounds and monotonicity or another proof that all outputs agree. Comparing two arbitrary endpoint samples alone would be unsafe.

Each new selection costs a tuple lookup, grouping, storage for distinct samples and an ordered gather. Even a reused selection with edits requires checking its groups. Across a call the stored plans grow at most linearly in the total sample count. With many short unrelated strokes those costs may outweigh the shared work. A long-running editor could evict old plans and rebuild them on demand.

The checks compare complete ordered replies against direct evaluation and a separate arithmetic formulation. They include a hand-calculated swatch, all pressure levels on the first and last layers, revisiting selections after edits elsewhere and retaining earlier answers.
