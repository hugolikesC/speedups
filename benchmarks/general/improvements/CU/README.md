# Reusing shared intermediate values across complete snapshots

A catalogue lists one item in seven markets. Each market applies its own tax to the same discounted price. If an edit to the discount still rounds to the same cent, all seven markets can keep the previous result. Even when the cent changes, calculating the discounted price once suffices.

`improved(payload)` accepts an operation, a fixed sequence of triples of input indices and a batch of complete snapshots. It returns an immutable tuple of result tuples in frame and row order. Inputs are indexable, immutable during the call and have the specified integer or slug values at every used slot. Rows may repeat, slots may play several roles and sequences may be empty. All analysis, intermediate storage and output construction belong to one call.

## Where reuse is safe

The original reverse index takes the union of row sets affected by changed inputs. The closer rival, occurrence replay, stores a list of row positions for each input. It permits repeated writes to one position because every evaluation reads the same current snapshot. This implementation uses that technique, the rival's adjacent bit projection and its integer tax identity. It adds support projection, partial evaluation and change propagation through intermediate values.

**Discard unused inputs.** With R rows and S slots, at most 3R distinct slots can matter. When S exceeds 6R, build a compact numbering and gather only the referenced slots from every frame. Rewriting each triple with that numbering preserves every argument. A single used slot is gathered twice to keep a tuple. For F frames and U used slots, this costs expected O(R + FU) work and auxiliary space including the projected frames. It avoids scanning S entries per sparse change. Gathering can lose against simple equality on repeated references to the very same frame.

**Bind a fixed pair.** When two distinct sampled third operands change on the first transition and there are at least six frames, try a batch plan. Find the largest slot index used in either of the first two roles. If every frame has the exact same prefix through that index, each row's first two operands are constants. Changing an unrelated slot inside that prefix can reject a valid opportunity. No sampled equality can authorize binding.

The plan stores a path prefix, a discounted amount or a mask of adjacent common free slots per row. It still visits every row in every frame. To limit wasted work, the third operand of the first row in each block of up to 16 rows must change at every transition. A passing transition therefore has at least ceil(R / 16) changed operand triples. This bounds row evaluations by 16 times the number of affected positions on that transition. It gives no such bound on changed results, allocated bytes or execution time. A quiet transition or failed prefix proof returns the whole job to ordinary replay.

**Propagate effective changes.** For a changing catalogue the program checks whether each amount slot always refers to the same discount slot. If this functional dependency fails, the partly built table is discarded and ordinary replay handles every triple. Otherwise each amount has one rounded net value and a list of consuming rows. Changed amounts and discounts recompute those values against the complete new frame. Only changed nets propagate to the market lists. Changed tax slots then replay their own lists against the updated nets. This ordering also covers overlapping edits and slots with multiple roles. For integer net N and tax T, adding N after rounding the tax is equivalent to rounding N times (10000 + T) divided by 10000. The first rounding remains separate.

For availability, project each mask v to `v & (v >> 1)`. A bit survives exactly when both half hours are available. Projection distributes over bitwise intersection. If an input changes without changing its projection, all rows see the same contribution from that slot. Update all projections before replay. A dense refill can reuse the previous answer when the full projection is unchanged.

For likely sparse calendar and path streams, the initial pass also appends three row references per row. Other replay jobs build the index lazily. Identical immutable objects need no value comparison. When several objects differ in identity, replay checks their values as well. A new answer copies R references and subsequent edits only touch the private list. A repeated answer may share a tuple. Rebuilding the index early, rescanning newly allocated equal values and abandoning a nearly complete plan can all cost extra work.

## Counts and a counterexample

The following are logical counts derived from both visible seeds and the branch rules, including the first frame. They measure individual operations and do not establish an overall speedup.

| Job | Occurrence replay | This implementation |
| --- | --- | --- |
| 140 prices over 16 frames, seed 1 | 273 discounts and 273 taxes | 39 discounts and 273 taxes |
| Same dimensions, seed 2 | 292 discounts and 292 taxes | 36 discounts and 292 taxes |
| 192 calendars over 16 frames | 428 and 452 row evaluations | Same counts, one combined setup pass |
| 200 paths over 15 frames | 396 and 388 paths | Same counts, one combined setup pass |
| 96 paths over 12 frames, either seed | 1152 paths, 3456 operand reads in the formulas | 96 stored prefixes and 1152 paths, 1344 operand reads in the formulas |

The last line excludes the guard and layout analysis. Those include two passes over the row indices, 12 prefix slices of length 13, 11 prefix comparisons and 66 block probes after the initial density test. Every output path still copies its characters. For the price plan, A distinct amount slots require at most 2A parent references plus 2R row references. Each transition can recompute a net twice and write a row twice. Snapshot comparisons and reconstruction of changed answer tuples remain.

In an extra test, 32 frames move a single isolated free bit. Projection reduces 1024 row evaluations to 32. A full discount held over 30 changing base prices reduces 240 two-stage evaluations to 30 discounts and eight taxes. Both examples favour stable intermediate values.

A periodic edit shows the opposite outcome. Across 12 frames, only the header and footer of each 16-row section change. All block probes pass. Binding produces 1536 paths while occurrence replay produces 304. The method can lose badly when the changed rows align with the probes. Dense edits with little sharing can also favour direct evaluation.

## Transfer and verification

A report renderer could share a rounded unit conversion across many displayed fields and skip reformatting when the displayed quantity and each field's other arguments remain equal. The conversion must be pure, with units, precision and any locale dependencies represented explicitly. The particular integer formulas and mask rules here are specific to these operations.

Run `check.py` with the original trial module and the independent competitor module as its two arguments under Python 3.10 or later. It compares direct evaluation, row checks, set union, occurrence replay and this implementation against a separate reference. The checks include all transitions between 16 small states, duplicate rows, tax rounding boundaries, late guard failures, fresh equal strings, wide snapshots and the periodic loss above. Saved replies are checked again after the other jobs finish.
